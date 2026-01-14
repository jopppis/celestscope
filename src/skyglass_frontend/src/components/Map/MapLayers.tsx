import { centroid } from "@turf/turf"
import type { Feature, Polygon } from "geojson"
import type maplibregl from "maplibre-gl"
import { parse as wktToGeoJSON } from "wellknown"
import type { ScenePublicWithRelations_Output } from "@/client"

export interface AOI {
  id: string
  monitoringId: string
  monitoringName: string
  monitoringType: string
  active: boolean
  geometry: string
  createdAt: string
  name: string
}

const getAOIColor = (active: boolean): string => {
  return active ? "#22c55e" : "#6b7280"
}

const getSceneColor = (
  processed: boolean,
  alertTriggered?: boolean
): string => {
  if (!processed) return "#eab308"
  if (alertTriggered) return "#ef4444"
  return "#22c55e"
}

// Store event handlers to allow proper cleanup
const aoiHandlers = {
  mouseenter: () => {},
  mouseleave: () => {},
}

export const updateAOILayer = (
  map: maplibregl.Map,
  aois: AOI[],
  show: boolean
) => {
  const sourceId = "aois"
  const layerId = "aois-layer"
  const outlineLayerId = "aois-outline"
  const markerSourceId = "aois-markers"
  const markerLayerId = "aois-markers-layer"

  // Remove existing event listeners before removing layers
  if (map.getLayer(layerId)) {
    map.off("mouseenter", layerId, aoiHandlers.mouseenter)
    map.off("mouseleave", layerId, aoiHandlers.mouseleave)
    map.removeLayer(layerId)
  }
  if (map.getLayer(outlineLayerId)) {
    map.removeLayer(outlineLayerId)
  }
  if (map.getLayer(markerLayerId)) {
    map.off("mouseenter", markerLayerId, aoiHandlers.mouseenter)
    map.off("mouseleave", markerLayerId, aoiHandlers.mouseleave)
    map.removeLayer(markerLayerId)
  }
  if (map.getSource(sourceId)) {
    map.removeSource(sourceId)
  }
  if (map.getSource(markerSourceId)) {
    map.removeSource(markerSourceId)
  }

  if (show && aois.length > 0) {
    const features = aois
      .map((aoi) => {
        try {
          const geometry = wktToGeoJSON(aoi.geometry)
          if (!geometry) {
            console.error(
              `Failed to parse AOI geometry for ${aoi.id}: Invalid WKT`
            )
            return null
          }
          return {
            type: "Feature" as const,
            geometry,
            properties: {
              id: aoi.id,
              monitoringId: aoi.monitoringId,
              monitoringName: aoi.monitoringName,
              monitoringType: aoi.monitoringType,
              active: aoi.active,
              createdAt: aoi.createdAt,
              name: aoi.name,
              color: getAOIColor(aoi.active),
              geometry: aoi.geometry,
            },
          }
        } catch (error) {
          console.error(`Failed to parse AOI geometry for ${aoi.id}:`, error)
          return null
        }
      })
      .filter((f) => f !== null)

    if (features.length === 0) return

    map.addSource(sourceId, {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features,
      },
    })

    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": 0.05,
      },
    })

    map.addLayer({
      id: outlineLayerId,
      type: "line",
      source: sourceId,
      paint: {
        "line-color": ["get", "color"],
        "line-width": 2,
      },
    })

    // Create centroid markers
    const markerFeatures = features
      .map((feature) => {
        try {
          const centroidFeature = centroid(feature as Feature<Polygon>)
          return {
            ...centroidFeature,
            properties: feature.properties,
          }
        } catch (error) {
          console.error(
            `Failed to calculate centroid for AOI ${feature.properties.id}:`,
            error
          )
          return null
        }
      })
      .filter((f) => f !== null)

    if (markerFeatures.length > 0) {
      map.addSource(markerSourceId, {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: markerFeatures,
        },
      })

      map.addLayer({
        id: markerLayerId,
        type: "circle",
        source: markerSourceId,
        paint: {
          "circle-radius": 6,
          "circle-color": ["get", "color"],
          "circle-stroke-width": 2,
          "circle-stroke-color": "#ffffff",
        },
      })
    }

    // Store handler references for cleanup
    aoiHandlers.mouseenter = () => {
      map.getCanvas().style.cursor = "pointer"
    }
    aoiHandlers.mouseleave = () => {
      map.getCanvas().style.cursor = ""
    }

    map.on("mouseenter", layerId, aoiHandlers.mouseenter)
    map.on("mouseleave", layerId, aoiHandlers.mouseleave)
    if (map.getLayer(markerLayerId)) {
      map.on("mouseenter", markerLayerId, aoiHandlers.mouseenter)
      map.on("mouseleave", markerLayerId, aoiHandlers.mouseleave)
    }
  }
}

