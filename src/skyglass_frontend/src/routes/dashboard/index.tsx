import {
  Badge,
  Box,
  Button,
  Flex,
  Grid,
  Heading,
  HStack,
  Icon,
  Image,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import {
  createFileRoute,
  Link as RouterLink,
  useNavigate,
} from "@tanstack/react-router"
import {
  FiActivity,
  FiAlertTriangle,
  FiEye,
  FiLayers,
  FiMap,
  FiPlus,
} from "react-icons/fi"

import type {
  InterpretationPublic,
  MonitoringSummary,
  NotificationPublicWithRelations_Output,
  ScenePublic,
  UserStats,
} from "@/client"
import {
  InterpretationsService,
  NotificationsService,
  ScenesService,
  UsersService,
} from "@/client"
import useCustomToast from "@/hooks/useCustomToast"
import { pushToNavStack } from "@/utils"

export const Route = createFileRoute("/dashboard/")({
  component: Dashboard,
})

function Dashboard() {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: stats, isLoading: statsLoading } = useQuery<UserStats>({
    queryKey: ["userStats"],
    queryFn: () => UsersService.getUserStats(),
    refetchInterval: 10 * 60 * 1000,
  })

  const { data: monitorings, isLoading: monitoringsLoading } = useQuery({
    queryKey: ["monitoringsSummary"],
    queryFn: () => UsersService.getUserMonitoringsSummary(),
    refetchInterval: 10 * 60 * 1000,
  })

  const { data: recentAlerts, isLoading: alertsLoading } = useQuery({
    queryKey: ["recentAlerts"],
    queryFn: () =>
      InterpretationsService.readAllInterpretationsForUser({
        limit: 5,
        alertTriggered: true,
      }),
    refetchInterval: 10 * 60 * 1000,
  })

  const { data: recentScenes, isLoading: scenesLoading } = useQuery({
    queryKey: ["recentScenes"],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        limit: 6,
        skipped: false,
        includeSignedUrl: true,
      }),
    refetchInterval: 10 * 60 * 1000,
  })

  const { data: notificationsData, isLoading: notificationsLoading } = useQuery(
    {
      queryKey: ["notifications", "all", "with-relations"],
      queryFn: () =>
        NotificationsService.readAllNotificationsForUser({
          skip: 0,
          limit: 10000,
          includeRelations: true,
        }),
    }
  )

  // Get image-only notifications (no interpretation_id) that are unread
  const unreadImageNotifications = (notificationsData?.data ?? []).filter(
    (n: NotificationPublicWithRelations_Output) =>
      !n.interpretation_id && n.read_at === null
  )

  return (
    <Box minH="100vh" position="relative" pb={8} layerStyle="bg.radial-accent">
      <Box maxW="full" px={{ base: 4, md: 0 }} position="relative" zIndex={1}>
        <Flex
          direction={{ base: "column", lg: "row" }}
          gap={6}
          align={{ base: "stretch", lg: "flex-end" }}
          mb={8}
          pb={6}
          borderBottomWidth="1px"
          borderColor="border"
          position="relative"
        >
          <Box flex="1">
            <Text textStyle="label.subsection" color="accent.text" mb={2}>
              System Dashboard
            </Text>
            <Heading as="h1" textStyle="heading.page" mb={3}>
              Overview
            </Heading>
            <Flex gap={{ base: 4, md: 6 }} flexWrap="wrap" align="center">
              <Flex align="center" gap={2}>
                <Icon
                  as={FiActivity}
                  fontSize="lg"
                  color="accent.fg"
                  aria-label="Activity indicator"
                />
                {statsLoading ? (
                  <Skeleton height="20px" width="40px" />
                ) : (
                  <>
                    <Text fontSize="xl" fontWeight="700">
                      {stats?.active_monitorings ?? 0}
                      {stats?.total_monitorings !== undefined && (
                        <Text
                          as="span"
                          fontSize="sm"
                          color="fg.subdued"
                          fontWeight="400"
                        >
                          /{stats.total_monitorings}
                        </Text>
                      )}
                    </Text>
                    <Text fontSize="sm" color="fg.subtle">
                      Active Monitorings
                    </Text>
                  </>
                )}
              </Flex>

              <Box
                height="20px"
                width="1px"
                bg="border.divider"
                display={{ base: "none", md: "block" }}
              />

              <Flex align="center" gap={2}>
                <Icon
                  as={FiLayers}
                  fontSize="lg"
                  color="secondary.fg"
                  aria-label="Scenes indicator"
                />
                {statsLoading ? (
                  <Skeleton height="20px" width="40px" />
                ) : (
                  <>
                    <Text fontSize="xl" fontWeight="700">
                      {stats?.total_scenes ?? 0}
                    </Text>
                    <Text fontSize="sm" color="fg.subtle">
                      Scenes
                    </Text>
                  </>
                )}
              </Flex>

              <Box
                height="20px"
                width="1px"
                bg="border.divider"
                display={{ base: "none", md: "block" }}
              />

              <Flex align="center" gap={2}>
                <Icon
                  as={FiAlertTriangle}
                  fontSize="lg"
                  color="alert"
                  aria-label="Alerts indicator"
                />
                {statsLoading || alertsLoading || notificationsLoading ? (
                  <Skeleton height="20px" width="40px" />
                ) : (
                  <>
                    <Text fontSize="xl" fontWeight="700">
                      {(() => {
                        const unreadAiAlerts = (
                          recentAlerts?.data ?? []
                        ).filter((alert: InterpretationPublic) => {
                          const notification = notificationsData?.data?.find(
                            (n) => n.interpretation_id === alert.id
                          )
                          return !notification || notification.read_at === null
                        }).length
                        return unreadAiAlerts + unreadImageNotifications.length
                      })()}
                      <Text
                        as="span"
                        fontSize="sm"
                        color="fg.subdued"
                        fontWeight="400"
                      >
                        /
                        {(stats?.total_alerts ?? 0) +
                          unreadImageNotifications.length}
                      </Text>
                    </Text>
                    <Text fontSize="sm" color="fg.subtle">
                      Unread Notifications
                    </Text>
                  </>
                )}
              </Flex>
            </Flex>
          </Box>

          <HStack gap={3}>
            <RouterLink to="/dashboard/map">
              <Button
                size="md"
                variant="outline"
                borderColor="border"
                color="fg"
                _hover={{
                  bg: "bg.subtle",
                  borderColor: "fg.muted",
                }}
                fontWeight="600"
                aria-label="Open map view"
              >
                <FiMap aria-hidden="true" />
                Map
              </Button>
            </RouterLink>
            <RouterLink to="/dashboard/map" search={{ createMonitoring: true }}>
              <Button
                variant={"accent" as any}
                size="md"
                aria-label="Create new monitoring area"
              >
                <FiPlus aria-hidden="true" />
                New Monitoring
              </Button>
            </RouterLink>
          </HStack>
        </Flex>

        <Grid templateColumns={{ base: "1fr", xl: "1.5fr 1fr" }} gap={6} mb={8}>
          <Box>
            <Flex justify="space-between" align="center" mb={4}>
              <Box>
                <Text textStyle="label.subsection" color="alert.text">
                  Alerts
                </Text>
                <Heading as="h2" textStyle="heading.card" mt={1}>
                  Unread Notifications
                </Heading>
              </Box>
              <RouterLink to="/dashboard/alerts/" search={{ page: 1 }}>
                <Button
                  size="sm"
                  variant="ghost"
                  color="alert.textDark"
                  fontFamily="heading"
                  aria-label="View all alerts"
                >
                  View All
                </Button>
              </RouterLink>
            </Flex>

            <VStack gap={3} align="stretch">
              {alertsLoading || notificationsLoading
                ? [1, 2, 3].map((i) => <Skeleton key={i} height="90px" />)
                : (() => {
                    const unreadAiAlerts = (recentAlerts?.data ?? []).filter(
                      (alert: InterpretationPublic) => {
                        const notification = notificationsData?.data?.find(
                          (n) => n.interpretation_id === alert.id
                        )
                        return !notification || notification.read_at === null
                      }
                    )

                    const hasUnread =
                      unreadAiAlerts.length > 0 ||
                      unreadImageNotifications.length > 0

                    return hasUnread ? (
                      <>
                        {unreadAiAlerts.map((alert: InterpretationPublic) => {
                          const notification = notificationsData?.data?.find(
                            (n) => n.interpretation_id === alert.id
                          )
                          return (
                            <AlertPanel
                              key={alert.id}
                              alert={alert}
                              notificationId={notification?.id}
                              isRead={notification?.read_at !== null}
                              queryClient={queryClient}
                              showSuccessToast={showSuccessToast}
                              showErrorToast={showErrorToast}
                            />
                          )
                        })}
                        {unreadImageNotifications
                          .slice(0, 5)
                          .map(
                            (
                              notification: NotificationPublicWithRelations_Output
                            ) => (
                              <ImageNotificationPanel
                                key={notification.id}
                                notification={notification}
                                queryClient={queryClient}
                                showSuccessToast={showSuccessToast}
                                showErrorToast={showErrorToast}
                              />
                            )
                          )}
                      </>
                    ) : (
                      <EmptyPanel
                        icon={FiAlertTriangle}
                        message="No unread notifications"
                        description="All clear in monitored areas"
                      />
                    )
                  })()}
            </VStack>
          </Box>

          <Box>
            <Box mb={4}>
              <Text textStyle="label.subsection" color="accent.text">
                Currently active
              </Text>
              <Heading as="h2" textStyle="heading.card" mt={1}>
                Monitoring Status
              </Heading>
            </Box>

            <VStack gap={3} align="stretch">
              {monitoringsLoading ? (
                [1, 2, 3].map((i) => <Skeleton key={i} height="70px" />)
              ) : monitorings?.data && monitorings.data.length > 0 ? (
                monitorings.data
                  .filter((m: MonitoringSummary) => m.active)
                  .slice(0, 5)
                  .map((monitoring: MonitoringSummary) => (
                    <MonitoringPanel
                      key={monitoring.id}
                      monitoring={monitoring}
                    />
                  ))
              ) : (
                <EmptyPanel
                  icon={FiEye}
                  message="No active monitoring"
                  description="Create your first monitoring area"
                />
              )}
            </VStack>
          </Box>
        </Grid>

        <Box>
          <Flex justify="space-between" align="center" mb={4}>
            <Box>
              <Text textStyle="label.subsection" color="secondary.text">
                Newest imagery
              </Text>
              <Heading as="h2" textStyle="heading.card" mt={1}>
                Recent Scenes
              </Heading>
            </Box>
            <RouterLink to="/dashboard/scenes/" search={{ page: 1 }}>
              <Button
                size="sm"
                variant="ghost"
                color="secondary.text"
                fontFamily="heading"
                aria-label="View all scenes"
              >
                View All
              </Button>
            </RouterLink>
          </Flex>

          {scenesLoading ? (
            <Grid
              templateColumns={{
                base: "repeat(2, 1fr)",
                md: "repeat(3, 1fr)",
                lg: "repeat(6, 1fr)",
              }}
              gap={3}
            >
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <Skeleton key={i} height="140px" />
              ))}
            </Grid>
          ) : (
            (() => {
              const scenes = recentScenes?.data ?? []
              return scenes.length > 0 ? (
                <Grid
                  templateColumns={{
                    base: "repeat(2, 1fr)",
                    md: "repeat(3, 1fr)",
                    lg: "repeat(6, 1fr)",
                  }}
                  gap={3}
                >
                  {scenes.map((scene: ScenePublic) => (
                    <ScenePanel key={scene.id} scene={scene} />
                  ))}
                </Grid>
              ) : (
                <EmptyPanel
                  icon={FiLayers}
                  message="No scenes processed"
                  description="Scenes will appear as they are captured"
                />
              )
            })()
          )}
        </Box>
      </Box>
    </Box>
  )
}

