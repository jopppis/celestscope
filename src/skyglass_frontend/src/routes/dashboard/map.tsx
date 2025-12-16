import { Box, Container, Heading, HStack, VStack } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import type { Feature, Polygon } from "geojson"
import { useCallback, useEffect, useMemo, useState } from "react"
import { parse as wktToGeoJSON } from "wellknown"
import { z } from "zod"
import {
  MonitoringsService,
  type ScenePublicWithRelations,
  ScenesService,
} from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { AOI, SelectedFeatures } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import CreateMonitoringWizard from "@/components/Monitorings/CreateMonitoringWizard"
import MapFAB from "@/components/Monitorings/MapFAB"
import { useMap } from "@/hooks/useMap"

const mapSearchSchema = z.object({
  createMonitoring: z.boolean().optional(),
  zoom: z.number().optional(),
  lat: z.number().optional(),
  lng: z.number().optional(),
  layer: z.enum(["osm", "aerial"]).optional(),
})

export const Route = createFileRoute("/dashboard/map")({
  component: MapPage,
  validateSearch: (search) => mapSearchSchema.parse(search),
})

function MapPage() {
  const { createMonitoring, zoom, lat, lng, layer } = Route.useSearch()
  const navigate = useNavigate()
  const { fitBounds: mapFitBounds, setMapInstance } = useMap()
  const [wizardOpen, setWizardOpen] = useState(false)
  const [drawingEnabled, setDrawingEnabled] = useState(false)
  const [drawnGeometry, setDrawnGeometry] = useState<Feature<Polygon> | null>(
    null
  )
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })

  const initialCenter: [number, number] =
    lat !== undefined && lng !== undefined ? [lng, lat] : [0, 20]
  const initialZoom = zoom ?? 1.2
  const initialLayer = layer ?? "osm"

  useEffect(() => {
    if (createMonitoring) {
      setWizardOpen(true)
    }
  }, [createMonitoring])

  const handleDrawingModeChange = useCallback((enabled: boolean) => {
    setDrawingEnabled(enabled)
  }, [])

  const handleWizardClose = useCallback(() => {
    setWizardOpen(false)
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
    queryKey: ["monitorings", "with-aois"],
    queryFn: () =>
      MonitoringsService.readMonitorings({ limit: 1000, includeAois: true }),
  })

  const { data: scenesData } = useQuery({
    queryKey: ["scenes", "with-relations"],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        limit: 1000,
        includeRelations: true,
      }),
  })

  const aois: AOI[] = useMemo(() => {
    if (!monitoringsData?.data) return []

    const allAOIs: AOI[] = []
    for (const monitoring of monitoringsData.data) {
      if ("aois" in monitoring) {
        for (const aoi of monitoring.aois || []) {
          allAOIs.push({
            id: aoi.id,
            monitoringId: monitoring.id,
            monitoringName: monitoring.name,
            monitoringType: monitoring.monitoring_type,
            active: monitoring.active ?? false,
            geometry: aoi.geometry,
            createdAt: aoi.created_at,
            name: aoi.name,
          })
        }
      }
    }
    return allAOIs
  }, [monitoringsData])

  const scenes: ScenePublicWithRelations[] = useMemo(() => {
    if (!scenesData?.data) return []
    return scenesData.data.filter((scene) => scene.geometry)
  }, [scenesData])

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
        if (status === "processed")
          return processed && !scene.interpretation?.alert_triggered
        if (status === "unprocessed") return !processed
        if (status === "alert") return scene.interpretation?.alert_triggered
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

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

  const handleAOIClick = useCallback(
    (monitoringId: string) => {
      const returnTo = window.location.pathname + window.location.search
      navigate({
        to: "/dashboard/monitorings/$id",
        params: { id: monitoringId },
        search: { tab: "overview", returnTo },
      })
    },
    [navigate]
  )

  const handleSceneClick = useCallback(
    (sceneId: string) => {
      const returnTo = window.location.pathname + window.location.search
      navigate({
        to: "/dashboard/scenes/$id",
        params: { id: sceneId },
        search: { returnTo },
      })
    },
    [navigate]
  )

  const handleMapMove = useCallback(
    (center: [number, number], zoom: number) => {
      navigate({
        to: "/dashboard/map",
        search: (prev) => ({
          ...prev,
          lng: Math.round(center[0] * 100000) / 100000,
          lat: Math.round(center[1] * 100000) / 100000,
          zoom: Math.round(zoom * 100) / 100,
        }),
        replace: true,
      })
    },
    [navigate]
  )

  const handleLayerChange = useCallback(
    (layerId: "osm" | "aerial") => {
      navigate({
        to: "/dashboard/map",
        search: (prev) => ({
          ...prev,
          layer: layerId,
        }),
        replace: true,
      })
    },
    [navigate]
  )

  return (
    <Container maxW="full">
      <VStack gap={4} align="stretch">
        <HStack justify="space-between" align="center">
          <Heading size="lg" textAlign={{ base: "center", md: "left" }} py={12}>
            Map View
          </Heading>
        </HStack>

        <Box position="relative">
          <MapView
            initialCenter={initialCenter}
            initialZoom={initialZoom}
            initialLayer={initialLayer}
            height="calc(100vh - 250px)"
            onMapLoad={setMapInstance}
            onMapMove={handleMapMove}
            onLayerChange={handleLayerChange}
            aois={aois}
            scenes={scenes}
            drawingEnabled={drawingEnabled}
            drawnGeometry={drawnGeometry}
            onGeometryChange={handleGeometryChange}
            onZoomToAOIs={handleZoomToAOIs}
            onZoomToScenes={handleZoomToScenes}
            onFeaturesSelected={handleFeaturesSelected}
          />
          <InfoPanel
            aois={selectedFeatures.aois}
            scenes={selectedFeatures.scenes}
            onAOIClick={handleAOIClick}
            onSceneClick={handleSceneClick}
            onClose={handleCloseInfoPanel}
          />
          <MapFAB
            onClick={() => setWizardOpen(true)}
            ariaLabel="Create Monitoring"
          />
        </Box>
      </VStack>
      <CreateMonitoringWizard
        isOpen={wizardOpen}
        onOpenChange={setWizardOpen}
        drawnGeometry={drawnGeometry}
        onDrawingModeChange={handleDrawingModeChange}
        onClose={handleWizardClose}
      />
    </Container>
  )
}
