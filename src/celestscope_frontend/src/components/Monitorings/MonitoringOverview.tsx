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
import type { Feature, Polygon } from "geojson"
import { useCallback, useMemo, useRef, useState } from "react"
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
import MapView, { type MapViewRef } from "@/components/Map/MapView"
import useCustomToast from "@/hooks/useCustomToast"
import { useMap } from "@/hooks/useMap"
import {
  calculateBoundsFromGeometries,
  calculateBoundsFromWKT,
} from "@/utils/mapUtils"
import DrawingModeCard from "./DrawingModeCard"
import MapFAB from "./MapFAB"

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
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })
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
  const mapViewRef = useRef<MapViewRef>(null)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const { setMapInstance, fitBounds } = useMap()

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

  const { data: scenes, isLoading: isLoadingScenes } = useQuery({
    queryKey: ["scenes", "monitoring", monitoring.id],
    queryFn: () =>
      ScenesService.readScenesForMonitoring({
        monitoringId: monitoring.id,
        limit: 1,
        skipped: false,
      }),
  })

  const { data: interpretations, isLoading: isLoadingInterpretations } =
    useQuery({
      queryKey: [
        "interpretations",
        "monitoring",
        "recent-alerts",
        monitoring.id,
      ],
      queryFn: () =>
        InterpretationsService.readInterpretationsForMonitoring({
          monitoringId: monitoring.id,
          limit: 10,
          alertTriggered: true,
        }),
    })

  const { data: notificationsData } = useQuery({
    queryKey: ["notifications", "monitoring", "unread", monitoring.id],
    queryFn: () =>
      NotificationsService.readNotificationsForMonitoring({
        monitoringId: monitoring.id,
        skip: 0,
        limit: 10,
        read: false,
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

  const sceneCount = scenes?.count ?? 0
  const alertCount = interpretations?.count ?? 0

  // Filter to only show unread alerts
  const recentAlerts = interpretations?.data
    .filter((i) => {
      if (!i.alert_triggered) return false
      const notification = notificationsData?.data?.find(
        (n) => n.interpretation_id === i.id
      )
      return !!notification && notification.read_at === null
    })
    .slice(0, 10)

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

  const initialBounds = useMemo(
    () => calculateBoundsFromGeometries(mapAOIs),
    [mapAOIs]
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

  return (
    <VStack align="stretch" gap={6}>
      <Card.Root>
        <Card.Header>
          <Heading as="h2" size="md">
            Details
          </Heading>
        </Card.Header>
        <Card.Body>
          <SimpleGrid columns={{ base: 1, sm: 2, md: 4 }} gap={4}>
            <Box>
              <Text
                fontSize="sm"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                Created
              </Text>
              <Text fontWeight="medium">
                {new Date(monitoring.created_at).toLocaleDateString()}
              </Text>
            </Box>
            <Box>
              <Text
                fontSize="sm"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                Updated
              </Text>
              <Text fontWeight="medium">
                {new Date(monitoring.updated_at).toLocaleDateString()}
              </Text>
            </Box>
            <Box>
              <Text
                fontSize="sm"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                Max Allowed Cloud Cover
              </Text>
              <Text fontWeight="medium">
                {monitoring.max_cloud_cover !== null &&
                monitoring.max_cloud_cover !== undefined
                  ? `${Math.round(monitoring.max_cloud_cover)}%`
                  : "100%"}
              </Text>
            </Box>
            <Box>
              <Text
                fontSize="sm"
                color="gray.600"
                _dark={{ color: "gray.400" }}
              >
                Min Data Coverage
              </Text>
              <Text fontWeight="medium">
                {monitoring.min_data_coverage !== null &&
                monitoring.min_data_coverage !== undefined
                  ? `${Math.round(monitoring.min_data_coverage)}%`
                  : "Not set"}
              </Text>
            </Box>
            {monitoring.monitoring_start_time && (
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Monitoring Start Time
                </Text>
                <Text fontWeight="medium">
                  {new Date(monitoring.monitoring_start_time).toLocaleString()}
                </Text>
              </Box>
            )}
          </SimpleGrid>
        </Card.Body>
      </Card.Root>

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
            ) : (
              <>
                <MapView
                  ref={mapViewRef}
                  height="400px"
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
                <InfoPanel
                  aois={selectedFeatures.aois}
                  scenes={selectedFeatures.scenes}
                  onZoomToAOI={handleZoomToAOI}
                  onClose={handleCloseInfoPanel}
                />
                <MapFAB onClick={handleStartDrawing} ariaLabel="Add AOI" />
              </>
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
                            <Badge bg="alert" color="gray.950" size="sm">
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
    </VStack>
  )
}

export default MonitoringOverview