function AlertPanel({
  alert,
  notificationId,
  isRead,
  queryClient,
  showSuccessToast,
  showErrorToast,
}: {
  alert: InterpretationPublic
  notificationId?: string
  isRead?: boolean
  queryClient: ReturnType<typeof useQueryClient>
  showSuccessToast: (message: string) => void
  showErrorToast: (message: string) => void
}) {
  const navigate = useNavigate()
  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
      queryClient.invalidateQueries({ queryKey: ["recentAlerts"] })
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
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
      queryClient.invalidateQueries({ queryKey: ["recentAlerts"] })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  const formattedDate = new Date(alert.created_at).toLocaleDateString(
    undefined,
    {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }
  )

  const handleMarkAsRead = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (notificationId) {
      markAsReadMutation.mutate(notificationId)
    }
  }

  const handleMarkAsUnread = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (notificationId) {
      markAsUnreadMutation.mutate(notificationId)
    }
  }

  const handleClick = () => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: alert.scene_id },
    })
  }

  return (
    <Box
      position="relative"
      layerStyle="card.alert"
      onClick={handleClick}
      role="article"
      aria-label={`Alert: ${alert.interpretation_text}`}
    >
      <Flex justify="space-between" align="flex-start" mb={2}>
        <HStack gap={2}>
          <Icon as={FiAlertTriangle} color="alert" aria-hidden="true" />
          <Badge bg="alert" color="gray.950" fontSize="xs" px={2}>
            Alert
          </Badge>
          {alert.confidence && (
            <Text
              fontSize="xs"
              color={{ _light: "fg.muted", _dark: "fg.subtle" }}
            >
              {Math.round(alert.confidence * 100)}% confidence
            </Text>
          )}
        </HStack>
        <HStack gap={2}>
          {notificationId && !isRead && (
            <Button
              size="xs"
              variant="ghost"
              onClick={handleMarkAsRead}
              disabled={markAsReadMutation.isPending}
              fontSize="xs"
              aria-label="Mark this alert as read"
            >
              Mark as read
            </Button>
          )}
          {notificationId && isRead && (
            <Button
              size="xs"
              variant="ghost"
              onClick={handleMarkAsUnread}
              disabled={markAsUnreadMutation.isPending}
              fontSize="xs"
              aria-label="Mark this alert as unread"
            >
              Mark as unread
            </Button>
          )}
        </HStack>
      </Flex>
      <Text fontSize="sm" color="fg" mb={2} lineClamp={2}>
        {alert.interpretation_text}
      </Text>
      <Text fontSize="xs" color={{ _light: "fg.muted", _dark: "fg.subtle" }}>
        {formattedDate}
      </Text>
    </Box>
  )
}

