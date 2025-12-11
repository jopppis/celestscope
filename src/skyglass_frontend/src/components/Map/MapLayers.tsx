import type { ScenePublicWithRelations } from "@/client"
import { ChakraProvider, defaultSystem } from "@chakra-ui/react"
import maplibregl from "maplibre-gl"
import { createRoot } from "react-dom/client"
import { parse as wktToGeoJSON } from "wellknown"
import PopupContent from "./PopupContent"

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

  // Remove existing event listeners before removing layers
  if (map.getLayer(layerId)) {
    map.off("mouseenter", layerId, aoiHandlers.mouseenter)
    map.off("mouseleave", layerId, aoiHandlers.mouseleave)
    map.removeLayer(layerId)
  }
  if (map.getLayer(outlineLayerId)) {
    map.removeLayer(outlineLayerId)
  }
  if (map.getSource(sourceId)) {
    map.removeSource(sourceId)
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
        "fill-opacity": 0.2,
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

    // Store handler references for cleanup
    aoiHandlers.mouseenter = () => {
      map.getCanvas().style.cursor = "pointer"
    }
    aoiHandlers.mouseleave = () => {
      map.getCanvas().style.cursor = ""
    }

    map.on("mouseenter", layerId, aoiHandlers.mouseenter)
    map.on("mouseleave", layerId, aoiHandlers.mouseleave)
  }
}

// Store event handlers to allow proper cleanup
const sceneHandlers = {
  mouseenter: () => {},
  mouseleave: () => {},
}

export const updateScenesLayer = (
  map: maplibregl.Map,
  scenes: ScenePublicWithRelations[],
  show: boolean
) => {
  const sourceId = "scenes"
  const layerId = "scenes-layer"
  const outlineLayerId = "scenes-outline"

  // Remove existing event listeners before removing layers
  if (map.getLayer(layerId)) {
    map.off("mouseenter", layerId, sceneHandlers.mouseenter)
    map.off("mouseleave", layerId, sceneHandlers.mouseleave)
    map.removeLayer(layerId)
  }
  if (map.getLayer(outlineLayerId)) {
    map.removeLayer(outlineLayerId)
  }
  if (map.getSource(sourceId)) {
    map.removeSource(sourceId)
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
            imageId: scene.image_id,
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
        "fill-opacity": 0.15,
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

    // Store handler references for cleanup
    sceneHandlers.mouseenter = () => {
      map.getCanvas().style.cursor = "pointer"
    }
    sceneHandlers.mouseleave = () => {
      map.getCanvas().style.cursor = ""
    }

    map.on("mouseenter", layerId, sceneHandlers.mouseenter)
    map.on("mouseleave", layerId, sceneHandlers.mouseleave)
  }
}

export const setupCombinedClickHandler = (
  map: maplibregl.Map,
  onAOIClick?: (monitoringId: string) => void,
  onSceneClick?: (sceneId: string) => void
) => {
  const handleClick = (e: maplibregl.MapMouseEvent) => {
    // Check if layers exist before querying
    const aoiLayerExists = map.getLayer("aois-layer")
    const sceneLayerExists = map.getLayer("scenes-layer")

    const aoiFeatures = aoiLayerExists
      ? map.queryRenderedFeatures(e.point, {
          layers: ["aois-layer"],
        })
      : []
    const sceneFeatures = sceneLayerExists
      ? map.queryRenderedFeatures(e.point, {
          layers: ["scenes-layer"],
        })
      : []

    if (aoiFeatures.length === 0 && sceneFeatures.length === 0) return

    // Extract AOI data from features
    const aois = aoiFeatures.map((feature) => ({
      id: feature.properties?.id || "",
      monitoringId: feature.properties?.monitoringId || "",
      monitoringName: feature.properties?.monitoringName || "Unknown",
      monitoringType: feature.properties?.monitoringType || "",
      active: Boolean(feature.properties?.active),
      name: feature.properties?.name,
    }))

    // Extract scene data from features
    const scenes = sceneFeatures.map((feature) => ({
      id: feature.properties?.id || "",
      imageId: feature.properties?.imageId || "Unknown",
      processed: Boolean(feature.properties?.processed),
      alertTriggered: Boolean(feature.properties?.alertTriggered),
      cloudCover:
        typeof feature.properties?.cloudCover === "number"
          ? feature.properties.cloudCover
          : undefined,
      createdAt: feature.properties?.createdAt || new Date().toISOString(),
    }))

    // Create container for React component
    const container = document.createElement("div")
    const root = createRoot(container)
    root.render(
      <ChakraProvider value={defaultSystem}>
        <PopupContent
          aois={aois}
          scenes={scenes}
          onAOIClick={onAOIClick}
          onSceneClick={onSceneClick}
        />
      </ChakraProvider>
    )

    // Create and show popup
    const popup = new maplibregl.Popup({ maxWidth: "320px" })
      .setLngLat(e.lngLat)
      .setDOMContent(container)
      .addTo(map)

    // Cleanup React root when popup is closed
    popup.on("close", () => {
      // Use setTimeout to unmount after current render cycle completes
      setTimeout(() => {
        root.unmount()
      }, 0)
    })
  }

  map.off("click", handleClick)
  map.on("click", handleClick)
}
