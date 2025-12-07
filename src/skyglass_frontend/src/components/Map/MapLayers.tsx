import { type ScenePublicWithSignedURL, ScenesService } from "@/client"
import maplibregl from "maplibre-gl"
import { parse as wktToGeoJSON } from "wellknown"

function formatMonitoringType(type: string): string {
  return type
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ")
}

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
  const handleClick = async (e: maplibregl.MapMouseEvent) => {
    const aoiFeatures = map.queryRenderedFeatures(e.point, {
      layers: ["aois-layer"],
    })
    const sceneFeatures = map.queryRenderedFeatures(e.point, {
      layers: ["scenes-layer"],
    })

    if (aoiFeatures.length === 0 && sceneFeatures.length === 0) return

    const getSceneStatusText = (props: Record<string, unknown>) => {
      if (!props?.processed) return "Unprocessed"
      if (props?.alertTriggered) return "Alert Triggered"
      return "Processed"
    }

    const getSceneStatusColor = (props: Record<string, unknown>) => {
      if (!props?.processed) return "#eab308"
      if (props?.alertTriggered) return "#ef4444"
      return "#22c55e"
    }

    const getSceneStatusBg = (props: Record<string, unknown>) => {
      if (!props?.processed) return "#fef3c7"
      if (props?.alertTriggered) return "#fee2e2"
      return "#dcfce7"
    }

    let popupContent = `<div style="font-family: system-ui, sans-serif; width: 280px;">`

    if (aoiFeatures.length > 0) {
      popupContent += `
        <div style="margin-bottom: ${sceneFeatures.length > 0 ? "8px" : "0"};">
          <h4 style="margin: 0 0 6px 0; padding: 0 4px; font-size: 13px; font-weight: 600; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">
            Monitoring Areas (${aoiFeatures.length})
          </h4>
          <div style="max-height: 180px; overflow-y: auto; overflow-x: hidden;">
            ${aoiFeatures
              .map((feature) => {
                const props = feature.properties
                const statusColor = props?.active ? "#22c55e" : "#6b7280"
                const statusBg = props?.active ? "#dcfce7" : "#f3f4f6"
                return `
                  <div style="padding: 6px 4px; ${aoiFeatures.length > 1 ? "border-top: 1px solid #e5e7eb;" : ""}">
                    <div style="margin-bottom: 4px;">
                      <div style="font-size: 14px; font-weight: 600; color: #1f2937; margin-bottom: 4px; word-wrap: break-word;">
                        ${props?.monitoringName || "Unknown"}
                      </div>
                      <span style="display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 500; background-color: ${statusBg}; color: ${statusColor};">
                        ${props?.active ? "● Active" : "● Inactive"}
                      </span>
                    </div>
                    <div style="font-size: 12px; color: #6b7280;">
                      ${props?.monitoringType ? formatMonitoringType(props.monitoringType) : "N/A"}
                    </div>
                  </div>
                `
              })
              .join("")}
          </div>
        </div>
      `
    }

    if (sceneFeatures.length > 0) {
      popupContent += `
        <div${aoiFeatures.length > 0 ? ' style="border-top: 2px solid #e5e7eb; padding-top: 8px;"' : ""}>
          <h4 style="margin: 0 0 6px 0; padding: 0 4px; font-size: 13px; font-weight: 600; color: #6b7280; text-transform: uppercase; letter-spacing: 0.5px;">
            Scenes (${sceneFeatures.length})
          </h4>
          <div style="max-height: 180px; overflow-y: auto; overflow-x: hidden;">
            ${sceneFeatures
              .map((feature) => {
                const props = feature.properties
                const statusColor = getSceneStatusColor(props)
                const statusBg = getSceneStatusBg(props)
                const statusText = getSceneStatusText(props)
                return `
                  <div style="padding: 6px 4px; ${sceneFeatures.length > 1 ? "border-top: 1px solid #e5e7eb;" : ""}">
                    <div style="margin-bottom: 4px;">
                      <div style="font-size: 14px; font-weight: 600; color: #1f2937; margin-bottom: 4px; word-wrap: break-word;">
                        ${props?.imageId?.substring(0, 12) || "Unknown"}
                      </div>
                      <span style="display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 500; background-color: ${statusBg}; color: ${statusColor};">
                        ${statusText === "Alert Triggered" ? "⚠ " : "● "}${statusText}
                      </span>
                    </div>
                    <div id="scene-image-${props?.id}" style="margin: 8px 0; width: 100%; min-height: 60px; display: flex; align-items: center; justify-content: center; background-color: #f3f4f6; border-radius: 4px; color: #6b7280; font-size: 12px;">
                      Loading image...
                    </div>
                    <div style="font-size: 12px; color: #6b7280; word-wrap: break-word;">
                      ${new Date(props?.createdAt).toLocaleString()}
                      ${props?.cloudCover !== null && props?.cloudCover !== undefined ? ` • ${Math.round(props.cloudCover)}% cloud` : ""}
                    </div>
                  </div>
                `
              })
              .join("")}
          </div>
        </div>
      `
    }

    popupContent += "</div>"

    const popup = new maplibregl.Popup({ maxWidth: "300px" })
      .setLngLat(e.lngLat)
      .setHTML(popupContent)
      .addTo(map)

    // Fetch signed URLs for scenes
    if (sceneFeatures.length > 0) {
      for (const feature of sceneFeatures) {
        const sceneId = feature.properties?.id
        if (!sceneId) continue

        try {
          const scene = await ScenesService.readScene({ sceneId })
          const container = popup
            .getElement()
            ?.querySelector(`#scene-image-${sceneId}`) as HTMLElement
          if (container && scene.signed_url) {
            container.style.backgroundColor = "transparent"
            container.innerHTML = `<img src="${scene.signed_url}" alt="Scene thumbnail" style="width: 100%; height: auto; max-height: 200px; object-fit: contain; border-radius: 4px; display: block;" />`
          } else if (container) {
            container.innerHTML = `<div style="width: 100%; min-height: 60px; display: flex; align-items: center; justify-content: center; font-size: 11px; color: #9ca3af;">No image available</div>`
          }
        } catch (error) {
          console.error(`Failed to fetch scene ${sceneId}:`, error)
          const container = popup
            .getElement()
            ?.querySelector(`#scene-image-${sceneId}`)
          if (container) {
            container.innerHTML = `<div style="width: 100%; min-height: 60px; display: flex; align-items: center; justify-content: center; font-size: 11px; color: #ef4444;">Failed to load image</div>`
          }
        }
      }
    }
  }

  map.off("click", handleClick)
  map.on("click", handleClick)
}