function ImageNotificationPanel({
  notification,
  queryClient,
  showSuccessToast,
  showErrorToast,
}: {
  notification: NotificationPublicWithRelations_Output
  queryClient: ReturnType<typeof useQueryClient>
  showSuccessToast: (message: string) => void
  showErrorToast: (message: string) => void
}) {
  const navigate = useNavigate()
  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Notification marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
    },
    onError: () => {
      showErrorToast("Failed to mark notification as read")
    },
  })

  const markAsUnreadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsUnread({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Notification marked as unread")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
    },
    onError: () => {
      showErrorToast("Failed to mark notification as unread")
    },
  })

  const formattedDate = new Date(notification.created_at).toLocaleDateString(
    undefined,
    {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }
  )

  const isRead = notification.read_at !== null

  const handleMarkAsRead = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    markAsReadMutation.mutate(notification.id)
  }

  const handleMarkAsUnread = (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    markAsUnreadMutation.mutate(notification.id)
  }

  const handleClick = () => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: notification.scene_id },
    })
  }

  return (
    <Box
      position="relative"
      layerStyle="card.interactive"
      onClick={handleClick}
      role="article"
      aria-label="New image notification"
    >
      <Flex justify="space-between" align="flex-start" mb={2}>
        <HStack gap={2}>
          <Icon as={FiLayers} color="success.fg" aria-hidden="true" />
          <Badge bg="success.bg" color="white" fontSize="xs" px={2}>
            New Image
          </Badge>
        </HStack>
        <HStack gap={2}>
          {!isRead && (
            <Button
              size="xs"
              variant="ghost"
              onClick={handleMarkAsRead}
              disabled={markAsReadMutation.isPending}
              fontSize="xs"
              aria-label="Mark this notification as read"
            >
              Mark as read
            </Button>
          )}
          {isRead && (
            <Button
              size="xs"
              variant="ghost"
              onClick={handleMarkAsUnread}
              disabled={markAsUnreadMutation.isPending}
              fontSize="xs"
              aria-label="Mark this notification as unread"
            >
              Mark as unread
            </Button>
          )}
        </HStack>
      </Flex>
      <Text fontSize="sm" color="fg" mb={2}>
        New satellite imagery available
        {notification.scene?.acquisition_datetime &&
          ` from ${new Date(notification.scene.acquisition_datetime).toLocaleDateString()}`}
      </Text>
      <Text fontSize="xs" color={{ _light: "fg.muted", _dark: "fg.subtle" }}>
        {formattedDate}
      </Text>
    </Box>
  )
}

