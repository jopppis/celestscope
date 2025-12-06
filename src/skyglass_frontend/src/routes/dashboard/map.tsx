import {
  InterpretationsService,
  MonitoringsService,
  ScenesService,
} from "@/client"
import type { AOI, SatelliteScene } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import CreateMonitoringWizard from "@/components/Monitorings/CreateMonitoringWizard"
import { useMap } from "@/hooks/useMap"
import { Box, Container, HStack, Heading, VStack } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import type { Feature, Polygon } from "geojson"
import { useCallback, useMemo, useState } from "react"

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

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings"],
    queryFn: () => MonitoringsService.readMonitorings({ limit: 1000 }),
  })

  const { data: scenesData } = useQuery({
    queryKey: ["scenes"],
    queryFn: () => ScenesService.readAllScenesForUser({ limit: 1000 }),
  })

  const monitorings = monitoringsData?.data || []

  const monitoringsWithAOIs = useQuery({
    queryKey: ["monitoringsWithAOIs", monitorings.map((m) => m.id)],
    queryFn: async () => {
      const results = await Promise.all(
        monitorings.map((m) =>
          MonitoringsService.readMonitoring({ monitoringId: m.id })
        )
      )
      return results
    },
    enabled: monitorings.length > 0,
  })

  const aois: AOI[] = useMemo(() => {
    if (!monitoringsWithAOIs.data) return []

    const allAOIs: AOI[] = []
    for (const monitoring of monitoringsWithAOIs.data) {
      for (const aoi of monitoring.aois || []) {
        allAOIs.push({
          id: aoi.id,
          monitoringId: monitoring.id,
          monitoringName: monitoring.name,
          monitoringType: monitoring.monitoring_type,
          active: monitoring.active ?? false,
          geometry: aoi.geometry,
          createdAt: aoi.created_at,
        })
      }
    }
    return allAOIs
  }, [monitoringsWithAOIs.data])

  const sceneIds = useMemo(
    () => scenesData?.data.map((s) => s.id) || [],
    [scenesData]
  )

  const interpretationsQueries = useQuery({
    queryKey: ["interpretations", sceneIds],
    queryFn: async () => {
      const interpretations = await Promise.allSettled(
        sceneIds.map((sceneId) =>
          InterpretationsService.readInterpretationForScene({ sceneId })
        )
      )
      const interpretationMap = new Map<string, boolean>()
      interpretations.forEach((result, index) => {
        if (result.status === "fulfilled") {
          interpretationMap.set(
            sceneIds[index],
            result.value.alert_triggered ?? false
          )
        }
      })
      return interpretationMap
    },
    enabled: sceneIds.length > 0,
  })

  const scenes: SatelliteScene[] = useMemo(() => {
    if (!scenesData?.data) return []

    return scenesData.data
      .filter((scene) => scene.geometry)
      .map((scene) => ({
        id: scene.id,
        imageId: scene.image_id,
        geometry: scene.geometry!,
        processed: scene.processed ?? false,
        alertTriggered: interpretationsQueries.data?.get(scene.id),
        cloudCover: scene.cloud_cover ?? undefined,
        createdAt: scene.created_at,
      }))
  }, [scenesData, interpretationsQueries.data])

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
            aois={aois}
            scenes={scenes}
            drawingEnabled={drawingEnabled}
            drawnGeometry={drawnGeometry}
            onGeometryChange={handleGeometryChange}
          />
        </Box>
      </VStack>
    </Container>
  )
}
