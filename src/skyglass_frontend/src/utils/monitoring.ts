/**
 * Monitoring-related constants and utilities
 */

// Validation constants
export const MIN_NAME_LENGTH = 3
export const MIN_DEFINITION_LENGTH = 20
export const MAX_AOI_AREA_SQ_KM = 100

// Monitoring start time limits (days in the past)
export const START_TIME_LIMIT_FREE_DAYS = 7
export const START_TIME_LIMIT_PRO_DAYS = 30

// Monitoring type display names
const MONITORING_TYPE_NAMES: Record<string, string> = {
  natural_language: "Natural Language",
  snow_detection: "Snow Detection",
  wildfire_detection: "Wildfire Detection",
  deforestation_detection: "Deforestation Detection",
  military_buildup_detection: "Military Buildup Detection",
  image_only: "Image Only",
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
 * Get current date in YYYY-MM-DD format for date input
 */
export const getTodayDateFormat = (): string => {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, "0")
  const day = String(now.getDate()).padStart(2, "0")
  return `${year}-${month}-${day}`
}