// Store event handlers to allow proper cleanup
const sceneHandlers = {
  mouseenter: () => {},
  mouseleave: () => {},
}

export const updateScenesLayer = (
  map: maplibregl.Map,
  scenes: ScenePublicWithRelations_Output[],
  show: boolean
) => {
  const sourceId = "scenes"
  const layerId = "scenes-layer"
  const outlineLayerId = "scenes-outline"
  const markerSourceId = "scenes-markers"
  const markerLayerId = "scenes-markers-layer"

  // Remove existing event listeners before removing layers
  if (map.getLayer(layerId)) {
    map.off("mouseenter", layerId, sceneHandlers.mouseenter)
    map.off("mouseleave", layerId, sceneHandlers.mouseleave)
    map.removeLayer(layerId)
  }
  if (map.getLayer(outlineLayerId)) {
    map.removeLayer(outlineLayerId)
  }
  if (map.getLayer(markerLayerId)) {
    map.off("mouseenter", markerLayerId, sceneHandlers.mouseenter)
    map.off("mouseleave", markerLayerId, sceneHandlers.mouseleave)
    map.removeLayer(markerLayerId)
  }
  if (map.getSource(sourceId)) {
    map.removeSource(sourceId)
  }
  if (map.getSource(markerSourceId)) {
    map.removeSource(markerSourceId)
  }

  if (show && scenes.length > 0) {
    const features = scenes
      .map((scene) => {
        try {
          if (!scene.geometry) {
            return null
          }
          const geometry = wktToGeoJSON(scene.geometry)
          if (!geometry) {
            console.error(
              `Failed to parse scene geometry for ${scene.id}: Invalid WKT`
            )
            return null
          }
          const properties: Record<string, string | number | boolean> = {
            id: scene.id,
            datatakeId: scene.datatake_id,
            processed: scene.processed ?? false,
            createdAt: scene.created_at,
            color: getSceneColor(
              scene.processed ?? false,
              scene.interpretation?.alert_triggered ?? undefined
            ),
          }
          if (scene.interpretation?.alert_triggered !== undefined) {
            properties.alertTriggered = scene.interpretation.alert_triggered
          }
          if (scene.cloud_cover !== null && scene.cloud_cover !== undefined) {
            properties.cloudCover = scene.cloud_cover
          }
          return {
            type: "Feature" as const,
            geometry,
            properties,
          }
        } catch (error) {
          console.error(
            `Failed to parse scene geometry for ${scene.id}:`,
            error
          )
          return null
        }
      })
      .filter((f) => f !== null)

    if (features.length === 0) return

    map.addSource(sourceId, {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features,
      },
    })

    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": 0.05,
      },
    })

    map.addLayer({
      id: outlineLayerId,
      type: "line",
      source: sourceId,
      paint: {
        "line-color": ["get", "color"],
        "line-width": 1,
        "line-dasharray": [2, 2],
      },
    })

    // Create centroid markers
    const markerFeatures = features
      .map((feature) => {
        try {
          const centroidFeature = centroid(feature as Feature<Polygon>)
          return {
            ...centroidFeature,
            properties: feature.properties,
          }
        } catch (error) {
          console.error(
            `Failed to calculate centroid for scene ${feature.properties.id}:`,
            error
          )
          return null
        }
      })
      .filter((f) => f !== null)

    if (markerFeatures.length > 0) {
      map.addSource(markerSourceId, {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: markerFeatures,
        },
      })

      map.addLayer({
        id: markerLayerId,
        type: "circle",
        source: markerSourceId,
        paint: {
          "circle-radius": 6,
          "circle-color": ["get", "color"],
          "circle-stroke-width": 2,
          "circle-stroke-color": "#ffffff",
        },
      })
    }

    // Store handler references for cleanup
    sceneHandlers.mouseenter = () => {
      map.getCanvas().style.cursor = "pointer"
    }
    sceneHandlers.mouseleave = () => {
      map.getCanvas().style.cursor = ""
    }

    map.on("mouseenter", layerId, sceneHandlers.mouseenter)
    map.on("mouseleave", layerId, sceneHandlers.mouseleave)
    if (map.getLayer(markerLayerId)) {
      map.on("mouseenter", markerLayerId, sceneHandlers.mouseenter)
      map.on("mouseleave", markerLayerId, sceneHandlers.mouseleave)
    }
  }
}

let currentSatelliteTileUrl: string | null = null

