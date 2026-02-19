import { Box, Button, Text, VStack } from "@chakra-ui/react"
import { Component, type ErrorInfo, type ReactNode } from "react"
import { isChunkLoadError, reloadAppWithCooldown } from "@/utils/pwaRecovery"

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

    // Force a guarded reload when stale deployed chunks break dynamic imports.
    if (isChunkLoadError(error)) {
      reloadAppWithCooldown()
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
