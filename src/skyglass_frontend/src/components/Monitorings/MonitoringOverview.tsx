import {
  Badge,
  Box,
  Button,
  Card,
  Grid,
  Heading,
  HStack,
  SimpleGrid,
  Skeleton,
  Stat,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import type maplibregl from "maplibre-gl"
import { useCallback, useState } from "react"
import { FiAlertCircle, FiBox, FiImage, FiMapPin } from "react-icons/fi"
import type {
  InterpretationPublic,
  MonitoringAOIPublic,
  MonitoringPublic,
} from "@/client"
import {
  InterpretationsService,
  NotificationsService,
  ScenesService,
} from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { SelectedFeatures } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import useCustomToast from "@/hooks/useCustomToast"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"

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
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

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

  const { data: notificationsData } = useQuery({
    queryKey: ["notifications", "monitoring", "with-relations", monitoring.id],
    queryFn: () =>
      NotificationsService.readNotificationsForMonitoring({
        monitoringId: monitoring.id,
        skip: 0,
        limit: 10000,
        includeRelations: true,
      }),
  })

  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
      queryClient.invalidateQueries({
        queryKey: ["interpretations"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as read")
    },
  })

  const markAsUnreadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsUnread({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as unread")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
      queryClient.invalidateQueries({
        queryKey: ["interpretations"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  const sceneCount = scenes?.data.length ?? 0
  const alertCount =
    interpretations?.data.filter((i) => i.alert_triggered).length ?? 0

  // Filter to only show unread alerts
  const recentAlerts = interpretations?.data
    .filter((i) => {
      if (!i.alert_triggered) return false
      const notification = notificationsData?.data?.find(
        (n) => n.interpretation_id === i.id
      )
      return !notification || notification.read_at === null
    })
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
      name: aoi.name,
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

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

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
            <Heading as="h2" size="md">
              <HStack>
                <FiMapPin />
                <Text>Areas of Interest</Text>
              </HStack>
            </Heading>
          </Card.Header>
          <Card.Body position="relative">
            {isLoadingAOIs ? (
              <Skeleton height="400px" />
            ) : aois.length > 0 ? (
              <>
                <MapView
                  height="400px"
                  aois={mapAOIs}
                  initialBounds={initialBounds}
                  onMapLoad={handleMapLoad}
                  onZoomToAOIs={handleZoomToAOIs}
                  onFeaturesSelected={handleFeaturesSelected}
                />
                <InfoPanel
                  aois={selectedFeatures.aois}
                  scenes={selectedFeatures.scenes}
                  onClose={handleCloseInfoPanel}
                />
              </>
            ) : (
              <Box
                p={4}
                textAlign="center"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                <FiMapPin size={48} style={{ margin: "0 auto" }} />
                <Text mt={2}>No AOIs defined yet</Text>
              </Box>
            )}
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Header>
            <Heading as="h2" size="md">
              <HStack>
                <FiAlertCircle />
                <Text>Recent Unread Alerts</Text>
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
                {recentAlerts.map((alert: InterpretationPublic) => {
                  const notification = notificationsData?.data?.find(
                    (n) => n.interpretation_id === alert.id
                  )
                  const isRead = notification?.read_at !== null

                  const handleMarkAsRead = (e: React.MouseEvent) => {
                    e.stopPropagation()
                    if (notification?.id) {
                      markAsReadMutation.mutate(notification.id)
                    }
                  }

                  const handleMarkAsUnread = (e: React.MouseEvent) => {
                    e.stopPropagation()
                    if (notification?.id) {
                      markAsUnreadMutation.mutate(notification.id)
                    }
                  }

                  return (
                    <Card.Root key={alert.id} size="sm">
                      <Card.Body>
                        <HStack justify="space-between" mb={2} flexWrap="wrap">
                          <HStack gap={1}>
                            <Badge bg="alert.bg" color="white" size="sm">
                              Alert
                            </Badge>
                            {alert.confidence !== null &&
                              alert.confidence !== undefined && (
                                <Badge
                                  bg="status.muted"
                                  color="white"
                                  size="sm"
                                >
                                  {Math.round(alert.confidence * 100)}%
                                </Badge>
                              )}
                            {notification && (
                              <Badge
                                bg={isRead ? "success.bg" : "status.muted"}
                                color="white"
                                variant={isRead ? "subtle" : "outline"}
                                size="sm"
                              >
                                {isRead ? "Read" : "Unread"}
                              </Badge>
                            )}
                          </HStack>
                          <Text
                            fontSize="xs"
                            color="gray.600"
                            _dark={{ color: "gray.400" }}
                          >
                            {new Date(alert.created_at).toLocaleDateString()}
                          </Text>
                        </HStack>
                        <Text fontSize="sm" lineClamp={2} mb={2}>
                          {alert.interpretation_text}
                        </Text>
                        <HStack justify="flex-end" gap={2}>
                          {notification && !isRead && (
                            <Button
                              size="xs"
                              variant="ghost"
                              onClick={handleMarkAsRead}
                              disabled={markAsReadMutation.isPending}
                            >
                              Mark as read
                            </Button>
                          )}
                          {notification && isRead && (
                            <Button
                              size="xs"
                              variant="ghost"
                              onClick={handleMarkAsUnread}
                              disabled={markAsUnreadMutation.isPending}
                            >
                              Mark as unread
                            </Button>
                          )}
                        </HStack>
                      </Card.Body>
                    </Card.Root>
                  )
                })}
              </VStack>
            ) : (
              <Box
                p={4}
                textAlign="center"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                <FiBox size={48} style={{ margin: "0 auto" }} />
                <Text mt={2}>No unread alerts</Text>
              </Box>
            )}
          </Card.Body>
        </Card.Root>
      </Grid>
    </VStack>
  )
}

export default MonitoringOverview
