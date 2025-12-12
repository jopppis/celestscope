import { Box, Button, HStack, IconButton, Text, VStack } from "@chakra-ui/react"
import { useEffect, useState } from "react"
import { FiDownload, FiX } from "react-icons/fi"

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>
}

export const PWAInstallPrompt = () => {
  const [deferredPrompt, setDeferredPrompt] =
    useState<BeforeInstallPromptEvent | null>(null)
  const [showPrompt, setShowPrompt] = useState(false)

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault()
      setDeferredPrompt(e as BeforeInstallPromptEvent)
      const dismissed = localStorage.getItem("pwa-install-dismissed")
      if (!dismissed) {
        setShowPrompt(true)
      }
    }

    window.addEventListener("beforeinstallprompt", handler)

    return () => window.removeEventListener("beforeinstallprompt", handler)
  }, [])

  const handleInstall = async () => {
    if (!deferredPrompt) return

    deferredPrompt.prompt()
    const { outcome } = await deferredPrompt.userChoice

    if (outcome === "accepted") {
      console.log("PWA installed")
    }

    setDeferredPrompt(null)
    setShowPrompt(false)
  }

  const handleDismiss = () => {
    setShowPrompt(false)
    localStorage.setItem("pwa-install-dismissed", "true")
  }

  if (!showPrompt) return null

  return (
    <Box
      position="fixed"
      bottom={4}
      left={4}
      right={4}
      maxW="md"
      mx="auto"
      bg="white"
      _dark={{ bg: "gray.800", borderColor: "gray.700" }}
      borderRadius="lg"
      boxShadow="lg"
      p={4}
      zIndex={1000}
      border="1px solid"
      borderColor="gray.200"
    >
      <HStack justify="space-between" align="start" gap={4}>
        <VStack align="start" gap={2} flex={1}>
          <HStack>
            <FiDownload />
            <Text fontWeight="semibold">Install Skyglass</Text>
          </HStack>
          <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
            Install our app for a better experience with offline support and
            faster performance.
          </Text>
          <HStack gap={2}>
            <Button size="sm" colorPalette="teal" onClick={handleInstall}>
              Install
            </Button>
            <Button
              size="sm"
              variant="ghost"
              colorPalette="gray"
              onClick={handleDismiss}
            >
              Not now
            </Button>
          </HStack>
        </VStack>
        <IconButton
          size="sm"
          variant="ghost"
          aria-label="Close install prompt"
          onClick={handleDismiss}
        >
          <FiX />
        </IconButton>
      </HStack>
    </Box>
  )
}
