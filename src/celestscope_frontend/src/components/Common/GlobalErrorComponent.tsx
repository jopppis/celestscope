import { Box, Button, Container, Heading, Text, VStack } from "@chakra-ui/react"
import type { ErrorComponentProps } from "@tanstack/react-router"
import { useEffect } from "react"
import { isChunkLoadError, reloadAppWithCooldown } from "@/utils/pwaRecovery"

export default function GlobalErrorComponent({
  error,
  reset,
}: ErrorComponentProps) {
  useEffect(() => {
    if (isChunkLoadError(error)) {
      reloadAppWithCooldown()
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

        {import.meta.env.DEV && (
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
