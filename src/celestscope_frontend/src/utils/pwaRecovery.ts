const CHUNK_LOAD_ERROR_PATTERNS = [
  /failed to fetch dynamically imported module/i,
  /error loading dynamically imported module/i,
  /importing a module script failed/i,
  /failed to load module script/i,
  /unable to preload css/i,
  /loading chunk/i,
  /chunkloaderror/i,
  /css_chunk_load_failed/i,
  /load failed/i,
] as const

const CHUNK_LOAD_ERROR_RELOAD_KEY = "chunk_load_error_reload"
const CHUNK_LOAD_ERROR_RELOAD_COOLDOWN_MS = 10_000

const collectErrorSignals = (error: unknown, depth = 0): string[] => {
  if (depth > 3 || !error) {
    return []
  }

  if (typeof error === "string") {
    return [error]
  }

  if (typeof error !== "object") {
    return []
  }

  const maybeError = error as {
    message?: unknown
    name?: unknown
    code?: unknown
    cause?: unknown
  }

  const signals = [maybeError.message, maybeError.name, maybeError.code].filter(
    (value): value is string => typeof value === "string"
  )

  return [...signals, ...collectErrorSignals(maybeError.cause, depth + 1)]
}

export const isChunkLoadError = (error: unknown): boolean => {
  const signals = collectErrorSignals(error)
  return signals.some((signal) =>
    CHUNK_LOAD_ERROR_PATTERNS.some((pattern) => pattern.test(signal))
  )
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
