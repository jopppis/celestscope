export interface ParsedCoordinate {
  lat: number
  lng: number
  formatted: string
}

const COORD_PATTERNS = {
  // Decimal degrees: 40.7128, -74.0060 or 40.7128 -74.0060
  decimal: /^([+-]?\d+\.?\d*)[,\s]+([+-]?\d+\.?\d*)$/,

  // DMS: 40°42'46"N 74°0'21"W or 40° 42' 46" N, 74° 0' 21" W
  dms: /(\d+)[°]\s*(\d+)[′']\s*(\d+\.?\d*)[″"]\s*([NSns])[,\s]*(\d+)[°]\s*(\d+)[′']\s*(\d+\.?\d*)[″"]\s*([EWew])/i,

  // DDM: 40°42.768'N 74°0.360'W
  ddm: /(\d+)[°]\s*(\d+\.?\d*)[′']\s*([NSns])[,\s]*(\d+)[°]\s*(\d+\.?\d*)[′']\s*([EWew])/i,

  // Simple DMS without symbols: 40 42 46 N 74 0 21 W
  dmsSimple:
    /(\d+)\s+(\d+)\s+(\d+\.?\d*)\s*([NSns])\s+(\d+)\s+(\d+)\s+(\d+\.?\d*)\s*([EWew])/i,

  // Decimal with cardinal: 40.7128N 74.0060W or 40.7128 N, 74.0060 W
  decimalCardinal: /(\d+\.?\d*)\s*([NSns])[,\s]*(\d+\.?\d*)\s*([EWew])/i,

  // Google Maps format: @40.7128,-74.0060
  googleMaps: /@?([+-]?\d+\.?\d*),([+-]?\d+\.?\d*)/,
}

function dmsToDecimal(
  degrees: number,
  minutes: number,
  seconds: number,
  direction: string
): number {
  let decimal = degrees + minutes / 60 + seconds / 3600
  if (direction.toUpperCase() === "S" || direction.toUpperCase() === "W") {
    decimal = -decimal
  }
  return decimal
}

function ddmToDecimal(
  degrees: number,
  decimalMinutes: number,
  direction: string
): number {
  let decimal = degrees + decimalMinutes / 60
  if (direction.toUpperCase() === "S" || direction.toUpperCase() === "W") {
    decimal = -decimal
  }
  return decimal
}

function formatCoordinate(lat: number, lng: number): string {
  const latDir = lat >= 0 ? "N" : "S"
  const lngDir = lng >= 0 ? "E" : "W"
  return `${Math.abs(lat).toFixed(6)}°${latDir}, ${Math.abs(lng).toFixed(6)}°${lngDir}`
}

function isValidCoordinate(lat: number, lng: number): boolean {
  return (
    !Number.isNaN(lat) &&
    !Number.isNaN(lng) &&
    lat >= -90 &&
    lat <= 90 &&
    lng >= -180 &&
    lng <= 180
  )
}

export function parseCoordinates(input: string): ParsedCoordinate | null {
  const trimmed = input.trim()

  // Try DMS format: 40°42'46"N 74°0'21"W
  const dmsMatch = trimmed.match(COORD_PATTERNS.dms)
  if (dmsMatch) {
    const lat = dmsToDecimal(
      parseInt(dmsMatch[1], 10),
      parseInt(dmsMatch[2], 10),
      parseFloat(dmsMatch[3]),
      dmsMatch[4]
    )
    const lng = dmsToDecimal(
      parseInt(dmsMatch[5], 10),
      parseInt(dmsMatch[6], 10),
      parseFloat(dmsMatch[7]),
      dmsMatch[8]
    )
    if (isValidCoordinate(lat, lng)) {
      return { lat, lng, formatted: formatCoordinate(lat, lng) }
    }
  }

  // Try DDM format: 40°42.768'N 74°0.360'W
  const ddmMatch = trimmed.match(COORD_PATTERNS.ddm)
  if (ddmMatch) {
    const lat = ddmToDecimal(
      parseInt(ddmMatch[1], 10),
      parseFloat(ddmMatch[2]),
      ddmMatch[3]
    )
    const lng = ddmToDecimal(
      parseInt(ddmMatch[4], 10),
      parseFloat(ddmMatch[5]),
      ddmMatch[6]
    )
    if (isValidCoordinate(lat, lng)) {
      return { lat, lng, formatted: formatCoordinate(lat, lng) }
    }
  }

  // Try simple DMS: 40 42 46 N 74 0 21 W
  const dmsSimpleMatch = trimmed.match(COORD_PATTERNS.dmsSimple)
  if (dmsSimpleMatch) {
    const lat = dmsToDecimal(
      parseInt(dmsSimpleMatch[1], 10),
      parseInt(dmsSimpleMatch[2], 10),
      parseFloat(dmsSimpleMatch[3]),
      dmsSimpleMatch[4]
    )
    const lng = dmsToDecimal(
      parseInt(dmsSimpleMatch[5], 10),
      parseInt(dmsSimpleMatch[6], 10),
      parseFloat(dmsSimpleMatch[7]),
      dmsSimpleMatch[8]
    )
    if (isValidCoordinate(lat, lng)) {
      return { lat, lng, formatted: formatCoordinate(lat, lng) }
    }
  }

  // Try decimal with cardinal: 40.7128N 74.0060W
  // Try decimal with cardinal: 40.7128N 74.0060W or 74.0060W 40.7128N
  // Try decimal with cardinal: 40.7128N 74.0060W or 74.0060W 40.7128N
  // This regex looks for: (number) (N/S/E/W) [separator] (number) (N/S/E/W)
  const decimalCardinalMatch = trimmed.match(
    /(\d+\.?\d*)\s*([NSnsEWew])[,\s]+(\d+\.?\d*)\s*([NSnsEWew])/
  )
  if (decimalCardinalMatch) {
    let val1 = parseFloat(decimalCardinalMatch[1])
    const dir1 = decimalCardinalMatch[2].toUpperCase()

    let val2 = parseFloat(decimalCardinalMatch[3])
    const dir2 = decimalCardinalMatch[4].toUpperCase()

    // Apply signs based on direction
    if (dir1 === "S" || dir1 === "W") val1 = -val1
    if (dir2 === "S" || dir2 === "W") val2 = -val2

    let lat = val1
    let lng = val2

    // Determine which is lat and which is lng
    // If first is E/W, it's longitude.
    // If first is N/S, it's latitude.
    if (dir1 === "E" || dir1 === "W") {
      lng = val1
      lat = val2
    }
    // If first is N/S, it is correctly assigned to lat.

    // Additional check: Ensure we have one Lat (N/S) and one Lng (E/W)
    const isDir1Lat = dir1 === "N" || dir1 === "S"
    const isDir2Lat = dir2 === "N" || dir2 === "S"

    if (isDir1Lat !== isDir2Lat) {
      // One of each required
      if (isValidCoordinate(lat, lng)) {
        return { lat, lng, formatted: formatCoordinate(lat, lng) }
      }
    }
  }

  // Try decimal format: 40.7128, -74.0060
  const decimalMatch = trimmed.match(COORD_PATTERNS.decimal)
  if (decimalMatch) {
    const first = parseFloat(decimalMatch[1])
    const second = parseFloat(decimalMatch[2])
    // Assume lat, lng order (most common)
    if (isValidCoordinate(first, second)) {
      return {
        lat: first,
        lng: second,
        formatted: formatCoordinate(first, second),
      }
    }
    // Try lng, lat order (Google Maps style)
    if (isValidCoordinate(second, first)) {
      return {
        lat: second,
        lng: first,
        formatted: formatCoordinate(second, first),
      }
    }
  }

  // Try Google Maps format: @40.7128,-74.0060
  const googleMatch = trimmed.match(COORD_PATTERNS.googleMaps)
  if (googleMatch) {
    const first = parseFloat(googleMatch[1])
    const second = parseFloat(googleMatch[2])
    if (isValidCoordinate(first, second)) {
      return {
        lat: first,
        lng: second,
        formatted: formatCoordinate(first, second),
      }
    }
  }

  return null
}

export function isLikelyCoordinate(input: string): boolean {
  const trimmed = input.trim()
  // Must contain a digit to be a coordinate
  if (!/\d/.test(trimmed)) {
    return false
  }

  // If it contains letters other than N,S,E,W, it's likely an address or place name
  if (/[a-df-mo-rt-vx-z]/i.test(trimmed)) {
    return false
  }

  // Specific checks for coordinate patterns
  return (
    // DMS/DDM symbols with digits
    /\d+[°′'″"]/.test(trimmed) ||
    // Decimal pair (comma or space separated)
    // 40.7, -74 or 40 74
    /[+-]?\d+(\.\d*)?[,\s]+[+-]?\d+(\.\d*)?/.test(trimmed) ||
    // Decimal start with @
    /^@[+-]?\d/.test(trimmed) ||
    // Coordinates with NSEW (must be adjacent to digits or whitespace)
    /\d\s*[NSEWnsew]|[NSEWnsew]\s*\d/.test(trimmed)
  )
}
