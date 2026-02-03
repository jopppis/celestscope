/**
 * Area calculation utilities for monitoring AOIs
 * Separated to allow lazy loading of @turf/area
 */

import { area } from "@turf/area"
import { kinks } from "@turf/kinks"
import { unkinkPolygon } from "@turf/unkink-polygon"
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

/**
 * Check if a polygon has self-intersections
 * @param geometry - The polygon feature to check
 * @returns true if the polygon has self-intersections
 */
export const hasSelfIntersections = (
  geometry: Feature<Polygon> | null
): boolean => {
  if (!geometry) return false

  try {
    const kinksResult = kinks(geometry)
    return kinksResult.features.length > 0
  } catch {
    return false
  }
}

/**
 * Fix a self-intersecting polygon by splitting it and returning the largest piece.
 * This uses Turf's unkinkPolygon to split the polygon at intersection points,
 * then selects the polygon with the largest area.
 *
 * @param geometry - The polygon feature to fix
 * @returns The fixed polygon feature, or the original if no fix was needed/possible
 */
export const fixSelfIntersectingPolygon = (
  geometry: Feature<Polygon>
): { fixed: Feature<Polygon>; wasFixed: boolean } => {
  try {
    const kinksResult = kinks(geometry)
    if (kinksResult.features.length === 0) {
      return { fixed: geometry, wasFixed: false }
    }

    const unkinked = unkinkPolygon(geometry)

    if (unkinked.features.length === 0) {
      return { fixed: geometry, wasFixed: false }
    }

    if (unkinked.features.length === 1) {
      return {
        fixed: {
          ...geometry,
          geometry: unkinked.features[0].geometry,
        },
        wasFixed: true,
      }
    }

    let largestFeature = unkinked.features[0]
    let largestArea = area(largestFeature)

    for (let i = 1; i < unkinked.features.length; i++) {
      const featureArea = area(unkinked.features[i])
      if (featureArea > largestArea) {
        largestArea = featureArea
        largestFeature = unkinked.features[i]
      }
    }

    return {
      fixed: {
        ...geometry,
        geometry: largestFeature.geometry,
      },
      wasFixed: true,
    }
  } catch (error) {
    console.error("Failed to fix self-intersecting polygon:", error)
    return { fixed: geometry, wasFixed: false }
  }
}
