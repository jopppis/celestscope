import type maplibregl from "maplibre-gl"
import maplibregl from "maplibre-gl"
import { wktToGeoJSON } from "./wktUtils"

export interface AOI {
  id: string
  monitoringId: string
  monitoringName: string
  monitoringType: string
  active: boolean
  geometry: string // WKT format
  createdAt: string
}

export interface SatelliteScene {
  id: string
  imageId: string
  geometry: string // WKT format
  processed: boolean
  alertTriggered?: boolean
  cloudCover?: number
  createdAt: string
}

// Color mapping for monitoring status
const getAOIColor = (active: boolean): string => {
  return active ? "#22c55e" : "#6b7280" // green for active, gray for inactive
}

// Color mapping for scene processing status
const getSceneColor = (
  processed: boolean,
  alertTriggered?: boolean
): string => {
  if (!processed) return "#eab308" // yellow for unprocessed
  if (alertTriggered) return "#ef4444" // red for alert
  return "#22c55e" // green for processed without alert
}

export const updateAOILayer = (
  map: maplibregl.Map,
  aois: AOI[],
  show: boolean
) => {
  const sourceId = "aois"
  const layerId = "aois-layer"
  const outlineLayerId = "aois-outline"

  // Remove existing layers and source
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
    // Convert WKT geometries to GeoJSON
    const features = aois
      .map((aoi) => {
        try {
          const geometry = wktToGeoJSON(aoi.geometry)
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

    // Add fill layer with color based on active status
    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": 0.2,
      },
    })

    // Add outline layer
    map.addLayer({
      id: outlineLayerId,
      type: "line",
      source: sourceId,
      paint: {
        "line-color": ["get", "color"],
        "line-width": 2,
      },
    })

    // Add click handler for popups
    map.on("click", layerId, (e) => {
      if (!e.features || e.features.length === 0) return

      const feature = e.features[0]
      const props = feature.properties

      const popupContent = `
        <div style="font-family: system-ui, sans-serif; min-width: 200px;">
          <h3 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 600;">
            ${props?.monitoringName || "Unknown"}
          </h3>
          <div style="font-size: 14px; color: #666;">
            <p style="margin: 4px 0;">
              <strong>Status:</strong>
              <span style="color: ${props?.active ? "#22c55e" : "#6b7280"}">
                ${props?.active ? "Active" : "Inactive"}
              </span>
            </p>
            <p style="margin: 4px 0;">
              <strong>Type:</strong> ${props?.monitoringType || "N/A"}
            </p>
            <p style="margin: 4px 0;">
              <strong>Created:</strong> ${new Date(props?.createdAt).toLocaleDateString()}
            </p>
          </div>
        </div>
      `

      new maplibregl.Popup()
        .setLngLat(e.lngLat)
        .setHTML(popupContent)
        .addTo(map)
    })

    // Change cursor on hover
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

  // Remove existing layers and source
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
    // Convert WKT geometries to GeoJSON
    const features = scenes
      .map((scene) => {
        try {
          const geometry = wktToGeoJSON(scene.geometry)
          return {
            type: "Feature" as const,
            geometry,
            properties: {
              id: scene.id,
              imageId: scene.imageId,
              processed: scene.processed,
              alertTriggered: scene.alertTriggered,
              cloudCover: scene.cloudCover,
              createdAt: scene.createdAt,
              color: getSceneColor(scene.processed, scene.alertTriggered),
            },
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

    // Add fill layer with color based on processing status
    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": 0.15,
      },
    })

    // Add outline layer with dashed line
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

    // Add click handler for popups
    map.on("click", layerId, (e) => {
      if (!e.features || e.features.length === 0) return

      const feature = e.features[0]
      const props = feature.properties

      const getStatusText = () => {
        if (!props?.processed) return "Unprocessed"
        if (props?.alertTriggered) return "Alert Triggered"
        return "Processed"
      }

      const getStatusColor = () => {
        if (!props?.processed) return "#eab308"
        if (props?.alertTriggered) return "#ef4444"
        return "#22c55e"
      }

      const popupContent = `
        <div style="font-family: system-ui, sans-serif; min-width: 200px;">
          <h3 style="margin: 0 0 8px 0; font-size: 16px; font-weight: 600;">
            Scene ${props?.imageId?.substring(0, 8) || "Unknown"}
          </h3>
          <div style="font-size: 14px; color: #666;">
            <p style="margin: 4px 0;">
              <strong>Status:</strong>
              <span style="color: ${getStatusColor()}">
                ${getStatusText()}
              </span>
            </p>
            ${
              props?.cloudCover !== null && props?.cloudCover !== undefined
                ? `<p style="margin: 4px 0;">
                <strong>Cloud Cover:</strong> ${Math.round(props.cloudCover)}%
              </p>`
                : ""
            }
            <p style="margin: 4px 0;">
              <strong>Acquired:</strong> ${new Date(props?.createdAt).toLocaleDateString()}
            </p>
          </div>
        </div>
      `

      new maplibregl.Popup()
        .setLngLat(e.lngLat)
        .setHTML(popupContent)
        .addTo(map)
    })

    // Change cursor on hover
    map.on("mouseenter", layerId, () => {
      map.getCanvas().style.cursor = "pointer"
    })
    map.on("mouseleave", layerId, () => {
      map.getCanvas().style.cursor = ""
    })
  }
}
