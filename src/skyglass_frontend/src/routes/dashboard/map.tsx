import {
  InterpretationsService,
  MonitoringsService,
  type ScenePublicWithSignedURL,
  ScenesService,
} from "@/client"
import type { AOI } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import CreateMonitoringWizard from "@/components/Monitorings/CreateMonitoringWizard"
import { useMap } from "@/hooks/useMap"
import { Box, Container, HStack, Heading, VStack } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import type { Feature, Polygon } from "geojson"
import { useCallback, useMemo, useState } from "react"
import { parse as wktToGeoJSON } from "wellknown"

export const Route = createFileRoute("/dashboard/map")({
  component: MapPage,
})

function MapPage() {
  const { fitBounds: mapFitBounds, setMapInstance } = useMap()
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

  const calculateBounds = useCallback((geometries: string[]) => {
    const coords: [number, number][] = []
    for (const wkt of geometries) {
      const geojson = wktToGeoJSON(wkt)
      if (!geojson || !("coordinates" in geojson)) continue

      const extractCoords = (c: unknown): void => {
        if (Array.isArray(c)) {
          if (
            c.length === 2 &&
            typeof c[0] === "number" &&
            typeof c[1] === "number"
          ) {
            coords.push([c[0], c[1]])
          } else {
            for (const item of c) {
              extractCoords(item)
            }
          }
        }
      }
      extractCoords(geojson.coordinates)
    }

    if (coords.length === 0) return null

    const lngs = coords.map((c) => c[0])
    const lats = coords.map((c) => c[1])
    return [
      [Math.min(...lngs), Math.min(...lats)],
      [Math.max(...lngs), Math.max(...lats)],
    ] as [[number, number], [number, number]]
  }, [])

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings"],
    queryFn: () => MonitoringsService.readMonitorings({ limit: 1000 }),
  })

  const { data: scenesData } = useQuery({
    queryKey: ["scenes"],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        limit: 1000,
      }),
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

  type SceneWithAlert = ScenePublicWithSignedURL & { alertTriggered?: boolean }

  const scenes: SceneWithAlert[] = useMemo(() => {
    if (!scenesData?.data) return []
    return scenesData.data
      .filter((scene) => scene.geometry)
      .map((scene) => ({
        ...scene,
        alertTriggered: interpretationsQueries.data?.get(scene.id),
      }))
  }, [scenesData, interpretationsQueries.data])

  const handleZoomToAOIs = useCallback(
    (active: boolean) => {
      const filteredAOIs = aois.filter((aoi) => aoi.active === active)
      if (filteredAOIs.length === 0) return

      const geometries = filteredAOIs.map((aoi) => aoi.geometry)
      const bounds = calculateBounds(geometries)

      if (bounds) {
        mapFitBounds(bounds, { padding: 50 })
      }
    },
    [aois, calculateBounds, mapFitBounds]
  )

  const handleZoomToScenes = useCallback(
    (status: "processed" | "unprocessed" | "alert") => {
      const filteredScenes = scenes.filter((scene) => {
        const processed = scene.processed ?? false
        if (status === "processed") return processed && !scene.alertTriggered
        if (status === "unprocessed") return !processed
        if (status === "alert") return scene.alertTriggered
        return false
      })

      if (filteredScenes.length === 0) return

      const geometries = filteredScenes
        .map((scene) => scene.geometry)
        .filter((g): g is string => g !== null && g !== undefined)
      const bounds = calculateBounds(geometries)

      if (bounds) {
        mapFitBounds(bounds, { padding: 50 })
      }
    },
    [scenes, calculateBounds, mapFitBounds]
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
            aois={aois}
            scenes={scenes}
            drawingEnabled={drawingEnabled}
            drawnGeometry={drawnGeometry}
            onGeometryChange={handleGeometryChange}
            onZoomToAOIs={handleZoomToAOIs}
            onZoomToScenes={handleZoomToScenes}
          />
        </Box>
      </VStack>
    </Container>
  )
}
