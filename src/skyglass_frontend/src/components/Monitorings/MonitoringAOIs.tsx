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
import { area } from "@turf/area"
import type { Feature, Polygon } from "geojson"
import maplibregl from "maplibre-gl"
import { useCallback, useRef, useState } from "react"
import { FiMapPin } from "react-icons/fi"
import { parse as wktToGeoJSON } from "wellknown"
import type { MonitoringAOIPublic, MonitoringPublic } from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { SelectedFeatures } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import { ErrorBoundary } from "@/components/ui/error-boundary"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"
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
  const [mainMap, setMainMap] = useState<maplibregl.Map | null>(null)
  const aoiMapsRef = useRef<Map<string, maplibregl.Map>>(new Map())
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })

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
  }

  const handleGeometryChange = useCallback(
    (geometry: Feature<Polygon> | null) => {
      setDrawnGeometry(geometry)
    },
    []
  )

  const mapAOIs =
    aois?.map((aoi) => ({
      id: aoi.id,
      monitoringId: monitoring.id,
      monitoringName: monitoring.name,
      monitoringType: monitoring.monitoring_type,
      active: monitoring.active ?? false,
      geometry: aoi.geometry,
      createdAt: aoi.created_at,
      name: aoi.name,
    })) ?? []

  const handleMapLoad = (map: maplibregl.Map) => {
    setMainMap(map)
  }

  const handleZoomToAOIs = useCallback(
    (active: boolean) => {
      if (!mainMap) return

      const filteredAOIs = mapAOIs.filter((aoi) => aoi.active === active)
      const bounds = calculateBoundsFromGeometries(filteredAOIs)

      if (bounds) {
        mainMap.fitBounds(bounds, { padding: 50, duration: 1000 })
      }
    },
    [mainMap, mapAOIs]
  )

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

  const calculateArea = (aoi: MonitoringAOIPublic): string => {
    try {
      const geojson = wktToGeoJSON(aoi.geometry)
      if (
        !geojson ||
        !("coordinates" in geojson) ||
        geojson.type !== "Polygon"
      ) {
        return "N/A"
      }

      const areaM2 = area(geojson)
      const areaKm2 = areaM2 / 1000000
      const areaHa = areaM2 / 10000

      if (areaKm2 >= 1) {
        return `${areaKm2.toFixed(2)} km²`
      }
      if (areaHa >= 1) {
        return `${areaHa.toFixed(2)} ha`
      }
      return `${areaM2.toFixed(2)} m²`
    } catch (error) {
      console.error("Failed to calculate area:", error)
      return "N/A"
    }
  }

  const initialBounds = calculateBoundsFromGeometries(mapAOIs)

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
              height="500px"
              aois={mapAOIs}
              initialBounds={initialBounds}
              drawingEnabled={drawingMode}
              drawnGeometry={drawnGeometry}
              onGeometryChange={handleGeometryChange}
              onMapLoad={handleMapLoad}
              onZoomToAOIs={handleZoomToAOIs}
              onFeaturesSelected={handleFeaturesSelected}
            />
          </ErrorBoundary>
          <InfoPanel
            aois={selectedFeatures.aois}
            scenes={selectedFeatures.scenes}
            onClose={handleCloseInfoPanel}
          />
          <MapFAB onClick={handleStartDrawing} ariaLabel="Add AOI" />
        </Box>

        <Heading as="h2" size="md" mt={4}>
          {aois.length > 0
            ? `${aois.length} ${aois.length === 1 ? "Area" : "Areas"}`
            : "Areas of Interest"}
        </Heading>

        {aois.map((aoi) => {
          const calculateAOIBounds = ():
            | [[number, number], [number, number]]
            | undefined => {
            try {
              const geojson = wktToGeoJSON(aoi.geometry)
              if (
                geojson &&
                "coordinates" in geojson &&
                geojson.type === "Polygon"
              ) {
                const bounds = new maplibregl.LngLatBounds()
                for (const coord of geojson.coordinates[0] as [
                  number,
                  number,
                ][]) {
                  bounds.extend(coord)
                }
                const sw = bounds.getSouthWest()
                const ne = bounds.getNorthEast()
                return [
                  [sw.lng, sw.lat],
                  [ne.lng, ne.lat],
                ]
              }
            } catch (error) {
              console.error("Failed to parse AOI geometry:", error)
            }
            return undefined
          }

          const aoiBounds = calculateAOIBounds()

          const handleAOIMapLoad = (map: maplibregl.Map) => {
            aoiMapsRef.current.set(aoi.id, map)
          }

          const handleZoomToAOI = () => {
            const aoiMap = aoiMapsRef.current.get(aoi.id)
            if (aoiMap && aoiBounds) {
              aoiMap.fitBounds(aoiBounds, { padding: 50, duration: 1000 })
            }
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
                      Area: {calculateArea(aoi)}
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
                          aois={[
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
                          ]}
                          initialBounds={aoiBounds}
                          onMapLoad={handleAOIMapLoad}
                          onZoomToAOIs={handleZoomToAOI}
                          onFeaturesSelected={handleFeaturesSelected}
                        />
                      </ErrorBoundary>
                    </Box>
                  )}
                </VStack>
              </Card.Body>
            </Card.Root>
          )
        })}
      </VStack>

      {drawingMode && (
        <DrawingModeCard
          monitoringId={monitoring.id}
          monitoringName={monitoring.name}
          drawnGeometry={drawnGeometry}
          onClose={handleCloseDrawing}
        />
      )}
    </>
  )
}

export default MonitoringAOIs
