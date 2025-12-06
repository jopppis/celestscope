import MapView from "@/components/Map/MapView"
import CreateMonitoringWizard from "@/components/Monitorings/CreateMonitoringWizard"
import { useMap } from "@/hooks/useMap"
import { Box, Container, HStack, Heading, VStack } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import type { Feature, Polygon } from "geojson"
import { useCallback, useState } from "react"

export const Route = createFileRoute("/dashboard/map")({
  component: MapPage,
})

function MapPage() {
  const { setMapInstance } = useMap()
  const [drawingEnabled, setDrawingEnabled] = useState(false)
  const [drawnGeometry, setDrawnGeometry] = useState<Feature<Polygon> | null>(
    null
  )

  const handleDrawingModeChange = useCallback((enabled: boolean) => {
    setDrawingEnabled(enabled)
  }, [])

  const handleWizardClose = useCallback(() => {
    setDrawingEnabled(false)
    setDrawnGeometry(null)
  }, [])

  const handleGeometryChange = useCallback(
    (geometry: Feature<Polygon> | null) => {
      setDrawnGeometry(geometry)
    },
    []
  )

  return (
    <Container maxW="full" py={4}>
      <VStack gap={4} align="stretch">
        <HStack justify="space-between" align="center">
          <Heading size="lg">Map View</Heading>
          <CreateMonitoringWizard
            drawnGeometry={drawnGeometry}
            onDrawingModeChange={handleDrawingModeChange}
            onClose={handleWizardClose}
          />
        </HStack>

        <Box>
          <MapView
            initialCenter={[0, 20]}
            initialZoom={2}
            height="calc(100vh - 250px)"
            onMapLoad={setMapInstance}
            drawingEnabled={drawingEnabled}
            drawnGeometry={drawnGeometry}
            onGeometryChange={handleGeometryChange}
          />
        </Box>
      </VStack>
    </Container>
  )
}
