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

  let minLng = Infinity
  let minLat = Infinity
  let maxLng = -Infinity
  let maxLat = -Infinity
  let hasCoords = false

  for (const item of items) {
    try {
      const geojson = wktToGeoJSON(item.geometry)
      if (geojson && "coordinates" in geojson && geojson.type === "Polygon") {
        for (const coord of geojson.coordinates[0] as [number, number][]) {
          minLng = Math.min(minLng, coord[0])
          maxLng = Math.max(maxLng, coord[0])
          minLat = Math.min(minLat, coord[1])
          maxLat = Math.max(maxLat, coord[1])
          hasCoords = true
        }
      }
    } catch (error) {
      console.error("Failed to parse geometry:", error)
    }
  }

  if (!hasCoords) {
    return undefined
  }

  return [
    [minLng, minLat],
    [maxLng, maxLat],
  ]
}

/**
 * Calculate the bounding box for a single WKT geometry string
 * @param wkt - WKT geometry string
 * @returns Bounds array [[west, south], [east, north]] or undefined if invalid
 */
export const calculateBoundsFromWKT = (
  wkt: string
): [[number, number], [number, number]] | undefined => {
  try {
    const geojson = wktToGeoJSON(wkt)
    if (!geojson || !("coordinates" in geojson) || geojson.type !== "Polygon") {
      return undefined
    }

    let minLng = Infinity
    let minLat = Infinity
    let maxLng = -Infinity
    let maxLat = -Infinity

    for (const coord of geojson.coordinates[0] as [number, number][]) {
      minLng = Math.min(minLng, coord[0])
      maxLng = Math.max(maxLng, coord[0])
      minLat = Math.min(minLat, coord[1])
      maxLat = Math.max(maxLat, coord[1])
    }

    return [
      [minLng, minLat],
      [maxLng, maxLat],
    ]
  } catch (error) {
    console.error("Failed to parse geometry:", error)
    return undefined
  }
}
