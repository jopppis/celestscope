import { Box } from "@chakra-ui/react"
import { MaplibreTerradrawControl } from "@watergis/maplibre-gl-terradraw"
import type { ScenePublicWithRelations } from "@/client"
import "@watergis/maplibre-gl-terradraw/dist/maplibre-gl-terradraw.css"
import type { Feature, Polygon } from "geojson"
import { type StyleItem, StyleSwitcherControl } from "map-gl-style-switcher"
import "map-gl-style-switcher/dist/map-gl-style-switcher.css"
import maplibregl from "maplibre-gl"
import "maplibre-gl/dist/maplibre-gl.css"
import { useTheme } from "next-themes"
import { useCallback, useEffect, useRef, useState } from "react"
import MapControls from "./MapControls"
import {
  type AOI,
  setupCombinedClickHandler,
  updateAOILayer,
  updateScenesLayer,
} from "./MapLayers"

interface MapViewProps {
  /** Initial center coordinates [longitude, latitude] */
  initialCenter?: [number, number]
  /** Initial zoom level */
  initialZoom?: number
  /** Initial map layer/style */
  initialLayer?: "osm" | "aerial"
  /** Initial bounds [[west, south], [east, north]] */
  initialBounds?: [[number, number], [number, number]]
  /** Height of the map container */
  height?: string
  /** Callback when map is loaded */
  onMapLoad?: (map: maplibregl.Map) => void
  /** Callback when map center or zoom changes */
  onMapMove?: (center: [number, number], zoom: number) => void
  /** Callback when map layer changes */
  onLayerChange?: (layerId: "osm" | "aerial") => void
  /** Additional CSS classes */
  className?: string
  /** Areas of Interest to display */
  aois?: AOI[]
  /** Satellite scenes to display */
  scenes?: ScenePublicWithRelations[]
  /** Whether drawing mode is enabled */
  drawingEnabled?: boolean
  /** Current drawn geometry from parent (used to clear ref when wizard closes) */
  drawnGeometry?: Feature<Polygon> | null
  /** Callback when geometry is drawn/changed */
  onGeometryChange?: (geometry: Feature<Polygon> | null) => void
  /** Callback to zoom to AOIs by status */
  onZoomToAOIs?: (active: boolean) => void
  /** Callback to zoom to scenes by status */
  onZoomToScenes?: (status: "processed" | "unprocessed" | "alert") => void
  /** Show scenes layer and controls (default: false) */
  showScenesLayer?: boolean
  /** Callback when AOI is clicked in popup */
  onAOIClick?: (monitoringId: string) => void
  /** Callback when scene is clicked in popup */
  onSceneClick?: (sceneId: string) => void
}

const mapStyles: StyleItem[] = [
  {
    id: "osm",
    name: "OpenStreetMap",
    styleUrl: "osm",
    image: "https://jopppis.github.io/skyglass-pages/osm.jpg",
    description: "OpenStreetMap",
  },
  {
    id: "aerial",
    name: "Aerial",
    styleUrl: "aerial",
    image: "https://jopppis.github.io/skyglass-pages/world_imagery.jpeg",
    description: "Satellite and aerial imagery from Esri",
  },
]