export const updateSatelliteImageryLayer = (
  map: maplibregl.Map,
  tileUrl: string | null,
  show: boolean
) => {
  const sourceId = "satellite-imagery"
  const layerId = "satellite-imagery-layer"

  const targetTileUrl = show ? tileUrl : null

  // Skip if nothing changed
  if (targetTileUrl === currentSatelliteTileUrl) {
    return
  }

  // Remove existing layer and source
  try {
    if (map.getLayer(layerId)) {
      map.removeLayer(layerId)
    }
    if (map.getSource(sourceId)) {
      map.removeSource(sourceId)
    }
  } catch {
    // Ignore errors during cleanup
  }

  currentSatelliteTileUrl = targetTileUrl

  if (targetTileUrl) {
    map.addSource(sourceId, {
      type: "raster",
      tiles: [targetTileUrl],
      tileSize: 256,
    })

    const layerConfig = {
      id: layerId,
      type: "raster" as const,
      source: sourceId,
      paint: {
        "raster-opacity": 0.9,
      },
    }

    const aoisLayerExists = map.getLayer("aois-layer")
    if (aoisLayerExists) {
      map.addLayer(layerConfig, "aois-layer")
    } else {
      map.addLayer(layerConfig)
    }
  }
}

export interface SelectedFeatures {
  aois: Array<{
    id: string
    monitoringId: string
    monitoringName: string
    monitoringType: string
    active: boolean
    name: string
    geometry: string
  }>
  scenes: Array<{
    id: string
    datatakeId: string
    processed: boolean
    alertTriggered?: boolean
    cloudCover?: number
    createdAt: string
  }>
}

export const setupCombinedClickHandler = (
  map: maplibregl.Map,
  onFeaturesSelected?: (features: SelectedFeatures) => void,
  isDrawing?: () => boolean
) => {
  const handleClick = (e: maplibregl.MapMouseEvent) => {
    if (isDrawing?.()) return

    // Check if layers exist before querying
    const aoiLayerExists = map.getLayer("aois-layer")
    const aoiMarkerLayerExists = map.getLayer("aois-markers-layer")
    const sceneLayerExists = map.getLayer("scenes-layer")
    const sceneMarkerLayerExists = map.getLayer("scenes-markers-layer")

    const aoiFeatures =
      aoiLayerExists || aoiMarkerLayerExists
        ? map.queryRenderedFeatures(e.point, {
            layers: ["aois-layer", "aois-markers-layer"],
          })
        : []
    const sceneFeatures =
      sceneLayerExists || sceneMarkerLayerExists
        ? map.queryRenderedFeatures(e.point, {
            layers: ["scenes-layer", "scenes-markers-layer"],
          })
        : []

    // Extract AOI data from features and deduplicate by monitoringId
    // (both marker and polygon layers can return the same AOI)
    const aoiMap = new Map<
      string,
      {
        id: string
        monitoringId: string
        monitoringName: string
        monitoringType: string
        active: boolean
        name: string
        geometry: string
      }
    >()

    for (const feature of aoiFeatures) {
      const monitoringId = feature.properties?.monitoringId || ""
      if (monitoringId && !aoiMap.has(monitoringId)) {
        aoiMap.set(monitoringId, {
          id: feature.properties?.id || "",
          monitoringId,
          monitoringName: feature.properties?.monitoringName || "Unknown",
          monitoringType: feature.properties?.monitoringType || "",
          active: Boolean(feature.properties?.active),
          name: feature.properties?.name || "",
          geometry: feature.properties?.geometry || "",
        })
      }
    }
    const aois = Array.from(aoiMap.values())

    // Extract scene data from features and deduplicate by id
    // (both marker and polygon layers can return the same scene)
    const sceneMap = new Map<
      string,
      {
        id: string
        datatakeId: string
        processed: boolean
        alertTriggered?: boolean
        cloudCover?: number
        createdAt: string
      }
    >()

    for (const feature of sceneFeatures) {
      const id = feature.properties?.id || ""
      if (id && !sceneMap.has(id)) {
        sceneMap.set(id, {
          id,
          datatakeId: feature.properties?.datatakeId || "Unknown",
          processed: Boolean(feature.properties?.processed),
          alertTriggered: Boolean(feature.properties?.alertTriggered),
          cloudCover:
            typeof feature.properties?.cloudCover === "number"
              ? feature.properties.cloudCover
              : undefined,
          createdAt: feature.properties?.createdAt || new Date().toISOString(),
        })
      }
    }
    const scenes = Array.from(sceneMap.values())

    // Call the callback with the selected features (empty arrays close the panel)
    onFeaturesSelected?.({ aois, scenes })
  }

  map.off("click", handleClick)
  map.on("click", handleClick)
}
