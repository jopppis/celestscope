/**
 * Area calculation utilities for monitoring AOIs
 * Separated to allow lazy loading of @turf/area
 */

import { area } from "@turf/area"
import type { Feature, Polygon } from "geojson"
import { parse as wktToGeoJSON } from "wellknown"
import { MAX_AOI_AREA_SQ_KM } from "./monitoring"

/**
 * Calculate and format the area of a polygon geometry
 * @param geometry - The polygon feature to calculate area for
 * @returns Formatted area string with appropriate units (m², ha, or km²)
 */
export const calculateFormattedArea = (
  geometry: Feature<Polygon> | null
): string | null => {
  if (!geometry) return null

  const areaM2 = area(geometry)
  const areaKm2 = areaM2 / 1_000_000
  const areaHa = areaM2 / 10_000

  if (areaKm2 >= 1) {
    return `${areaKm2.toFixed(2)} km²`
  }
  if (areaHa >= 1) {
    return `${areaHa.toFixed(2)} ha`
  }
  return `${areaM2.toFixed(2)} m²`
}

/**
 * Validate AOI area and return error message if invalid
 * @param geometry - The polygon feature to validate
 * @returns Error message if area exceeds maximum, null if valid
 */
export const validateAOIArea = (
  geometry: Feature<Polygon> | null
): string | null => {
  if (!geometry) return null

  const areaM2 = area(geometry)
  const areaKm2 = areaM2 / 1_000_000

  if (areaKm2 > MAX_AOI_AREA_SQ_KM) {
    return `Area (${areaKm2.toFixed(1)} km²) exceeds maximum allowed (${MAX_AOI_AREA_SQ_KM} km²)`
  }

  return null
}

/**
 * Calculate and format the area from a WKT geometry string
 * @param wkt - WKT geometry string
 * @returns Formatted area string or "N/A" if invalid
 */
export const calculateAreaFromWKT = (wkt: string): string => {
  try {
    const geojson = wktToGeoJSON(wkt)
    if (!geojson || !("coordinates" in geojson) || geojson.type !== "Polygon") {
      return "N/A"
    }

    const areaM2 = area(geojson)
    const areaKm2 = areaM2 / 1_000_000
    const areaHa = areaM2 / 10_000

    if (areaKm2 >= 1) {
      return `${areaKm2.toFixed(2)} km²`
    }
    if (areaHa >= 1) {
      return `${areaHa.toFixed(2)} ha`
    }
    return `${areaM2.toFixed(2)} m²`
  } catch (error) {
    console.error("Failed to calculate area:", error)
    return "N/A"
  }
}
