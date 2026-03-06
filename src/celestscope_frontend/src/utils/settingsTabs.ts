export const settingsTabValues = [
  "my-profile",
  "password",
  "notifications",
  "appearance",
  "data-export",
  "debug",
  "about",
  "danger-zone",
] as const

export type SettingsTab = (typeof settingsTabValues)[number]

export const DEFAULT_SETTINGS_TAB: SettingsTab = "my-profile"

export const isSettingsTab = (value: string): value is SettingsTab =>
  (settingsTabValues as readonly string[]).includes(value)

export const resolveSettingsTab = (
  requestedTab: SettingsTab,
  availableTabs: readonly SettingsTab[]
): SettingsTab =>
  availableTabs.includes(requestedTab)
    ? requestedTab
    : (availableTabs[0] ?? DEFAULT_SETTINGS_TAB)
