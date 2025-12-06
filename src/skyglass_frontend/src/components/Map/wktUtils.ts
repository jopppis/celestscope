export function wktToGeoJSON(wkt: string): GeoJSON.Geometry {
  if (!wkt || typeof wkt !== "string") {
    throw new Error("Invalid WKT: input must be a non-empty string")
  }

  const trimmedWkt = wkt.trim()

  if (trimmedWkt.startsWith("POLYGON")) {
    return parsePolygon(trimmedWkt)
  }

  if (trimmedWkt.startsWith("MULTIPOLYGON")) {
    return parseMultiPolygon(trimmedWkt)
  }

  if (trimmedWkt.startsWith("POINT")) {
    return parsePoint(trimmedWkt)
  }

  if (trimmedWkt.startsWith("LINESTRING")) {
    return parseLineString(trimmedWkt)
  }

  throw new Error(`Unsupported WKT geometry type: ${trimmedWkt.split("(")[0]}`)
}

function parseCoordinates(coordsStr: string): [number, number][] {
  return coordsStr
    .trim()
    .split(",")
    .map((pair) => {
      const [lon, lat] = pair.trim().split(/\s+/).map(Number)
      if (Number.isNaN(lon) || Number.isNaN(lat)) {
        throw new Error(`Invalid coordinates: ${pair}`)
      }
      return [lon, lat]
    })
}

function parsePolygon(wkt: string): GeoJSON.Polygon {
  const match = wkt.match(/POLYGON\s*\(\((.*?)\)\)/)
  if (!match) {
    throw new Error("Invalid POLYGON WKT format")
  }

  const coords = parseCoordinates(match[1])
  return {
    type: "Polygon",
    coordinates: [coords],
  }
}

function parseMultiPolygon(wkt: string): GeoJSON.MultiPolygon {
  const match = wkt.match(/MULTIPOLYGON\s*\((.*)\)/)
  if (!match) {
    throw new Error("Invalid MULTIPOLYGON WKT format")
  }

  const polygonsStr = match[1]
  const polygons: [number, number][][][] = []

  let depth = 0
  let currentPoly = ""
  for (const char of polygonsStr) {
    if (char === "(") depth++
    if (char === ")") depth--

    currentPoly += char

    if (depth === 0 && char === ")") {
      const polyMatch = currentPoly.match(/\(\((.*?)\)\)/)
      if (polyMatch) {
        const coords = parseCoordinates(polyMatch[1])
        polygons.push([coords])
      }
      currentPoly = ""
    }
  }

  return {
    type: "MultiPolygon",
    coordinates: polygons,
  }
}

function parsePoint(wkt: string): GeoJSON.Point {
  const match = wkt.match(/POINT\s*\((.*?)\)/)
  if (!match) {
    throw new Error("Invalid POINT WKT format")
  }

  const [lon, lat] = match[1].trim().split(/\s+/).map(Number)
  if (Number.isNaN(lon) || Number.isNaN(lat)) {
    throw new Error("Invalid POINT coordinates")
  }

  return {
    type: "Point",
    coordinates: [lon, lat],
  }
}

function parseLineString(wkt: string): GeoJSON.LineString {
  const match = wkt.match(/LINESTRING\s*\((.*?)\)/)
  if (!match) {
    throw new Error("Invalid LINESTRING WKT format")
  }

  const coords = parseCoordinates(match[1])
  return {
    type: "LineString",
    coordinates: coords,
  }
}
