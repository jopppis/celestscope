import {
  Badge,
  Box,
  Card,
  Flex,
  Heading,
  HStack,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import type { Feature, Polygon } from "geojson"
import type maplibregl from "maplibre-gl"
import { useCallback, useMemo, useRef, useState } from "react"
import { FiMapPin } from "react-icons/fi"
import type { MonitoringAOIPublic, MonitoringPublic } from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { SelectedFeatures } from "@/components/Map/MapLayers"
import MapView, { type MapViewRef } from "@/components/Map/MapView"
import { ErrorBoundary } from "@/components/ui/error-boundary"
import { useMap } from "@/hooks/useMap"
import {
  calculateBoundsFromGeometries,
  calculateBoundsFromWKT,
} from "@/utils/mapUtils"
import { calculateAreaFromWKT } from "@/utils/monitoringArea"
import DeleteAOI from "./DeleteAOI"
import DrawingModeCard from "./DrawingModeCard"
import MapFAB from "./MapFAB"
import RenameAOI from "./RenameAOI"

interface MonitoringAOIsProps {
  monitoring: MonitoringPublic
  aois: MonitoringAOIPublic[]
  isLoading: boolean
}

const MonitoringAOIs = ({
  monitoring,
  aois,
  isLoading,
}: MonitoringAOIsProps) => {
  const [drawingMode, setDrawingMode] = useState(false)
  const [drawnGeometry, setDrawnGeometry] = useState<Feature<Polygon> | null>(
    null
  )
  const [drawingFeature, setDrawingFeature] = useState<Feature<Polygon> | null>(
    null
  )
  const [drawingToolMode, setDrawingToolMode] = useState<
    "polygon" | "rectangle"
  >("rectangle")
  const aoiMapsRef = useRef<Map<string, maplibregl.Map>>(new Map())
  const mapViewRef = useRef<MapViewRef>(null)
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })
  const { setMapInstance, fitBounds } = useMap()

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const handleStartDrawing = () => {
    setDrawingMode(true)
    setDrawnGeometry(null)
  }

  const handleCloseDrawing = () => {
    setDrawingMode(false)
    setDrawnGeometry(null)
    setDrawingFeature(null)
  }

  const handleDrawingFeatureChange = useCallback(
    (feature: Feature<Polygon> | null) => {
      setDrawingFeature(feature)
    },
    []
  )

  const handleGeometryChange = useCallback(
    (geometry: Feature<Polygon> | null) => {
      setDrawnGeometry(geometry)
    },
    []
  )

  const handleDrawingToolModeChange = useCallback(
    (mode: "polygon" | "rectangle") => {
      setDrawingToolMode(mode)
    },
    []
  )

  const mapAOIs = useMemo(
    () =>
      aois?.map((aoi) => ({
        id: aoi.id,
        monitoringId: monitoring.id,
        monitoringName: monitoring.name,
        monitoringType: monitoring.monitoring_type,
        active: monitoring.active ?? false,
        geometry: aoi.geometry,
        createdAt: aoi.created_at,
        name: aoi.name,
      })) ?? [],
    [
      aois,
      monitoring.id,
      monitoring.name,
      monitoring.monitoring_type,
      monitoring.active,
    ]
  )

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

  const handleZoomToAOI = useCallback(
    (geometry: string) => {
      const bounds = calculateBoundsFromWKT(geometry)
      if (bounds) {
        fitBounds(bounds, { padding: 100 })
      }
    },
    [fitBounds]
  )

  const initialBounds = useMemo(
    () => calculateBoundsFromGeometries(mapAOIs),
    [mapAOIs]
  )

  const perAOIMapData = useMemo(
    () =>
      aois.map((aoi) => ({
        aoi,
        mapAOIs: [
          {
            id: aoi.id,
            monitoringId: monitoring.id,
            monitoringName: monitoring.name,
            monitoringType: monitoring.monitoring_type,
            active: monitoring.active ?? false,
            geometry: aoi.geometry,
            createdAt: aoi.created_at,
            name: aoi.name,
          },
        ],
        bounds: calculateBoundsFromWKT(aoi.geometry),
      })),
    [
      aois,
      monitoring.id,
      monitoring.name,
      monitoring.monitoring_type,
      monitoring.active,
    ]
  )

  if (isLoading) {
    return (
      <VStack align="stretch" gap={4}>
        {[...Array(3)].map((_, i) => (
          <Skeleton key={i} height="200px" />
        ))}
      </VStack>
    )
  }

  return (
    <>
      <VStack align="stretch" gap={4}>
        <Box position="relative">
          <ErrorBoundary>
            <MapView
              ref={mapViewRef}
              height="500px"
              aois={mapAOIs}
              initialBounds={initialBounds}
              drawingEnabled={drawingMode}
              drawnGeometry={drawnGeometry}
              onMapLoad={setMapInstance}
              onGeometryChange={handleGeometryChange}
              onDrawingFeatureChange={handleDrawingFeatureChange}
              onFeaturesSelected={handleFeaturesSelected}
              onDrawingToolModeChange={handleDrawingToolModeChange}
            />
          </ErrorBoundary>
          <InfoPanel
            aois={selectedFeatures.aois}
            scenes={selectedFeatures.scenes}
            onZoomToAOI={handleZoomToAOI}
            onClose={handleCloseInfoPanel}
          />
          <MapFAB onClick={handleStartDrawing} ariaLabel="Add AOI" />
        </Box>

        <Heading as="h2" size="md" mt={4}>
          {aois.length > 0
            ? `${aois.length} ${aois.length === 1 ? "Area" : "Areas"}`
            : "Areas of Interest"}
        </Heading>

        {perAOIMapData.map(
          ({ aoi, mapAOIs: aoiMapData, bounds: aoiBounds }) => {
            const handleAOIMapLoad = (map: maplibregl.Map) => {
              aoiMapsRef.current.set(aoi.id, map)
            }

            return (
              <Card.Root key={aoi.id}>
                <Card.Header>
                  <Flex justify="space-between" align="start">
                    <VStack align="start" gap={1}>
                      <HStack>
                        <FiMapPin />
                        <Heading as="h3" size="sm">
                          {aoi.name}
                        </Heading>
                      </HStack>
                      <Text
                        fontSize="sm"
                        color="gray.600"
                        _dark={{ color: "gray.400" }}
                      >
                        Created {formatDate(aoi.created_at)}
                      </Text>
                    </VStack>
                    <HStack gap={1}>
                      <RenameAOI
                        aoiId={aoi.id}
                        monitoringId={monitoring.id}
                        currentName={aoi.name}
                      />
                      <DeleteAOI aoiId={aoi.id} monitoringId={monitoring.id} />
                    </HStack>
                  </Flex>
                </Card.Header>
                <Card.Body>
                  <VStack align="stretch" gap={4}>
                    <HStack gap={4}>
                      <Badge bg="orbital.electric.800" color="white">
                        Area: {calculateAreaFromWKT(aoi.geometry)}
                      </Badge>
                    </HStack>

                    {aoi.geometry && (
                      <Box position="relative">
                        <ErrorBoundary
                          fallback={
                            <Box
                              p={4}
                              bg="gray.50"
                              _dark={{ bg: "gray.900" }}
                              borderRadius="md"
                              textAlign="center"
                            >
                              <Text
                                fontSize="sm"
                                color="gray.600"
                                _dark={{ color: "gray.400" }}
                              >
                                Unable to display map
                              </Text>
                            </Box>
                          }
                        >
                          <MapView
                            height="300px"
                            aois={aoiMapData}
                            initialBounds={aoiBounds}
                            onMapLoad={handleAOIMapLoad}
                            onFeaturesSelected={handleFeaturesSelected}
                          />
                        </ErrorBoundary>
                      </Box>
                    )}
                  </VStack>
                </Card.Body>
              </Card.Root>
            )
          }
        )}
      </VStack>

      {drawingMode && (
        <DrawingModeCard
          monitoringId={monitoring.id}
          monitoringName={monitoring.name}
          drawnGeometry={drawnGeometry}
          drawingFeature={drawingFeature}
          onClose={handleCloseDrawing}
          onFinalizeDrawing={() => mapViewRef.current?.finalizeDrawing()}
          drawingToolMode={drawingToolMode}
        />
      )}
    </>
  )
}

export default MonitoringAOIs
