/**
 * Monitoring-related constants and utilities
 */

import { area } from "@turf/area"
import type { Feature, Polygon } from "geojson"

// Validation constants
export const MIN_NAME_LENGTH = 3
export const MIN_DEFINITION_LENGTH = 20
export const MAX_AOI_AREA_SQ_KM = 100

// Monitoring type display names
const MONITORING_TYPE_NAMES: Record<string, string> = {
  natural_language: "Natural Language",
  snow_detection: "Snow Detection",
  wildfire_detection: "Wildfire Detection",
  deforestation_detection: "Deforestation Detection",
  military_buildup_detection: "Military Buildup Detection",
}

/**
 * Convert a monitoring type code to a human-readable display name
 * @param type - The monitoring type code (e.g., "natural_language")
 * @returns The display name (e.g., "Natural Language") or the original type if not found
 */
export const getMonitoringTypeName = (type: string): string => {
  return MONITORING_TYPE_NAMES[type] || type
}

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
