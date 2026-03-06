import { describe, expect, it } from "vitest"
import { shouldAttemptEmailVerification } from "./emailVerification"

describe("emailVerification", () => {
  it("returns false when token is missing", () => {
    expect(
      shouldAttemptEmailVerification({
        token: "",
        previousToken: null,
      })
    ).toBe(false)
  })

  it("returns true when token has not been attempted yet", () => {
    expect(
      shouldAttemptEmailVerification({
        token: "new-token",
        previousToken: null,
      })
    ).toBe(true)
  })

  it("returns false when token has already been attempted", () => {
    expect(
      shouldAttemptEmailVerification({
        token: "same-token",
        previousToken: "same-token",
      })
    ).toBe(false)
  })
})
