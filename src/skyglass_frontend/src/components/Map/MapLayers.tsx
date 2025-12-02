import type maplibregl from "maplibre-gl"

export interface AOI {
  id: string
  name: string
  geometry: GeoJSON.Geometry
}

export interface SatelliteScene {
  id: string
  geometry: GeoJSON.Geometry
  acquisitionDate: string
  cloudCover?: number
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
    map.addSource(sourceId, {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features: aois.map((aoi) => ({
          type: "Feature",
          geometry: aoi.geometry,
          properties: { id: aoi.id, name: aoi.name },
        })),
      },
    })

    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": "#3b82f6",
        "fill-opacity": 0.2,
      },
    })

    map.addLayer({
      id: outlineLayerId,
      type: "line",
      source: sourceId,
      paint: {
        "line-color": "#3b82f6",
        "line-width": 2,
      },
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
    map.addSource(sourceId, {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features: scenes.map((scene) => ({
          type: "Feature",
          geometry: scene.geometry,
          properties: {
            id: scene.id,
            acquisitionDate: scene.acquisitionDate,
            cloudCover: scene.cloudCover,
          },
        })),
      },
    })

    map.addLayer({
      id: layerId,
      type: "fill",
      source: sourceId,
      paint: {
        "fill-color": "#10b981",
        "fill-opacity": 0.15,
      },
    })

    map.addLayer({
      id: outlineLayerId,
      type: "line",
      source: sourceId,
      paint: {
        "line-color": "#10b981",
        "line-width": 1,
        "line-dasharray": [2, 2],
      },
    })
  }
}