const MapView = ({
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
  onZoomToAOIs,
  onZoomToScenes,
  showScenesLayer = false,
  onAOIClick,
  onSceneClick,
}: MapViewProps) => {
  const mapContainer = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const drawControl = useRef<MaplibreTerradrawControl | null>(null)
  const drawingEnabledRef = useRef(drawingEnabled)
  const drawnGeometryRef = useRef<Feature<Polygon> | null>(null)
  const addDrawControlRef = useRef<(() => void) | null>(null)
  const saveAndRemoveDrawControlRef = useRef<(() => void) | null>(null)
  const initialCenterRef = useRef(initialCenter)
  const initialZoomRef = useRef(initialZoom)
  const initialLayerRef = useRef(initialLayer)
  const initialBoundsRef = useRef(initialBounds)
  const onMapLoadRef = useRef(onMapLoad)
  const onMapMoveRef = useRef(onMapMove)
  const onLayerChangeRef = useRef(onLayerChange)
  const onAOIClickRef = useRef(onAOIClick)
  const onSceneClickRef = useRef(onSceneClick)
  const aoisRef = useRef(aois)
  const scenesRef = useRef(scenes)
  const showAOIsRef = useRef(true)
  const showScenesRef = useRef(showScenesLayer)
  const showScenesLayerRef = useRef(showScenesLayer)
  const { resolvedTheme } = useTheme()
  const [showAOIs, setShowAOIs] = useState(true)
  const [showScenes, setShowScenes] = useState(showScenesLayer)
  const [currentLayer, setCurrentLayer] = useState<"osm" | "aerial">(
    initialLayer
  )

  drawingEnabledRef.current = drawingEnabled
  onMapLoadRef.current = onMapLoad
  onMapMoveRef.current = onMapMove
  onLayerChangeRef.current = onLayerChange
  onAOIClickRef.current = onAOIClick
  onSceneClickRef.current = onSceneClick
  aoisRef.current = aois
  scenesRef.current = scenes
  showAOIsRef.current = showAOIs
  showScenesRef.current = showScenes
  showScenesLayerRef.current = showScenesLayer

  const checkForFeatures = useCallback(() => {
    if (!drawControl.current || !onGeometryChange) return

    const terraDraw = drawControl.current.getTerraDrawInstance()
    if (terraDraw) {
      const snapshot = terraDraw.getSnapshot()
      const polygons = snapshot.filter(
        (f: Feature) =>
          f.geometry.type === "Polygon" && f.properties?.mode !== "select"
      )

      if (polygons.length > 1) {
        const idsToRemove = polygons.slice(0, -1).map((f) => f.id as string)
        terraDraw.removeFeatures(idsToRemove)
      }

      if (polygons.length > 0) {
        const lastPolygon = polygons[polygons.length - 1] as Feature<Polygon>
        drawnGeometryRef.current = lastPolygon
        onGeometryChange(lastPolygon)
      } else {
        drawnGeometryRef.current = null
        onGeometryChange(null)
      }
    }
  }, [onGeometryChange])

  const addDrawControl = useCallback(() => {
    if (!map.current || drawControl.current) return

    const draw = new MaplibreTerradrawControl({
      modes: ["polygon", "rectangle", "select", "delete-selection", "delete"],
      open: true,
    })
    map.current.addControl(draw, "top-left")
    drawControl.current = draw

    const initTerraDraw = () => {
      const terraDraw = draw.getTerraDrawInstance()
      if (terraDraw?.enabled) {
        terraDraw.setMode("polygon")
        if (drawnGeometryRef.current) {
          terraDraw.addFeatures([
            {
              ...drawnGeometryRef.current,
              properties: {
                ...drawnGeometryRef.current.properties,
                mode: "polygon",
              },
            },
          ])
        }
        terraDraw.on("change", checkForFeatures)
      } else {
        requestAnimationFrame(initTerraDraw)
      }
    }
    requestAnimationFrame(initTerraDraw)
  }, [checkForFeatures])

  const saveAndRemoveDrawControl = useCallback(() => {
    if (!map.current || !drawControl.current) return

    const terraDraw = drawControl.current.getTerraDrawInstance()
    if (terraDraw) {
      const snapshot = terraDraw.getSnapshot()
      const polygons = snapshot.filter(
        (f: Feature) =>
          f.geometry.type === "Polygon" && f.properties?.mode !== "select"
      )
      if (polygons.length > 0) {
        drawnGeometryRef.current = polygons[
          polygons.length - 1
        ] as Feature<Polygon>
      }
    }
    map.current.removeControl(drawControl.current)
    drawControl.current = null
  }, [])

  const removeDrawControl = useCallback(() => {
    if (!map.current || !drawControl.current) return

    const terraDraw = drawControl.current.getTerraDrawInstance()
    if (terraDraw) {
      terraDraw.off("change", checkForFeatures)
      terraDraw.clear()
    }
    map.current.removeControl(drawControl.current)
    drawControl.current = null
  }, [checkForFeatures])

  addDrawControlRef.current = addDrawControl
  saveAndRemoveDrawControlRef.current = saveAndRemoveDrawControl

  useEffect(() => {
    if (!mapContainer.current || map.current) return

    const mapOptions: maplibregl.MapOptions = {
      container: mapContainer.current,
      style:
        initialLayerRef.current === "aerial"
          ? getAerialStyle()
          : getMapStyle(resolvedTheme),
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
    map.current.addControl(new maplibregl.FullscreenControl(), "top-right")
    map.current.addControl(
      new maplibregl.GeolocateControl({
        positionOptions: {
          enableHighAccuracy: true,
        },
        trackUserLocation: true,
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
          const layerId = to.id as "osm" | "aerial"
          const style =
            layerId === "aerial" ? getAerialStyle() : getMapStyle(resolvedTheme)
          map.current.setStyle(style)

          setCurrentLayer(layerId)

          if (onLayerChangeRef.current) {
            onLayerChangeRef.current(layerId)
          }

          map.current.once("idle", () => {
            if (map.current) {
              updateAOILayer(map.current, aoisRef.current, showAOIsRef.current)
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
        setupCombinedClickHandler(
          map.current,
          onAOIClickRef.current,
          onSceneClickRef.current
        )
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
  }, [resolvedTheme])

  useEffect(() => {
    if (map.current && resolvedTheme) {
      saveAndRemoveDrawControl()
      const style =
        currentLayer === "aerial"
          ? getAerialStyle()
          : getMapStyle(resolvedTheme)
      map.current.setStyle(style)

      map.current.once("idle", () => {
        if (map.current) {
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
    <Box position="relative" width="100%" height={height}>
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
        onZoomToAOIs={onZoomToAOIs}
        onZoomToScenes={onZoomToScenes}
        hideSceneControls={!showScenesLayer}
        aois={aois}
        scenes={scenes}
      />
    </Box>
  )
}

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

export default MapView
