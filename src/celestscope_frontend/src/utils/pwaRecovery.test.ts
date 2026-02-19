import { describe, expect, it } from "vitest"
import { isChunkLoadError } from "./pwaRecovery"

describe("pwaRecovery", () => {
  describe("isChunkLoadError", () => {
    it("returns true for known chunk load failures", () => {
      expect(
        isChunkLoadError(
          new TypeError("Failed to fetch dynamically imported module")
        )
      ).toBe(true)
      expect(isChunkLoadError(new Error("Unable to preload CSS"))).toBe(true)
      expect(isChunkLoadError(new Error("Load failed"))).toBe(true)
      expect(
        isChunkLoadError(new Error("Error loading dynamically imported module"))
      ).toBe(true)
      expect(isChunkLoadError(new Error("failed to load module script"))).toBe(
        true
      )
    })

    it("returns true when error shape has chunk indicators outside message", () => {
      expect(
        isChunkLoadError({
          name: "ChunkLoadError",
          message: "Random message",
        })
      ).toBe(true)

      expect(
        isChunkLoadError({
          code: "CSS_CHUNK_LOAD_FAILED",
        })
      ).toBe(true)

      expect(
        isChunkLoadError({
          cause: new Error("Failed to fetch dynamically imported module"),
        })
      ).toBe(true)
    })

    it("returns false for non chunk errors", () => {
      expect(
        isChunkLoadError(new Error("Request failed with status code 401"))
      ).toBe(false)
      expect(isChunkLoadError("Permission denied")).toBe(false)
      expect(isChunkLoadError({ code: "ECONNRESET" })).toBe(false)
      expect(isChunkLoadError(null)).toBe(false)
    })
  })
})
