import MapView from "@/components/Map/MapView"
import MonitoringWizard from "@/components/Monitoring/MonitoringWizard"
import { useMap } from "@/hooks/useMap"
import { Box, Button, Container, Flex, Heading, VStack } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import { useState } from "react"
import { FiPlus } from "react-icons/fi"

export const Route = createFileRoute("/dashboard/map")({
  component: MapPage,
})

function MapPage() {
  const { mapInstance, setMapInstance } = useMap()
  const [isWizardOpen, setIsWizardOpen] = useState(false)

  return (
    <Container maxW="full" py={4}>
      <VStack gap={4} align="stretch">
        <Flex justify="space-between" align="center">
          <Heading size="lg">Map View</Heading>
          <Button onClick={() => setIsWizardOpen(true)} colorPalette="blue">
            <FiPlus />
            Create Monitoring
          </Button>
        </Flex>

        <Box>
          <MapView
            initialCenter={[0, 20]}
            initialZoom={2}
            height="calc(100vh - 250px)"
            onMapLoad={setMapInstance}
          />
        </Box>
      </VStack>

      <MonitoringWizard
        isOpen={isWizardOpen}
        onClose={() => setIsWizardOpen(false)}
        map={mapInstance}
      />
    </Container>
  )
}
