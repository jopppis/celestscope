import { describe, expect, it } from "vitest"
import { isLikelyCoordinate, parseCoordinates } from "./coordinateParser"

describe("coordinateParser", () => {
  describe("isLikelyCoordinate", () => {
    it("should identify valid coordinate patterns", () => {
      // Decimal (London)
      expect(isLikelyCoordinate("51.5074, -0.1278")).toBe(true)
      expect(isLikelyCoordinate("51.5, -0.1")).toBe(true)
      expect(isLikelyCoordinate("-90, 180")).toBe(true)

      // DMS (London approx)
      expect(isLikelyCoordinate("51°30'27\"N 0°07'40\"W")).toBe(true)

      // Google Maps style
      expect(isLikelyCoordinate("@51.5074,-0.1278")).toBe(true)

      // Space separated numbers
      expect(isLikelyCoordinate("51.5074 -0.1278")).toBe(true)
      expect(isLikelyCoordinate("51 0")).toBe(true)
    })

    it("should reject non-coordinate patterns (place names)", () => {
      expect(isLikelyCoordinate("London")).toBe(false)
      expect(isLikelyCoordinate("New Delhi")).toBe(false)
      expect(isLikelyCoordinate("Paris, France")).toBe(false)
      expect(isLikelyCoordinate("North Pole")).toBe(false) // Contains 'N' but no digits
      expect(isLikelyCoordinate("West End")).toBe(false) // Contains 'W' but no digits
    })

    it("should reject input without enough numbers", () => {
      expect(isLikelyCoordinate("123")).toBe(false) // Single number
      expect(isLikelyCoordinate("Zone 5")).toBe(false)
    })
  })

  describe("parseCoordinates", () => {
    it("should parse decimal coordinates", () => {
      const result = parseCoordinates("51.5074, -0.1278")
      expect(result).not.toBeNull()
      expect(result?.lat).toBe(51.5074)
      expect(result?.lng).toBe(-0.1278)
    })

    it("should parse decimal coordinates with space", () => {
      const result = parseCoordinates("51.5074 -0.1278")
      expect(result).not.toBeNull()
      expect(result?.lat).toBe(51.5074)
      expect(result?.lng).toBe(-0.1278)
    })

    it("should parse DMS coordinates", () => {
      // 51°30'27"N -> 51.5075
      // 0°07'40"W -> -0.12777...
      const result = parseCoordinates("51°30'27\"N 0°07'40\"W")
      expect(result).not.toBeNull()
      expect(result?.lat).toBeCloseTo(51.5075, 4)
      expect(result?.lng).toBeCloseTo(-0.12777, 4)
    })

    it("should parse coordinates reversed (Google Maps style if configured to check second possibility, but standard is lat, lng)", () => {
      // The current implementation prioritizes Lat, Lng.
      // If the first number is valid lat, it uses it.
      const result = parseCoordinates("51.5074, -0.1278")
      expect(result?.lat).toBe(51.5074)
    })

    it("should parse Google Maps @ format", () => {
      const result = parseCoordinates("@51.5074,-0.1278")
      expect(result).not.toBeNull()
      expect(result?.lat).toBe(51.5074)
      expect(result?.lng).toBe(-0.1278)
    })

    it("should parse decimal coordinates with cardinal directions (Lat, Lng)", () => {
      const result = parseCoordinates("40.7128N 74.0060W")
      expect(result).not.toBeNull()
      expect(result?.lat).toBe(40.7128)
      expect(result?.lng).toBe(-74.006)
    })

    it("should parse swapped decimal coordinates with cardinal directions (Lng, Lat)", () => {
      // 74.0060W is Lng (-74.0060), 40.7128N is Lat (40.7128)
      const result = parseCoordinates("74.0060W 40.7128N")
      expect(result).not.toBeNull()
      expect(result?.lat).toBe(40.7128)
      expect(result?.lng).toBe(-74.006)
    })

    it("should return null for invalid coordinates", () => {
      expect(parseCoordinates("London")).toBeNull()
      expect(parseCoordinates("91, 190")).toBeNull() // Both invalid
      expect(parseCoordinates("200, 200")).toBeNull()
    })
  })
})