function MonitoringPanel({ monitoring }: { monitoring: MonitoringSummary }) {
  return (
    <RouterLink
      to="/dashboard/monitorings/$id"
      params={{ id: monitoring.id }}
      search={{ tab: "overview" }}
      style={{ textDecoration: "none" }}
    >
      <Box
        position="relative"
        p={3}
        layerStyle="card.interactive"
        role="article"
        aria-label={`Monitoring: ${monitoring.name}, ${monitoring.scene_count} scenes, ${monitoring.alert_count} alerts`}
      >
        <Flex justify="space-between" align="center" mb={2}>
          <Text fontWeight="700" fontSize="sm" fontFamily="heading" color="fg">
            {monitoring.name}
          </Text>
          <Badge
            bg="success.bg"
            color="white"
            fontSize="xs"
            px={2}
            fontWeight="600"
          >
            Active
          </Badge>
        </Flex>
        <HStack fontSize="xs" color="fg.subdued" gap={4}>
          <Text>
            {monitoring.scene_count} scene
            {monitoring.scene_count !== 1 ? "s" : ""}
          </Text>
          <Text>
            {monitoring.alert_count} alert
            {monitoring.alert_count !== 1 ? "s" : ""}
          </Text>
        </HStack>
      </Box>
    </RouterLink>
  )
}

