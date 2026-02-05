import { Box, Button, IconButton } from "@chakra-ui/react"
import { useEffect, useRef, useState } from "react"
import { LuChevronDown, LuChevronUp, LuX } from "react-icons/lu"

interface LogEntry {
  type: "log" | "error" | "warn" | "info"
  message: string
  timestamp: number
}

type LogLevel = "log" | "info" | "warn" | "error"

const LOG_LEVELS: LogLevel[] = ["log", "info", "warn", "error"]

const DebugConsole = () => {
  const [logs, setLogs] = useState<LogEntry[]>([])
  const [isExpanded, setIsExpanded] = useState(false)
  const [isMinimized, setIsMinimized] = useState(false)
  const [minLevel, setMinLevel] = useState<LogLevel>("log")
  const logsEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const addLog = (type: LogEntry["type"], ...args: unknown[]) => {
      const message = args
        .map((arg) => {
          if (typeof arg === "object") {
            try {
              return JSON.stringify(arg, null, 2)
            } catch {
              return String(arg)
            }
          }
          return String(arg)
        })
        .join(" ")

      setLogs((prev) => [
        ...prev.slice(-99),
        { type, message, timestamp: Date.now() },
      ])
    }

    const originalLog = console.log
    const originalError = console.error
    const originalWarn = console.warn
    const originalInfo = console.info

    console.log = (...args: unknown[]) => {
      originalLog(...args)
      addLog("log", ...args)
    }

    console.error = (...args: unknown[]) => {
      originalError(...args)
      addLog("error", ...args)
    }

    console.warn = (...args: unknown[]) => {
      originalWarn(...args)
      addLog("warn", ...args)
    }

    console.info = (...args: unknown[]) => {
      originalInfo(...args)
      addLog("info", ...args)
    }

    return () => {
      console.log = originalLog
      console.error = originalError
      console.warn = originalWarn
      console.info = originalInfo
    }
  }, [])

  useEffect(() => {
    if (isExpanded && logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: "smooth" })
    }
  }, [isExpanded])

  const getLogColor = (type: LogEntry["type"]) => {
    switch (type) {
      case "error":
        return { _light: "red.700", _dark: "red.300" }
      case "warn":
        return { _light: "orange.700", _dark: "orange.300" }
      case "info":
        return { _light: "blue.700", _dark: "blue.300" }
      default:
        return { _light: "green.700", _dark: "green.300" }
    }
  }

  const getLevelSeverity = (level: LogLevel): number => {
    return LOG_LEVELS.indexOf(level)
  }

  const filteredLogs = logs.filter(
    (log) => getLevelSeverity(log.type) >= getLevelSeverity(minLevel)
  )

  if (isMinimized) {
    return (
      <Box
        as="aside"
        aria-label="Debug Console Minimized"
        position="fixed"
        bottom="16px"
        right="16px"
        zIndex={999999}
        bg="bg.panel"
        borderRadius="md"
        borderWidth="1px"
        borderColor="border"
        p={2}
        cursor="pointer"
        onClick={() => setIsMinimized(false)}
        boxShadow="lg"
      >
        <Box color="fg.emphasized" fontSize="xs" fontWeight="bold">
          Debug Console (Click to show)
        </Box>
      </Box>
    )
  }

  return (
    <Box
      as="aside"
      aria-label="Debug Console"
      position="fixed"
      bottom={0}
      left={0}
      right={0}
      zIndex={999999}
      bg="bg.panel"
      borderTop="2px solid"
      borderColor="border.emphasized"
      maxHeight={isExpanded ? "60vh" : "120px"}
      display="flex"
      flexDirection="column"
      transition="max-height 0.3s ease"
    >
      <Box
        display="flex"
        alignItems="center"
        justifyContent="space-between"
        p={2}
        borderBottom="1px solid"
        borderColor="border"
        bg="bg.subtle"
        flexWrap="wrap"
        gap={2}
      >
        <Box display="flex" alignItems="center" gap={2} flexWrap="wrap">
          <Box color="fg.emphasized" fontSize="xs" fontWeight="bold">
            Debug Console ({filteredLogs.length}/{logs.length})
          </Box>
          <Box display="flex" gap={0.5} bg="bg.muted" borderRadius="sm" p={0.5}>
            {LOG_LEVELS.map((level) => (
              <Button
                key={level}
                size="2xs"
                variant={minLevel === level ? "solid" : "ghost"}
                onClick={() => setMinLevel(level)}
                fontSize="9px"
                px={2}
                py={1}
                minW="auto"
                h="auto"
                bg={minLevel === level ? getLogColor(level) : "transparent"}
                color={
                  minLevel === level
                    ? { _light: "white", _dark: "black" }
                    : "fg.muted"
                }
                _hover={{
                  bg: getLogColor(level),
                  color: { _light: "white", _dark: "black" },
                }}
              >
                {level.toUpperCase()}+
              </Button>
            ))}
          </Box>
        </Box>
        <Box display="flex" gap={1}>
          <IconButton
            aria-label="Clear logs"
            size="xs"
            variant="ghost"
            colorScheme="gray"
            onClick={() => setLogs([])}
          >
            Clear
          </IconButton>
          <IconButton
            aria-label={isExpanded ? "Collapse" : "Expand"}
            size="xs"
            variant="ghost"
            colorScheme="gray"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            {isExpanded ? <LuChevronDown /> : <LuChevronUp />}
          </IconButton>
          <IconButton
            aria-label="Minimize"
            size="xs"
            variant="ghost"
            colorScheme="gray"
            onClick={() => setIsMinimized(true)}
          >
            <LuX />
          </IconButton>
        </Box>
      </Box>

      <Box
        flex={1}
        overflowY="auto"
        p={2}
        fontFamily="monospace"
        fontSize="10px"
        bg="bg"
      >
        {filteredLogs.length === 0 ? (
          <Box color="fg.muted" fontSize="xs">
            {logs.length === 0
              ? "No logs yet..."
              : "No logs matching current filters..."}
          </Box>
        ) : (
          filteredLogs.map((log, index) => (
            <Box
              key={`${log.timestamp}-${index}`}
              mb={1}
              pb={1}
              borderBottom="1px solid"
              borderColor="border.subtle"
            >
              <Box display="flex" gap={2} alignItems="baseline">
                <Box
                  color={getLogColor(log.type)}
                  fontWeight="bold"
                  fontSize="9px"
                >
                  [{log.type.toUpperCase()}]
                </Box>
                <Box color="fg.muted" fontSize="9px">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </Box>
              </Box>
              <Box
                color="fg"
                whiteSpace="pre-wrap"
                wordBreak="break-word"
                mt={1}
              >
                {log.message}
              </Box>
            </Box>
          ))
        )}
        <div ref={logsEndRef} />
      </Box>
    </Box>
  )
}

export default DebugConsole
