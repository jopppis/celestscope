import {
  Badge,
  Box,
  Card,
  Grid,
  HStack,
  Heading,
  SimpleGrid,
  Skeleton,
  Stat,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { FiAlertCircle, FiBox, FiImage, FiMapPin } from "react-icons/fi"

import type {
  InterpretationPublic,
  MonitoringAOIPublic,
  MonitoringPublic,
} from "@/client"
import { InterpretationsService, ScenesService } from "@/client"
import MapView from "@/components/Map/MapView"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"
import type maplibregl from "maplibre-gl"
import { useCallback, useState } from "react"

interface MonitoringOverviewProps {
  monitoring: MonitoringPublic
  aois: MonitoringAOIPublic[]
  isLoadingAOIs: boolean
}

const MonitoringOverview = ({
  monitoring,
  aois,
  isLoadingAOIs,
}: MonitoringOverviewProps) => {
  const [overviewMap, setOverviewMap] = useState<maplibregl.Map | null>(null)

  const { data: scenes, isLoading: isLoadingScenes } = useQuery({
    queryKey: ["scenes", "monitoring", monitoring.id],
    queryFn: () =>
      ScenesService.readScenesForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
      }),
  })

  const { data: interpretations, isLoading: isLoadingInterpretations } =
    useQuery({
      queryKey: ["interpretations", "monitoring", monitoring.id],
      queryFn: () =>
        InterpretationsService.readInterpretationsForMonitoring({
          monitoringId: monitoring.id,
          limit: 10,
        }),
    })

  const sceneCount = scenes?.data.length ?? 0
  const alertCount =
    interpretations?.data.filter((i) => i.alert_triggered).length ?? 0

  const recentAlerts = interpretations?.data
    .filter((i) => i.alert_triggered)
    .slice(0, 10)

  const mapAOIs =
    aois?.map((aoi) => ({
      id: aoi.id,
      monitoringId: monitoring.id,
      monitoringName: monitoring.name,
      monitoringType: monitoring.monitoring_type,
      active: monitoring.active ?? false,
      geometry: aoi.geometry,
      createdAt: aoi.created_at,
    })) ?? []

  const initialBounds = calculateBoundsFromGeometries(mapAOIs)

  const handleMapLoad = (map: maplibregl.Map) => {
    setOverviewMap(map)
  }

  const handleZoomToAOIs = useCallback(
    (active: boolean) => {
      if (!overviewMap) return

      const filteredAOIs = mapAOIs.filter((aoi) => aoi.active === active)
      const bounds = calculateBoundsFromGeometries(filteredAOIs)

      if (bounds) {
        overviewMap.fitBounds(bounds, { padding: 50, duration: 1000 })
      }
    },
    [overviewMap, mapAOIs]
  )

  return (
    <VStack align="stretch" gap={6}>
      <SimpleGrid columns={{ base: 1, md: 3 }} gap={4}>
        <Card.Root>
          <Card.Body gap={2}>
            <HStack>
              <Box p={2} borderRadius="md" bg="blue.500/10" color="blue.500">
                <FiMapPin size={20} />
              </Box>
              <Stat.Root>
                <Stat.Label>Total AOIs</Stat.Label>
                {isLoadingAOIs ? (
                  <Skeleton height="32px" width="60px" />
                ) : (
                  <Stat.ValueText fontSize="2xl" fontWeight="bold">
                    {aois.length}
                  </Stat.ValueText>
                )}
              </Stat.Root>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body gap={2}>
            <HStack>
              <Box p={2} borderRadius="md" bg="green.500/10" color="green.500">
                <FiImage size={20} />
              </Box>
              <Stat.Root>
                <Stat.Label>Total Scenes</Stat.Label>
                {isLoadingScenes ? (
                  <Skeleton height="32px" width="60px" />
                ) : (
                  <Stat.ValueText fontSize="2xl" fontWeight="bold">
                    {sceneCount}
                  </Stat.ValueText>
                )}
              </Stat.Root>
            </HStack>
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Body gap={2}>
            <HStack>
              <Box p={2} borderRadius="md" bg="red.500/10" color="red.500">
                <FiAlertCircle size={20} />
              </Box>
              <Stat.Root>
                <Stat.Label>Alerts Triggered</Stat.Label>
                {isLoadingInterpretations ? (
                  <Skeleton height="32px" width="60px" />
                ) : (
                  <Stat.ValueText fontSize="2xl" fontWeight="bold">
                    {alertCount}
                  </Stat.ValueText>
                )}
              </Stat.Root>
            </HStack>
          </Card.Body>
        </Card.Root>
      </SimpleGrid>

      <Grid templateColumns={{ base: "1fr", lg: "1fr 1fr" }} gap={6}>
        <Card.Root>
          <Card.Header>
            <Heading size="md">
              <HStack>
                <FiMapPin />
                <Text>Areas of Interest</Text>
              </HStack>
            </Heading>
          </Card.Header>
          <Card.Body>
            {isLoadingAOIs ? (
              <Skeleton height="400px" />
            ) : aois.length > 0 ? (
              <MapView
                height="400px"
                aois={mapAOIs}
                initialBounds={initialBounds}
                hideSceneControls={true}
                onMapLoad={handleMapLoad}
                onZoomToAOIs={handleZoomToAOIs}
              />
            ) : (
              <Box p={4} textAlign="center" color="gray.500">
                <FiMapPin size={48} style={{ margin: "0 auto" }} />
                <Text mt={2}>No AOIs defined yet</Text>
              </Box>
            )}
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Header>
            <Heading size="md">
              <HStack>
                <FiAlertCircle />
                <Text>Recent Alerts</Text>
              </HStack>
            </Heading>
          </Card.Header>
          <Card.Body>
            {isLoadingInterpretations ? (
              <VStack align="stretch" gap={2}>
                {[...Array(3)].map((_, i) => (
                  <Skeleton key={i} height="80px" />
                ))}
              </VStack>
            ) : recentAlerts && recentAlerts.length > 0 ? (
              <VStack align="stretch" gap={2} maxH="400px" overflowY="auto">
                {recentAlerts.map((alert: InterpretationPublic) => (
                  <Card.Root key={alert.id} size="sm">
                    <Card.Body>
                      <HStack justify="space-between" mb={2}>
                        <Badge colorPalette="red" size="sm">
                          Alert
                        </Badge>
                        <Text fontSize="xs" color="gray.500">
                          {new Date(alert.created_at).toLocaleDateString()}
                        </Text>
                      </HStack>
                      <Text fontSize="sm" lineClamp={2}>
                        {alert.interpretation_text}
                      </Text>
                      {alert.confidence !== null &&
                        alert.confidence !== undefined && (
                          <Text fontSize="xs" color="gray.500" mt={1}>
                            Confidence: {Math.round(alert.confidence * 100)}%
                          </Text>
                        )}
                    </Card.Body>
                  </Card.Root>
                ))}
              </VStack>
            ) : (
              <Box p={4} textAlign="center" color="gray.500">
                <FiBox size={48} style={{ margin: "0 auto" }} />
                <Text mt={2}>No alerts triggered yet</Text>
              </Box>
            )}
          </Card.Body>
        </Card.Root>
      </Grid>
    </VStack>
  )
}

export default MonitoringOverview
