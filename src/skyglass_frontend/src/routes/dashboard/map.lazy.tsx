import { Container, Heading, HStack, VStack } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createLazyFileRoute, getRouteApi } from "@tanstack/react-router"
import type { Feature, Polygon } from "geojson"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import {
  MonitoringsService,
  type ScenePublicWithRelations_Output,
  ScenesService,
} from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { AOI, SelectedFeatures } from "@/components/Map/MapLayers"
import MapView, { type MapViewRef } from "@/components/Map/MapView"
import CreateMonitoringWizard from "@/components/Monitorings/CreateMonitoringWizard"
import MapFAB from "@/components/Monitorings/MapFAB"
import { useMap } from "@/hooks/useMap"
import { pushToNavStack } from "@/utils"
import { calculateBoundsFromWKT } from "@/utils/mapUtils"

export const Route = createLazyFileRoute("/dashboard/map")({
  component: MapPage,
})

const routeApi = getRouteApi("/dashboard/map")

function MapPage() {
  const { createMonitoring, zoom, lat, lng, layer } = routeApi.useSearch()
  const navigate = routeApi.useNavigate()
  const { setMapInstance, fitBounds } = useMap()
  const mapViewRef = useRef<MapViewRef>(null)
  const [wizardOpen, setWizardOpen] = useState(false)
  const [drawingEnabled, setDrawingEnabled] = useState(false)
  const [drawnGeometry, setDrawnGeometry] = useState<Feature<Polygon> | null>(
    null
  )
  const [drawingFeature, setDrawingFeature] = useState<Feature<Polygon> | null>(
    null
  )
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })
  const [drawingToolMode, setDrawingToolMode] = useState<
    "polygon" | "rectangle"
  >("rectangle")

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
    setDrawingFeature(null)
  }, [])

  const handleGeometryChange = useCallback(
    (geometry: Feature<Polygon> | null) => {
      setDrawnGeometry(geometry)
    },
    []
  )

  const handleDrawingFeatureChange = useCallback(
    (feature: Feature<Polygon> | null) => {
      setDrawingFeature(feature)
    },
    []
  )

  const handleDrawingToolModeChange = useCallback(
    (mode: "polygon" | "rectangle") => {
      setDrawingToolMode(mode)
    },
    []
  )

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

  const scenes: ScenePublicWithRelations_Output[] = useMemo(() => {
    if (!scenesData?.data) return []
    return (scenesData.data as ScenePublicWithRelations_Output[]).filter(
      (scene) => scene.geometry
    )
  }, [scenesData])

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

  const handleAOIClick = useCallback(
    (monitoringId: string) => {
      pushToNavStack()
      navigate({
        to: "/dashboard/monitorings/$id",
        params: { id: monitoringId },
        search: { tab: "overview" },
      })
    },
    [navigate]
  )

  const handleSceneClick = useCallback(
    (sceneId: string) => {
      pushToNavStack()
      navigate({
        to: "/dashboard/scenes/$id",
        params: { id: sceneId },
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

  const handleZoomToAOI = useCallback(
    (geometry: string) => {
      const bounds = calculateBoundsFromWKT(geometry)
      if (bounds) {
        fitBounds(bounds, { padding: 100 })
      }
    },
    [fitBounds]
  )

  return (
    <Container maxW="full">
      <VStack gap={4} align="stretch">
        <HStack justify="space-between" align="center">
          <Heading
            as="h1"
            size="lg"
            textAlign={{ base: "center", md: "left" }}
            py={2}
          >
            Map View
          </Heading>
        </HStack>

        <MapView
          ref={mapViewRef}
          initialCenter={initialCenter}
          initialZoom={initialZoom}
          initialLayer={initialLayer}
          height="calc(100vh - 150px)"
          onMapLoad={setMapInstance}
          onMapMove={handleMapMove}
          onLayerChange={handleLayerChange}
          aois={aois}
          scenes={scenes}
          drawingEnabled={drawingEnabled}
          drawnGeometry={drawnGeometry}
          onGeometryChange={handleGeometryChange}
          onDrawingFeatureChange={handleDrawingFeatureChange}
          onFeaturesSelected={handleFeaturesSelected}
          onDrawingToolModeChange={handleDrawingToolModeChange}
        >
          <InfoPanel
            aois={selectedFeatures.aois}
            scenes={selectedFeatures.scenes}
            onAOIClick={handleAOIClick}
            onSceneClick={handleSceneClick}
            onZoomToAOI={handleZoomToAOI}
            onClose={handleCloseInfoPanel}
          />
          <MapFAB
            onClick={() => setWizardOpen(true)}
            ariaLabel="Create Monitoring"
          />
        </MapView>
      </VStack>
      <CreateMonitoringWizard
        isOpen={wizardOpen}
        onOpenChange={setWizardOpen}
        drawnGeometry={drawnGeometry}
        drawingFeature={drawingFeature}
        onDrawingModeChange={handleDrawingModeChange}
        onClose={handleWizardClose}
        onFinalizeDrawing={() => mapViewRef.current?.finalizeDrawing()}
        drawingToolMode={drawingToolMode}
      />
    </Container>
  )
}
