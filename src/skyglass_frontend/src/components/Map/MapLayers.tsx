import type { ScenePublicWithSignedURL } from "@/client"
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
}

export type SatelliteScene = ScenePublicWithSignedURL & {
  alertTriggered?: boolean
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

export const updateAOILayer = (
  map: maplibregl.Map,
  aois: AOI[],
  show: boolean
) => {
  const sourceId = "aois"
  const layerId = "aois-layer"
  const outlineLayerId = "aois-outline"

  if (map.getLayer(layerId)) {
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

    map.on("mouseenter", layerId, () => {
      map.getCanvas().style.cursor = "pointer"
    })
    map.on("mouseleave", layerId, () => {
      map.getCanvas().style.cursor = ""
    })
  }
}

export const updateScenesLayer = (
  map: maplibregl.Map,
  scenes: SatelliteScene[],
  show: boolean
) => {
  const sourceId = "scenes"
  const layerId = "scenes-layer"
  const outlineLayerId = "scenes-outline"

  if (map.getLayer(layerId)) {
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
              scene.alertTriggered
            ),
          }
          if (scene.alertTriggered !== undefined) {
            properties.alertTriggered = scene.alertTriggered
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

    map.on("mouseenter", layerId, () => {
      map.getCanvas().style.cursor = "pointer"
    })
    map.on("mouseleave", layerId, () => {
      map.getCanvas().style.cursor = ""
    })
  }
}

export const setupCombinedClickHandler = (map: maplibregl.Map) => {
  const handleClick = (e: maplibregl.MapMouseEvent) => {
    const aoiFeatures = map.queryRenderedFeatures(e.point, {
      layers: ["aois-layer"],
    })
    const sceneFeatures = map.queryRenderedFeatures(e.point, {
      layers: ["scenes-layer"],
    })

    if (aoiFeatures.length === 0 && sceneFeatures.length === 0) return

    // Extract AOI data from features
    const aois = aoiFeatures.map((feature) => ({
      id: feature.properties?.id || "",
      monitoringName: feature.properties?.monitoringName || "Unknown",
      monitoringType: feature.properties?.monitoringType || "",
      active: Boolean(feature.properties?.active),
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
        <PopupContent aois={aois} scenes={scenes} />
      </ChakraProvider>
    )

    // Create and show popup
    const popup = new maplibregl.Popup({ maxWidth: "320px" })
      .setLngLat(e.lngLat)
      .setDOMContent(container)
      .addTo(map)

    // Cleanup React root when popup is closed
    popup.on("close", () => {
      root.unmount()
    })
  }

  map.off("click", handleClick)
  map.on("click", handleClick)
}
