const CHUNK_LOAD_ERROR_PATTERNS = [
  "Failed to fetch dynamically imported module",
  "Importing a module script failed",
  "Unable to preload CSS",
  "Loading chunk",
  "dynamically imported module",
  "Load failed",
] as const

const CHUNK_LOAD_ERROR_RELOAD_KEY = "chunk_load_error_reload"
const CHUNK_LOAD_ERROR_RELOAD_COOLDOWN_MS = 10_000

const getErrorMessage = (error: unknown): string => {
  if (typeof error === "string") {
    return error
  }

  if (error && typeof error === "object" && "message" in error) {
    const { message } = error as { message?: unknown }
    if (typeof message === "string") {
      return message
    }
  }

  return ""
}

export const isChunkLoadError = (error: unknown): boolean => {
  const message = getErrorMessage(error)
  return CHUNK_LOAD_ERROR_PATTERNS.some((pattern) => message.includes(pattern))
}

export const reloadAppWithCooldown = (): boolean => {
  const lastReload = sessionStorage.getItem(CHUNK_LOAD_ERROR_RELOAD_KEY)
  const now = Date.now()

  if (
    !lastReload ||
    now - Number(lastReload) > CHUNK_LOAD_ERROR_RELOAD_COOLDOWN_MS
  ) {
    sessionStorage.setItem(CHUNK_LOAD_ERROR_RELOAD_KEY, String(now))
    window.location.reload()
    return true
  }

  return false
}
