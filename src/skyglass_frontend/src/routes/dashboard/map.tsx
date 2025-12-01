import MapView from "@/components/Map/MapView"
import { useMap } from "@/hooks/useMap"
import { Box, Container, Heading, Text, VStack } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/dashboard/map")({
  component: MapPage,
})

function MapPage() {
  const { setMapInstance, mapState } = useMap()

  return (
    <Container maxW="full" py={4}>
      <VStack gap={4} align="stretch">
        <Heading size="lg">Map View</Heading>
        <Text color="fg.muted">
          Interactive map with OpenStreetMap tiles. Zoom:{" "}
          {mapState.zoom.toFixed(2)}, Center: [{mapState.center[0].toFixed(4)},{" "}
          {mapState.center[1].toFixed(4)}]
        </Text>

        <Box>
          <MapView
            initialCenter={[0, 20]}
            initialZoom={2}
            height="calc(100vh - 250px)"
            onMapLoad={setMapInstance}
          />
        </Box>
      </VStack>
    </Container>
  )
}
