import { Box } from "@chakra-ui/react"
import MapboxDraw from "@mapbox/mapbox-gl-draw"
import type { ScenePublicWithRelations_Output } from "@/client"
import { TilesService } from "@/client"
import { config } from "@/config"
import "@mapbox/mapbox-gl-draw/dist/mapbox-gl-draw.css"
import "./MapDrawStyles.css"
import type { Feature, Polygon } from "geojson"
import { type StyleItem, StyleSwitcherControl } from "map-gl-style-switcher"
import DirectSelectRectangle from "./DirectSelectRectangleMode"
import DrawPolygon from "./DrawPolygonMode"
import DrawRectangle from "./DrawRectangleMode"
import "map-gl-style-switcher/dist/map-gl-style-switcher.css"
import maplibregl from "maplibre-gl"
import "maplibre-gl/dist/maplibre-gl.css"
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-csp-worker.js?url"

// Configure MapLibre to use static worker files instead of blob URLs
// This fixes build issues with Vite where blob URLs cause scope issues
maplibregl.setWorkerUrl(maplibreWorkerUrl)

import { useTheme } from "next-themes"
import {
  forwardRef,
  useCallback,
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from "react"
import { fixSelfIntersectingPolygon } from "@/utils/monitoringArea"
import MapControls from "./MapControls"
import {
  type AOI,
  type SelectedFeatures,
  setupCombinedClickHandler,
  updateAOILayer,
  updateSatelliteImageryLayer,
  updateScenesLayer,
} from "./MapLayers"
import MapSearch from "./MapSearch"

export interface MapViewRef {
  finalizeDrawing: () => void
}

interface MapViewProps {
  /** Initial center coordinates [longitude, latitude] */
  initialCenter?: [number, number]
  /** Initial zoom level */
  initialZoom?: number
  /** Initial map layer/style */
  initialLayer?: "osm" | "aerial" | "sentinel2"
  /** Initial bounds [[west, south], [east, north]] */
  initialBounds?: [[number, number], [number, number]]
  /** Height of the map container */
  height?: string
  /** Callback when map is loaded */
  onMapLoad?: (map: maplibregl.Map) => void
  /** Callback when map center or zoom changes */
  onMapMove?: (center: [number, number], zoom: number) => void
  /** Callback when map layer changes */
  onLayerChange?: (layerId: "osm" | "aerial" | "sentinel2") => void
  /** Additional CSS classes */
  className?: string
  /** Areas of Interest to display */
  aois?: AOI[]
  /** Satellite scenes to display */
  scenes?: ScenePublicWithRelations_Output[]
  /** Whether drawing mode is enabled */
  drawingEnabled?: boolean
  /** Current drawn geometry from parent (used to clear ref when wizard closes) */
  drawnGeometry?: Feature<Polygon> | null
  /** Callback when geometry is drawn/changed */
  onGeometryChange?: (geometry: Feature<Polygon> | null) => void
  /** Callback when drawing feature changes during drawing (for live area calculation) */
  onDrawingFeatureChange?: (feature: Feature<Polygon> | null) => void
  /** Show scenes layer and controls (default: false) */
  showScenesLayer?: boolean
  /** Callback when features are selected on map click */
  onFeaturesSelected?: (features: SelectedFeatures) => void
  /** Scene ID for satellite imagery tiles */
  satelliteImagerySceneId?: string | null
  /** Children to render inside the map container (visible in fullscreen) */
  children?: React.ReactNode
  /** Callback when drawing tool mode changes (polygon vs rectangle) */
  onDrawingToolModeChange?: (mode: "polygon" | "rectangle") => void
}

const baseMapStyles: StyleItem[] = [
  {
    id: "osm",
    name: "OpenStreetMap",
    styleUrl: "osm",
    image: "/assets/images/layers/osm.webp",
    description: "OpenStreetMap",
  },
  {
    id: "aerial",
    name: "Aerial",
    styleUrl: "aerial",
    image: "/assets/images/layers/aerial.webp",
    description: "Satellite and aerial imagery from Esri",
  },
]

const sentinel2StyleItem: StyleItem = {
  id: "sentinel2",
  name: "Sentinel-2",
  styleUrl: "sentinel2",
  image: "/assets/images/layers/s2.webp",
  description: "Sentinel-2 satellite imagery",
}

async function checkSentinel2Availability(): Promise<boolean> {
  try {
    const data = await TilesService.getSentinel2MosaicAvailability()
    return data.available === true
  } catch {
    return false
  }
}

const MapView = forwardRef<MapViewRef, MapViewProps>(
  (
    {
      initialCenter = [0, 20],
      initialZoom = 2,
      initialLayer = "osm",
      initialBounds,
      height = "600px",
      onMapLoad,
      onMapMove,
      onLayerChange,
      className,
      aois = [],
      scenes = [],
      drawingEnabled = false,
      drawnGeometry,
      onGeometryChange,
      onDrawingFeatureChange,
      showScenesLayer = false,
      onFeaturesSelected,
      satelliteImagerySceneId,
      children,
      onDrawingToolModeChange,
    },
    ref
  ) => {
    const outerContainer = useRef<HTMLDivElement>(null)
    const mapContainer = useRef<HTMLDivElement>(null)
    const map = useRef<maplibregl.Map | null>(null)
    const drawControl = useRef<MapboxDraw | null>(null)
    const drawingEnabledRef = useRef(drawingEnabled)
    const drawnGeometryRef = useRef<Feature<Polygon> | null>(null)
    const addDrawControlRef = useRef<(() => void) | null>(null)
    const saveAndRemoveDrawControlRef = useRef<(() => void) | null>(null)
    const drawEventHandlerRef = useRef<(() => void) | null>(null)
    const initialCenterRef = useRef(initialCenter)
    const initialZoomRef = useRef(initialZoom)
    const initialLayerRef = useRef(initialLayer)
    const initialBoundsRef = useRef(initialBounds)
    const onMapLoadRef = useRef(onMapLoad)
    const onMapMoveRef = useRef(onMapMove)
    const onLayerChangeRef = useRef(onLayerChange)
    const onFeaturesSelectedRef = useRef(onFeaturesSelected)
    const aoisRef = useRef(aois)
    const scenesRef = useRef(scenes)
    const showAOIsRef = useRef(true)
    const showScenesRef = useRef(showScenesLayer)
    const showScenesLayerRef = useRef(showScenesLayer)
    const { resolvedTheme } = useTheme()
    const [showAOIs, setShowAOIs] = useState(true)
    const [showScenes, setShowScenes] = useState(showScenesLayer)
    const [currentLayer, setCurrentLayer] = useState<
      "osm" | "aerial" | "sentinel2"
    >(initialLayer)
    const onDrawingFeatureChangeRef = useRef(onDrawingFeatureChange)
    const onDrawingToolModeChangeRef = useRef(onDrawingToolModeChange)
    const [showSatelliteImagery, setShowSatelliteImagery] = useState(
      !!satelliteImagerySceneId
    )
    const [satelliteTileUrl, setSatelliteTileUrl] = useState<string | null>(
      null
    )
    const [sentinel2Available, setSentinel2Available] = useState<
      boolean | null
    >(null)
    const showSatelliteImageryRef = useRef(showSatelliteImagery)
    const satelliteImagerySceneIdRef = useRef(satelliteImagerySceneId)
    const satelliteTileUrlRef = useRef(satelliteTileUrl)

    drawingEnabledRef.current = drawingEnabled
    onMapLoadRef.current = onMapLoad
    onMapMoveRef.current = onMapMove
    onLayerChangeRef.current = onLayerChange
    onFeaturesSelectedRef.current = onFeaturesSelected
    onDrawingFeatureChangeRef.current = onDrawingFeatureChange
    onDrawingToolModeChangeRef.current = onDrawingToolModeChange
    aoisRef.current = aois
    scenesRef.current = scenes
    showAOIsRef.current = showAOIs
    showScenesRef.current = showScenes
    showScenesLayerRef.current = showScenesLayer
    showSatelliteImageryRef.current = showSatelliteImagery
    satelliteImagerySceneIdRef.current = satelliteImagerySceneId
    satelliteTileUrlRef.current = satelliteTileUrl

    const lastDrawEventRef = useRef<number>(0)

    const finalizeDrawing = useCallback(() => {
      if (!drawControl.current || !map.current) return

      const mode = drawControl.current.getMode()
      if (mode === "draw_polygon" || mode === "draw_line_string") {
        drawControl.current.changeMode("simple_select")
      }
    }, [])

    useImperativeHandle(ref, () => ({ finalizeDrawing }), [finalizeDrawing])

    const checkForFeatures = useCallback(() => {
      if (!drawControl.current || !onGeometryChange) return

      const data = drawControl.current.getAll()
      const polygons = data.features.filter(
        (f: Feature) => f.geometry.type === "Polygon"
      )

      if (polygons.length > 1) {
        const idsToRemove = polygons.slice(0, -1).map((f) => f.id as string)
        drawControl.current.delete(idsToRemove)
      }

      if (polygons.length > 0) {
        let lastPolygon = polygons[polygons.length - 1] as Feature<Polygon>

        // Check if the polygon is geometrically closed (first and last coordinates match).
        // This is more reliable than checking the mode because draw.create fires before
        // the mode transition completes in DrawRectangleMode.
        const coords = lastPolygon.geometry.coordinates[0]
        const isClosedPolygon =
          coords &&
          coords.length >= 4 &&
          coords[0][0] === coords[coords.length - 1][0] &&
          coords[0][1] === coords[coords.length - 1][1]

        if (isClosedPolygon) {
          // Fix self-intersecting polygons automatically
          const { fixed, wasFixed } = fixSelfIntersectingPolygon(lastPolygon)
          if (wasFixed) {
            // Update the polygon in the draw control with the fixed version
            drawControl.current.delete([lastPolygon.id as string])
            const addedIds = drawControl.current.add(fixed)
            // Update the feature with the new ID from the draw control
            lastPolygon = {
              ...fixed,
              id: addedIds[0],
            }
          }

          drawnGeometryRef.current = lastPolygon
          onGeometryChange(lastPolygon)
        }
      } else {
        drawnGeometryRef.current = null
        onGeometryChange(null)
      }
    }, [onGeometryChange])

    const addDrawControl = useCallback(() => {
      if (!map.current || drawControl.current) return

      ;(MapboxDraw.constants.classes as any).CANVAS = "maplibregl-canvas"
      ;(MapboxDraw.constants.classes as any).CONTROL_BASE = "maplibregl-ctrl"
      ;(MapboxDraw.constants.classes as any).CONTROL_PREFIX = "maplibregl-ctrl-"
      ;(MapboxDraw.constants.classes as any).CONTROL_GROUP =
        "maplibregl-ctrl-group"
      ;(MapboxDraw.constants.classes as any).ATTRIBUTION =
        "maplibregl-ctrl-attrib"

      const draw = new MapboxDraw({
        displayControlsDefault: false,
        controls: {
          polygon: true,
          line_string: true,
          trash: true,
        },
        defaultMode: "draw_line_string",
        modes: {
          ...MapboxDraw.modes,
          draw_polygon: DrawPolygon,
          draw_line_string: DrawRectangle,
          direct_select: DirectSelectRectangle,
        },
        styles: [
          {
            id: "gl-draw-polygon-fill-inactive",
            type: "fill",
            filter: [
              "all",
              ["==", "active", "false"],
              ["==", "$type", "Polygon"],
              ["!=", "mode", "static"],
            ],
            paint: {
              "fill-color": "#3b82f6",
              "fill-outline-color": "#3b82f6",
              "fill-opacity": 0.3,
            },
          },
          {
            id: "gl-draw-polygon-fill-active",
            type: "fill",
            filter: [
              "all",
              ["==", "active", "true"],
              ["==", "$type", "Polygon"],
            ],
            paint: {
              "fill-color": "#10b981",
              "fill-outline-color": "#10b981",
              "fill-opacity": 0.3,
            },
          },
          {
            id: "gl-draw-polygon-stroke-inactive",
            type: "line",
            filter: [
              "all",
              ["==", "active", "false"],
              ["==", "$type", "Polygon"],
              ["!=", "mode", "static"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#3b82f6",
              "line-width": 3,
            },
          },
          {
            id: "gl-draw-polygon-stroke-active",
            type: "line",
            filter: [
              "all",
              ["==", "active", "true"],
              ["==", "$type", "Polygon"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#10b981",
              "line-width": 3,
            },
          },
          {
            id: "gl-draw-line-inactive",
            type: "line",
            filter: [
              "all",
              ["==", "active", "false"],
              ["==", "$type", "LineString"],
              ["!=", "mode", "static"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#3b82f6",
              "line-width": 3,
            },
          },
          {
            id: "gl-draw-line-active",
            type: "line",
            filter: [
              "all",
              ["==", "$type", "LineString"],
              ["==", "active", "true"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#10b981",
              "line-width": 3,
            },
          },
          {
            id: "gl-draw-polygon-and-line-vertex-stroke-inactive",
            type: "circle",
            filter: [
              "all",
              ["==", "meta", "vertex"],
              ["==", "$type", "Point"],
              ["!=", "mode", "static"],
            ],
            paint: {
              "circle-radius": 6,
              "circle-color": "#fff",
            },
          },
          {
            id: "gl-draw-polygon-and-line-vertex-inactive",
            type: "circle",
            filter: [
              "all",
              ["==", "meta", "vertex"],
              ["==", "$type", "Point"],
              ["!=", "mode", "static"],
            ],
            paint: {
              "circle-radius": 4,
              "circle-color": "#3b82f6",
            },
          },
          {
            id: "gl-draw-point-point-stroke-inactive",
            type: "circle",
            filter: [
              "all",
              ["==", "active", "false"],
              ["==", "$type", "Point"],
              ["==", "meta", "feature"],
              ["!=", "mode", "static"],
            ],
            paint: {
              "circle-radius": 6,
              "circle-opacity": 1,
              "circle-color": "#fff",
            },
          },
          {
            id: "gl-draw-point-inactive",
            type: "circle",
            filter: [
              "all",
              ["==", "active", "false"],
              ["==", "$type", "Point"],
              ["==", "meta", "feature"],
              ["!=", "mode", "static"],
            ],
            paint: {
              "circle-radius": 4,
              "circle-color": "#3b82f6",
            },
          },
          {
            id: "gl-draw-point-stroke-active",
            type: "circle",
            filter: [
              "all",
              ["==", "$type", "Point"],
              ["==", "active", "true"],
              ["!=", "meta", "midpoint"],
            ],
            paint: {
              "circle-radius": 8,
              "circle-color": "#fff",
            },
          },
          {
            id: "gl-draw-point-active",
            type: "circle",
            filter: [
              "all",
              ["==", "$type", "Point"],
              ["!=", "meta", "midpoint"],
              ["!=", "meta", "startPoint"],
              ["==", "active", "true"],
            ],
            paint: {
              "circle-radius": 6,
              "circle-color": "#10b981",
            },
          },
          {
            id: "gl-draw-start-point-outer",
            type: "circle",
            filter: [
              "all",
              ["==", "$type", "Point"],
              ["==", "meta", "startPoint"],
            ],
            paint: {
              "circle-radius": 16,
              "circle-color": "#10b981",
              "circle-opacity": 0.3,
            },
          },
          {
            id: "gl-draw-start-point-middle",
            type: "circle",
            filter: [
              "all",
              ["==", "$type", "Point"],
              ["==", "meta", "startPoint"],
            ],
            paint: {
              "circle-radius": 10,
              "circle-color": "#fff",
            },
          },
          {
            id: "gl-draw-start-point-inner",
            type: "circle",
            filter: [
              "all",
              ["==", "$type", "Point"],
              ["==", "meta", "startPoint"],
            ],
            paint: {
              "circle-radius": 6,
              "circle-color": "#10b981",
            },
          },
          {
            id: "gl-draw-polygon-fill-static",
            type: "fill",
            filter: [
              "all",
              ["==", "mode", "static"],
              ["==", "$type", "Polygon"],
            ],
            paint: {
              "fill-color": "#404040",
              "fill-outline-color": "#404040",
              "fill-opacity": 0.1,
            },
          },
          {
            id: "gl-draw-polygon-stroke-static",
            type: "line",
            filter: [
              "all",
              ["==", "mode", "static"],
              ["==", "$type", "Polygon"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#404040",
              "line-width": 2,
            },
          },
          {
            id: "gl-draw-line-static",
            type: "line",
            filter: [
              "all",
              ["==", "mode", "static"],
              ["==", "$type", "LineString"],
            ],
            layout: {
              "line-cap": "round",
              "line-join": "round",
            },
            paint: {
              "line-color": "#404040",
              "line-width": 2,
            },
          },
          {
            id: "gl-draw-point-static",
            type: "circle",
            filter: ["all", ["==", "mode", "static"], ["==", "$type", "Point"]],
            paint: {
              "circle-radius": 5,
              "circle-color": "#404040",
            },
          },
        ],
      })

      map.current.addControl(draw as unknown as maplibregl.IControl, "top-left")
      drawControl.current = draw

      if (drawnGeometryRef.current) {
        draw.add(drawnGeometryRef.current)
      }

      const handleDrawEvent = () => {
        checkForFeatures()
        onDrawingFeatureChangeRef.current?.(null)
      }
      drawEventHandlerRef.current = handleDrawEvent

      // No debounce needed here - draw modes (DrawPolygonMode, DrawRectangleMode)
      // now throttle render events at the source (every 150ms for mouse moves,
      // immediate for clicks/taps)
      const handleDrawRender = (e: { features: Feature<Polygon>[] }) => {
        if (e.features && e.features.length > 0) {
          onDrawingFeatureChangeRef.current?.(e.features[0])
        }
      }

      map.current.on("draw.create", handleDrawEvent)
      map.current.on("draw.update", handleDrawEvent)
      map.current.on("draw.delete", handleDrawEvent)
      map.current.on("draw.render", handleDrawRender as any)

      let previousDrawingMode: string | null = "draw_line_string" // default mode

      const handleModeChange = (e: { mode: string }) => {
        const isEnteringDrawingMode =
          e.mode === "draw_polygon" || e.mode === "draw_line_string"
        const wasInDrawingMode =
          previousDrawingMode === "draw_polygon" ||
          previousDrawingMode === "draw_line_string"

        // Clear shapes when switching between drawing modes (not when entering simple_select)
        if (
          isEnteringDrawingMode &&
          wasInDrawingMode &&
          previousDrawingMode !== e.mode
        ) {
          // Clear after a brief delay to not interfere with mode initialization
          setTimeout(() => {
            if (drawControl.current) {
              const data = drawControl.current.getAll()
              // Only delete features that aren't from the current drawing
              const oldFeatures = data.features.filter(
                (f) => f.geometry.type === "Polygon"
              )
              if (oldFeatures.length > 1) {
                // Keep only the newest feature (the one being drawn)
                const idsToRemove = oldFeatures
                  .slice(0, -1)
                  .map((f) => f.id as string)
                drawControl.current.delete(idsToRemove)
              }
            }
            checkForFeatures()
            onDrawingFeatureChangeRef.current?.(null)
          }, 50)
        }

        // Update mode tracking
        if (isEnteringDrawingMode) {
          previousDrawingMode = e.mode
          onDrawingToolModeChangeRef.current?.(
            e.mode === "draw_polygon" ? "polygon" : "rectangle"
          )
        }
        // For simple_select, direct_select, etc., keep the current mode
      }
      map.current.on("draw.modechange", handleModeChange)

      onDrawingToolModeChangeRef.current?.("rectangle")

      const trashButton = document.querySelector(".mapbox-gl-draw_trash")
      if (trashButton) {
        trashButton.addEventListener(
          "click",
          (e) => {
            e.preventDefault()
            e.stopImmediatePropagation()
            if (drawControl.current) {
              drawControl.current.deleteAll()
              checkForFeatures()
              onDrawingFeatureChangeRef.current?.(null)
            }
          },
          true
        )
      }
    }, [checkForFeatures])

    const saveAndRemoveDrawControl = useCallback(() => {
      if (!map.current || !drawControl.current) return

      const data = drawControl.current.getAll()
      const polygons = data.features.filter(
        (f: Feature) => f.geometry.type === "Polygon"
      )

      if (polygons.length > 0) {
        drawnGeometryRef.current = polygons[
          polygons.length - 1
        ] as Feature<Polygon>
      }

      if (drawEventHandlerRef.current) {
        map.current.off("draw.create", drawEventHandlerRef.current)
        map.current.off("draw.update", drawEventHandlerRef.current)
        map.current.off("draw.delete", drawEventHandlerRef.current)
      }

      map.current.removeControl(
        drawControl.current as unknown as maplibregl.IControl
      )
      drawControl.current = null
    }, [])

    const removeDrawControl = useCallback(() => {
      if (!map.current || !drawControl.current) return

      if (drawEventHandlerRef.current) {
        map.current.off("draw.create", drawEventHandlerRef.current)
        map.current.off("draw.update", drawEventHandlerRef.current)
        map.current.off("draw.delete", drawEventHandlerRef.current)
      }

      drawControl.current.deleteAll()
      map.current.removeControl(
        drawControl.current as unknown as maplibregl.IControl
      )
      drawControl.current = null
    }, [])

    addDrawControlRef.current = addDrawControl
    saveAndRemoveDrawControlRef.current = saveAndRemoveDrawControl

    useEffect(() => {
      checkSentinel2Availability().then(setSentinel2Available)
    }, [])

    const mapStyles = useMemo(
      () =>
        sentinel2Available === true
          ? [...baseMapStyles, sentinel2StyleItem]
          : baseMapStyles,
      [sentinel2Available]
    )

    useEffect(() => {
      if (!mapContainer.current || map.current || sentinel2Available === null)
        return

      const mapOptions: maplibregl.MapOptions = {
        container: mapContainer.current,
        style: getStyleForLayer(initialLayerRef.current, resolvedTheme),
        transformRequest: (url, _resourceType) => {
          if (url.startsWith(config.apiUrl)) {
            const token = localStorage.getItem("access_token")
            if (token) {
              return {
                url,
                headers: { Authorization: `Bearer ${token}` },
              }
            }
          }
          return { url }
        },
      }

      if (initialBoundsRef.current) {
        mapOptions.bounds = initialBoundsRef.current
        mapOptions.fitBoundsOptions = { padding: 50, duration: 0 }
      } else {
        mapOptions.center = initialCenterRef.current
        mapOptions.zoom = initialZoomRef.current
      }

      map.current = new maplibregl.Map(mapOptions)

      map.current.addControl(new maplibregl.NavigationControl(), "top-right")
      map.current.addControl(
        new maplibregl.FullscreenControl({
          container: outerContainer.current ?? undefined,
        }),
        "top-right"
      )
      map.current.addControl(
        new maplibregl.GeolocateControl({
          positionOptions: {
            enableHighAccuracy: true,
          },
          trackUserLocation: false,
        }),
        "top-right"
      )

      const styleSwitcher = new StyleSwitcherControl({
        styles: mapStyles,
        theme: "auto",
        showLabels: true,
        showImages: true,
        activeStyleId: initialLayerRef.current,
        onAfterStyleChange: (_from, to) => {
          if (map.current) {
            saveAndRemoveDrawControlRef.current?.()
            const layerId = to.id as "osm" | "aerial" | "sentinel2"
            const style = getStyleForLayer(layerId, resolvedTheme)
            map.current.setStyle(style)

            setCurrentLayer(layerId)

            if (onLayerChangeRef.current) {
              onLayerChangeRef.current(layerId)
            }

            map.current.once("idle", () => {
              if (map.current) {
                updateSatelliteImageryLayer(
                  map.current,
                  satelliteTileUrlRef.current,
                  showSatelliteImageryRef.current
                )
                updateAOILayer(
                  map.current,
                  aoisRef.current,
                  showAOIsRef.current
                )
                updateScenesLayer(
                  map.current,
                  showScenesLayerRef.current ? scenesRef.current : [],
                  showScenesRef.current && showScenesLayerRef.current
                )
              }
              if (drawingEnabledRef.current && !drawControl.current) {
                addDrawControlRef.current?.()
              }
            })
          }
        },
      })

      map.current.addControl(styleSwitcher, "top-left")

      map.current.on("load", () => {
        if (map.current) {
          if (onMapLoadRef.current) {
            onMapLoadRef.current(map.current)
          }

          const updateLastDrawEvent = () => {
            lastDrawEventRef.current = Date.now()
          }

          map.current.on("draw.create", updateLastDrawEvent)
          map.current.on("draw.update", updateLastDrawEvent)
          map.current.on("draw.modechange", updateLastDrawEvent)

          const isDrawing = () => {
            if (!drawControl.current) return false
            const mode = drawControl.current.getMode()
            const timeSinceLastEvent = Date.now() - lastDrawEventRef.current
            // Add a grace period of 200ms after drawing events/mode changes
            // because the click handler fires slightly after the mode might have reset
            return (
              mode === "draw_polygon" ||
              mode === "draw_line_string" ||
              timeSinceLastEvent < 200
            )
          }

          setupCombinedClickHandler(
            map.current,
            onFeaturesSelectedRef.current,
            isDrawing
          )

          map.current.once("idle", () => {
            if (map.current) {
              updateSatelliteImageryLayer(
                map.current,
                satelliteTileUrlRef.current,
                showSatelliteImageryRef.current
              )
              updateAOILayer(map.current, aoisRef.current, showAOIsRef.current)
              updateScenesLayer(
                map.current,
                showScenesLayerRef.current ? scenesRef.current : [],
                showScenesRef.current && showScenesLayerRef.current
              )
            }
          })
        }
      })

      map.current.on("moveend", () => {
        if (map.current && onMapMoveRef.current) {
          const center = map.current.getCenter()
          const zoom = map.current.getZoom()
          onMapMoveRef.current([center.lng, center.lat], zoom)
        }
      })

      return () => {
        map.current?.remove()
        map.current = null
      }
    }, [resolvedTheme, sentinel2Available, mapStyles])

    useEffect(() => {
      if (map.current && resolvedTheme) {
        saveAndRemoveDrawControl()
        const style = getStyleForLayer(currentLayer, resolvedTheme)
        map.current.setStyle(style)

        map.current.once("idle", () => {
          if (map.current) {
            updateSatelliteImageryLayer(
              map.current,
              satelliteTileUrlRef.current,
              showSatelliteImageryRef.current
            )
            updateAOILayer(map.current, aoisRef.current, showAOIsRef.current)
            updateScenesLayer(
              map.current,
              showScenesLayerRef.current ? scenesRef.current : [],
              showScenesRef.current && showScenesLayerRef.current
            )
          }
          if (drawingEnabledRef.current && !drawControl.current) {
            addDrawControl()
          }
        })
      }
    }, [resolvedTheme, currentLayer, addDrawControl, saveAndRemoveDrawControl])

    useEffect(() => {
      if (!map.current) return

      const update = () => {
        updateAOILayer(map.current!, aois, showAOIs)
      }

      if (map.current.isStyleLoaded()) {
        update()
      } else {
        map.current.once("idle", update)
      }
    }, [showAOIs, aois])

    useEffect(() => {
      if (!map.current) return

      const update = () => {
        updateScenesLayer(
          map.current!,
          showScenesLayer ? scenes : [],
          showScenes && showScenesLayer
        )
      }

      if (map.current.isStyleLoaded()) {
        update()
      } else {
        map.current.once("idle", update)
      }
    }, [showScenes, scenes, showScenesLayer])

    useEffect(() => {
      if (!satelliteImagerySceneId) {
        setSatelliteTileUrl(null)
        return
      }

      let cancelled = false
      TilesService.getSceneTilejson({ sceneId: satelliteImagerySceneId })
        .then((tilejson) => {
          if (cancelled) return
          const tiles = tilejson.tiles as string[] | undefined
          if (tiles && tiles.length > 0) {
            setSatelliteTileUrl(tiles[0])
          }
        })
        .catch((error) => {
          if (cancelled) return
          console.error("Failed to fetch tilejson:", error)
          setSatelliteTileUrl(null)
        })

      return () => {
        cancelled = true
      }
    }, [satelliteImagerySceneId])

    useEffect(() => {
      if (!map.current) return

      const update = () => {
        updateSatelliteImageryLayer(
          map.current!,
          satelliteTileUrl,
          showSatelliteImagery
        )
      }

      if (map.current.isStyleLoaded()) {
        update()
      } else {
        map.current.once("idle", update)
      }
    }, [showSatelliteImagery, satelliteTileUrl])

    useEffect(() => {
      if (!map.current) return

      if (drawingEnabled) {
        if (!drawControl.current) {
          if (map.current.isStyleLoaded()) {
            addDrawControl()
          } else {
            map.current.once("idle", () => {
              if (drawingEnabled && !drawControl.current) {
                addDrawControl()
              }
            })
          }
        }
      } else {
        removeDrawControl()
      }
    }, [drawingEnabled, addDrawControl, removeDrawControl])

    useEffect(() => {
      if (drawnGeometry === null) {
        drawnGeometryRef.current = null
      }
    }, [drawnGeometry])

    return (
      <Box
        ref={outerContainer}
        position="relative"
        width="100%"
        height={height}
      >
        <Box
          ref={mapContainer}
          className={className}
          height="100%"
          width="100%"
          borderRadius="md"
          overflow="hidden"
        />
        <MapControls
          showAOIs={showAOIs}
          showScenes={showScenes}
          onToggleAOIs={setShowAOIs}
          onToggleScenes={setShowScenes}
          hideSceneControls={!showScenesLayer}
          aois={aois}
          scenes={scenes}
          showSatelliteImagery={showSatelliteImagery}
          onToggleSatelliteImagery={setShowSatelliteImagery}
          satelliteImagerySceneId={satelliteImagerySceneId}
        />
        <MapSearch
          aois={aois}
          onLocationSelect={(lat, lng, zoom, bounds) => {
            if (map.current) {
              if (bounds) {
                map.current.fitBounds(
                  [
                    [bounds[0], bounds[1]],
                    [bounds[2], bounds[3]],
                  ],
                  {
                    padding: 50,
                    maxZoom: 18,
                  }
                )
              } else {
                map.current.flyTo({
                  center: [lng, lat],
                  zoom: zoom || 14,
                  essential: true,
                })
              }
            }
          }}
        />
        {children}
      </Box>
    )
  }
)

function getMapStyle(theme: string | undefined): maplibregl.StyleSpecification {
  const isDark = theme === "dark"

  return {
    version: 8,
    sources: {
      osm: {
        type: "raster",
        tiles: [
          "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png",
          "https://b.tile.openstreetmap.org/{z}/{x}/{y}.png",
          "https://c.tile.openstreetmap.org/{z}/{x}/{y}.png",
        ],
        tileSize: 256,
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      },
    },
    layers: [
      {
        id: "osm",
        type: "raster",
        source: "osm",
        paint: isDark
          ? {
              "raster-brightness-min": 0.05,
              "raster-brightness-max": 0.85,
              "raster-contrast": 0.2,
              "raster-saturation": -0.5,
            }
          : {},
      },
    ],
  }
}

function getAerialStyle(): maplibregl.StyleSpecification {
  return {
    version: 8,
    sources: {
      aerial: {
        type: "raster",
        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],
        tileSize: 256,
        attribution:
          "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community",
      },
    },
    layers: [
      {
        id: "aerial",
        type: "raster",
        source: "aerial",
      },
    ],
  }
}

function getSentinel2Style(): maplibregl.StyleSpecification {
  return {
    version: 8,
    sources: {
      sentinel2: {
        type: "raster",
        tiles: [`${config.apiUrl}/api/v1/sentinel2-mosaic/{z}/{x}/{y}.png`],
        tileSize: 256,
        maxzoom: 14,
        attribution:
          'Sentinel-2 imagery &copy; <a href="https://dataspace.copernicus.eu/">Copernicus Data Space</a>',
      },
    },
    layers: [
      {
        id: "sentinel2",
        type: "raster",
        source: "sentinel2",
      },
    ],
  }
}

function getStyleForLayer(
  layerId: "osm" | "aerial" | "sentinel2",
  theme: string | undefined
): maplibregl.StyleSpecification {
  switch (layerId) {
    case "aerial":
      return getAerialStyle()
    case "sentinel2":
      return getSentinel2Style()
    default:
      return getMapStyle(theme)
  }
}

export default MapView
