import { describe, expect, it } from "vitest"
import { settingsSearchSchema } from "../routes/dashboard/settings"
import {
  DEFAULT_SETTINGS_TAB,
  isSettingsTab,
  resolveSettingsTab,
} from "./settingsTabs"

describe("settingsTabs", () => {
  it("keeps a requested tab when it is available", () => {
    expect(
      resolveSettingsTab("password", [DEFAULT_SETTINGS_TAB, "password"])
    ).toBe("password")
  })

  it("falls back to the first available tab when requested tab is unavailable", () => {
    expect(
      resolveSettingsTab("debug", [DEFAULT_SETTINGS_TAB, "appearance"])
    ).toBe(DEFAULT_SETTINGS_TAB)
  })

  it("falls back to default tab when there are no available tabs", () => {
    expect(resolveSettingsTab("debug", [])).toBe(DEFAULT_SETTINGS_TAB)
  })

  it("recognizes valid settings tab values", () => {
    expect(isSettingsTab("password")).toBe(true)
  })

  it("rejects invalid settings tab values", () => {
    expect(isSettingsTab("not-a-tab")).toBe(false)
  })

  it("falls back to default tab when tab query value is invalid", () => {
    expect(settingsSearchSchema.parse({ tab: "profile" })).toEqual({
      tab: DEFAULT_SETTINGS_TAB,
    })
  })
})
