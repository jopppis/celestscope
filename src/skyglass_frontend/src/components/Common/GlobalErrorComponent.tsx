import { Box, Button, Container, Heading, Text, VStack } from "@chakra-ui/react"
import type { ErrorComponentProps } from "@tanstack/react-router"
import { useEffect } from "react"

export default function GlobalErrorComponent({
  error,
  reset,
}: ErrorComponentProps) {
  useEffect(() => {
    // Check for dynamic import errors (chunk load failures)
    if (
      error instanceof TypeError &&
      error.message.includes("dynamically imported module")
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
  }, [error])

  return (
    <Container centerContent p={10}>
      <VStack gap={6} textAlign="center">
        <Heading size="lg">Something went wrong</Heading>
        <Text color="gray.600">
          We encountered an unexpected error. Usually this is temporary and a
          refresh fixes it.
        </Text>

        {process.env.NODE_ENV === "development" && (
          <Box
            p={4}
            bg="red.50"
            color="red.900"
            borderRadius="md"
            width="full"
            overflowX="auto"
            textAlign="left"
            fontSize="sm"
            fontFamily="monospace"
          >
            {error.message}
          </Box>
        )}

        <Button colorScheme="blue" onClick={reset}>
          Try Again
        </Button>
      </VStack>
    </Container>
  )
}
