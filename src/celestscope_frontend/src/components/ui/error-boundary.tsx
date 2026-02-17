import { Box, Button, Text, VStack } from "@chakra-ui/react"
import { Component, type ErrorInfo, type ReactNode } from "react"

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error?: Error
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
  }

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("ErrorBoundary caught an error:", error, errorInfo)

    // Check for dynamic import errors (chunk load failures)
    if (
      error.message &&
      (error.message.includes("Failed to fetch dynamically imported module") ||
        error.message.includes("Importing a module script failed") ||
        error.message.includes("Unable to preload CSS") ||
        error.message.includes("Loading chunk"))
    ) {
      // Prevent infinite reload loops
      const storageKey = "chunk_load_error_reload"
      const lastReload = sessionStorage.getItem(storageKey)
      const now = Date.now()

      // If we haven't reloaded in the last 10 seconds, reload
      if (!lastReload || now - Number(lastReload) > 10000) {
        sessionStorage.setItem(storageKey, String(now))
        window.location.reload()
      }
    }
  }

  private handleReset = () => {
    window.location.reload()
  }

  public render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback
      }

      return (
        <Box
          p={4}
          bg="red.50"
          _dark={{ bg: "red.900", borderColor: "red.700" }}
          borderRadius="md"
          border="1px solid"
          borderColor="red.200"
        >
          <VStack align="start" gap={2}>
            <Text fontSize="sm" fontWeight="semibold" color="red.700">
              Something went wrong
            </Text>
            <Text fontSize="xs" color="red.600">
              {this.state.error?.message || "An unexpected error occurred"}
            </Text>
            <Button size="xs" onClick={this.handleReset} colorPalette="red">
              Try again
            </Button>
          </VStack>
        </Box>
      )
    }

    return this.props.children
  }
}
