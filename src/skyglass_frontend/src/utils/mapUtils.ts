import maplibregl from "maplibre-gl"
import { parse as wktToGeoJSON } from "wellknown"

export interface GeometryObject {
  geometry: string
}

/**
 * Calculate the bounding box for an array of geometries
 * @param items - Array of objects with WKT geometry strings
 * @returns Bounds array [[west, south], [east, north]] or undefined if no valid geometries
 */
export const calculateBoundsFromGeometries = (
  items: GeometryObject[]
): [[number, number], [number, number]] | undefined => {
  if (items.length === 0) {
    return undefined
  }

  const bounds = new maplibregl.LngLatBounds()
  for (const item of items) {
    try {
      const geojson = wktToGeoJSON(item.geometry)
      if (geojson && "coordinates" in geojson && geojson.type === "Polygon") {
        for (const coord of geojson.coordinates[0] as [number, number][]) {
          bounds.extend(coord)
        }
      }
    } catch (error) {
      console.error("Failed to parse geometry:", error)
    }
  }

  if (bounds.isEmpty()) {
    return undefined
  }

  const sw = bounds.getSouthWest()
  const ne = bounds.getNorthEast()
  return [
    [sw.lng, sw.lat],
    [ne.lng, ne.lat],
  ]
}