function ScenePanel({ scene }: { scene: ScenePublic }) {
  const navigate = useNavigate()
  const formattedDate = new Date(scene.created_at).toLocaleDateString(
    undefined,
    {
      month: "short",
      day: "numeric",
    }
  )

  const handleClick = () => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: scene.id },
    })
  }

  return (
    <Box
      position="relative"
      h="140px"
      bg="bg.muted"
      borderWidth="1px"
      borderColor="border"
      overflow="hidden"
      cursor="pointer"
      onClick={handleClick}
      transition="all 0.3s cubic-bezier(0.4, 0, 0.2, 1)"
      _hover={{
        transform: "scale(1.05)",
        borderColor: "fg.muted",
        boxShadow: "elevation.md",
      }}
      role="article"
      aria-label={`Scene from ${formattedDate}, ${scene.processed ? "processed" : "pending"}${scene.cloud_cover !== null && scene.cloud_cover !== undefined ? `, ${Math.round(scene.cloud_cover)}% cloud cover` : ""}`}
    >
      {scene.signed_url ? (
        <Image
          src={scene.signed_url}
          alt={`Scene ${scene.id}`}
          width="100%"
          height="100%"
          objectFit="cover"
          loading="lazy"
        />
      ) : (
        <Box h="100%" bg={scene.processed ? "secondary.subtle" : "bg.subtle"} />
      )}

      <Box layerStyle="overlay.scene">
        <Flex justify="space-between" align="center">
          <Text fontSize="xs" color="white" fontWeight="600">
            {formattedDate}
          </Text>
          {scene.cloud_cover !== null && scene.cloud_cover !== undefined && (
            <Text fontSize="xs" color="accent.fg" fontWeight="600">
              {Math.round(scene.cloud_cover)}% clouds
            </Text>
          )}
        </Flex>
      </Box>

      <Box position="absolute" top={2} right={2}>
        <Badge
          bg={scene.processed ? "success.bg" : "status.muted"}
          color="white"
          fontSize="xs"
          px={2}
          fontWeight="600"
        >
          {scene.processed ? "Processed" : "Pending"}
        </Badge>
      </Box>
    </Box>
  )
}

function EmptyPanel({
  icon: IconComponent,
  message,
  description,
}: {
  icon: React.ElementType
  message: string
  description: string
}) {
  return (
    <Flex
      direction="column"
      align="center"
      justify="center"
      py={8}
      px={4}
      textAlign="center"
      borderWidth="1px"
      borderColor="border"
      borderStyle="dashed"
      role="status"
      aria-label={`${message}: ${description}`}
    >
      <Icon
        as={IconComponent}
        fontSize="3xl"
        color="fg.muted"
        mb={3}
        aria-hidden="true"
      />
      <Text
        fontSize="sm"
        fontWeight="700"
        mb={1}
        fontFamily="heading"
        color="fg"
      >
        {message}
      </Text>
      <Text fontSize="xs" color="fg.subdued">
        {description}
      </Text>
    </Flex>
  )
}
