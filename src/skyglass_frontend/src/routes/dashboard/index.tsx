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
        includeSignedUrl: true,
      }),
    refetchInterval: 10 * 60 * 1000,
  })

  const { data: notificationsData } = useQuery({
    queryKey: ["notifications", "all", "with-relations"],
    queryFn: () =>
      NotificationsService.readAllNotificationsForUser({
        skip: 0,
        limit: 10000,
        includeRelations: true,
      }),
  })

  return (
    <Box
      minH="100vh"
      position="relative"
      pb={8}
      _before={{
        content: '""',
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        opacity: 0.4,
        pointerEvents: "none",
        bgGradient: {
          base: "radial-gradient(circle at 20% 20%, {colors.orbital.electric.500/8}, transparent 50%), radial-gradient(circle at 80% 80%, {colors.orbital.amber.500/6}, transparent 50%)",
          _dark:
            "radial-gradient(circle at 20% 20%, {colors.orbital.electric.500/12}, transparent 50%), radial-gradient(circle at 80% 80%, {colors.orbital.amber.500/8}, transparent 50%)",
        },
        zIndex: 0,
      }}
    >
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
            <Text
              fontSize="sm"
              fontWeight="600"
              color={{
                base: "orbital.electric.700",
                _dark: "orbital.electric.400",
              }}
              mb={2}
            >
              System Dashboard
            </Text>
            <Heading
              as="h1"
              size="3xl"
              fontWeight="700"
              letterSpacing="tight"
              mb={3}
            >
              Overview
            </Heading>
            <Flex gap={{ base: 4, md: 6 }} flexWrap="wrap" align="center">
              <Flex align="center" gap={2}>
                <Icon
                  as={FiActivity}
                  fontSize="lg"
                  color="orbital.electric.500"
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
                          color={{ base: "gray.500", _dark: "whiteAlpha.600" }}
                          fontWeight="400"
                        >
                          /{stats.total_monitorings}
                        </Text>
                      )}
                    </Text>
                    <Text
                      fontSize="sm"
                      color={{ base: "gray.600", _dark: "whiteAlpha.700" }}
                    >
                      Active Monitorings
                    </Text>
                  </>
                )}
              </Flex>

              <Box
                height="20px"
                width="1px"
                bg={{ base: "gray.300", _dark: "whiteAlpha.300" }}
                display={{ base: "none", md: "block" }}
              />

              <Flex align="center" gap={2}>
                <Icon
                  as={FiLayers}
                  fontSize="lg"
                  color="orbital.space.500"
                  aria-label="Scenes indicator"
                />
                {statsLoading ? (
                  <Skeleton height="20px" width="40px" />
                ) : (
                  <>
                    <Text fontSize="xl" fontWeight="700">
                      {stats?.total_scenes ?? 0}
                    </Text>
                    <Text
                      fontSize="sm"
                      color={{ base: "gray.600", _dark: "whiteAlpha.700" }}
                    >
                      Scenes
                    </Text>
                  </>
                )}
              </Flex>

              <Box
                height="20px"
                width="1px"
                bg={{ base: "gray.300", _dark: "whiteAlpha.300" }}
                display={{ base: "none", md: "block" }}
              />

              <Flex align="center" gap={2}>
                <Icon
                  as={FiAlertTriangle}
                  fontSize="lg"
                  color="orbital.amber.500"
                  aria-label="Alerts indicator"
                />
                {statsLoading || alertsLoading ? (
                  <Skeleton height="20px" width="40px" />
                ) : (
                  <>
                    <Text fontSize="xl" fontWeight="700">
                      {(() => {
                        const unreadCount = (recentAlerts?.data ?? []).filter(
                          (alert: InterpretationPublic) => {
                            const notification = notificationsData?.data?.find(
                              (n) => n.interpretation_id === alert.id
                            )
                            return (
                              !notification || notification.read_at === null
                            )
                          }
                        ).length
                        return unreadCount
                      })()}
                      <Text
                        as="span"
                        fontSize="sm"
                        color={{ base: "gray.500", _dark: "whiteAlpha.600" }}
                        fontWeight="400"
                      >
                        /{stats?.total_alerts ?? 0}
                      </Text>
                    </Text>
                    <Text
                      fontSize="sm"
                      color={{ base: "gray.600", _dark: "whiteAlpha.700" }}
                    >
                      Unread Alerts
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
                size="md"
                bg={{ base: "orbital.space.600", _dark: "orbital.space.600" }}
                color="white"
                _hover={{
                  bg: { base: "orbital.space.700", _dark: "orbital.space.700" },
                }}
                fontWeight="600"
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
                <Text
                  fontSize="sm"
                  fontWeight="600"
                  color={{
                    base: "orbital.amber.800",
                    _dark: "orbital.amber.400",
                  }}
                >
                  Alerts
                </Text>
                <Heading size="lg" fontWeight="700" fontFamily="heading" mt={1}>
                  Unread Notifications
                </Heading>
              </Box>
              <RouterLink to="/dashboard/alerts/" search={{ page: 1 }}>
                <Button
                  size="sm"
                  variant="ghost"
                  color={{
                    base: "orbital.amber.800",
                    _dark: "orbital.amber.300",
                  }}
                  fontFamily="heading"
                  aria-label="View all alerts"
                >
                  View All
                </Button>
              </RouterLink>
            </Flex>

            <VStack gap={3} align="stretch">
              {alertsLoading
                ? [1, 2, 3].map((i) => <Skeleton key={i} height="90px" />)
                : (() => {
                    const unreadAlerts = (recentAlerts?.data ?? []).filter(
                      (alert: InterpretationPublic) => {
                        const notification = notificationsData?.data?.find(
                          (n) => n.interpretation_id === alert.id
                        )
                        return !notification || notification.read_at === null
                      }
                    )

                    return unreadAlerts.length > 0 ? (
                      unreadAlerts.map((alert: InterpretationPublic) => {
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
                      })
                    ) : (
                      <EmptyPanel
                        icon={FiAlertTriangle}
                        message="No unread alerts"
                        description="All clear in monitored areas"
                      />
                    )
                  })()}
            </VStack>
          </Box>

          <Box>
            <Box mb={4}>
              <Text
                fontSize="sm"
                fontWeight="600"
                color={{
                  base: "orbital.electric.700",
                  _dark: "orbital.electric.400",
                }}
              >
                Currently active
              </Text>
              <Heading size="lg" fontWeight="700" fontFamily="heading" mt={1}>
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
          <Box mb={4}>
            <Text
              fontSize="sm"
              fontWeight="600"
              color={{ base: "orbital.space.700", _dark: "orbital.space.400" }}
            >
              Newest imagery
            </Text>
            <Heading size="lg" fontWeight="700" fontFamily="heading" mt={1}>
              Recent Scenes
            </Heading>
          </Box>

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
          ) : recentScenes?.data && recentScenes.data.length > 0 ? (
            <Grid
              templateColumns={{
                base: "repeat(2, 1fr)",
                md: "repeat(3, 1fr)",
                lg: "repeat(6, 1fr)",
              }}
              gap={3}
            >
              {recentScenes.data.map((scene: ScenePublic) => (
                <ScenePanel key={scene.id} scene={scene} />
              ))}
            </Grid>
          ) : (
            <EmptyPanel
              icon={FiLayers}
              message="No scenes processed"
              description="Scenes will appear as they are captured"
            />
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
      p={4}
      bg={{
        base: "orbital.amber.50",
        _dark: "orbital.amber.950",
      }}
      borderLeftWidth="4px"
      borderColor={{ base: "orbital.amber.500", _dark: "orbital.amber.400" }}
      transition="all 0.3s cubic-bezier(0.4, 0, 0.2, 1)"
      cursor="pointer"
      onClick={handleClick}
      _hover={{
        bg: {
          base: "orbital.amber.100",
          _dark: "orbital.amber.900",
        },
        transform: "translateX(6px)",
        boxShadow: {
          base: "0 4px 12px {colors.orbital.amber.500/20}",
          _dark: "0 4px 12px {colors.orbital.amber.500/15}",
        },
      }}
      role="article"
      aria-label={`Alert: ${alert.interpretation_text}`}
    >
      <Flex justify="space-between" align="flex-start" mb={2}>
        <HStack gap={2}>
          <Icon
            as={FiAlertTriangle}
            color="orbital.amber.500"
            aria-hidden="true"
          />
          <Badge bg="orbital.amber.500" color="gray.950" fontSize="xs" px={2}>
            Alert
          </Badge>
          {alert.confidence && (
            <Text
              fontSize="xs"
              color={{ base: "gray.600", _dark: "whiteAlpha.800" }}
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
      <Text
        fontSize="sm"
        color={{ base: "gray.700", _dark: "whiteAlpha.900" }}
        mb={2}
        lineClamp={2}
      >
        {alert.interpretation_text}
      </Text>
      <Text fontSize="xs" color={{ base: "gray.500", _dark: "whiteAlpha.700" }}>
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
        bg="bg"
        borderWidth="1px"
        borderColor="border"
        transition="all 0.3s cubic-bezier(0.4, 0, 0.2, 1)"
        cursor="pointer"
        _hover={{
          bg: "bg.subtle",
          transform: "translateX(6px)",
          boxShadow: {
            base: "0 4px 12px {colors.orbital.space.500/15}",
            _dark: "0 4px 12px {colors.orbital.electric.500/20}",
          },
        }}
        role="article"
        aria-label={`Monitoring: ${monitoring.name}, ${monitoring.scene_count} scenes, ${monitoring.alert_count} alerts`}
      >
        <Flex justify="space-between" align="center" mb={2}>
          <Text
            fontWeight="700"
            fontSize="sm"
            fontFamily="heading"
            color={{ base: "gray.900", _dark: "white" }}
          >
            {monitoring.name}
          </Text>
          <Badge
            bg="green.700"
            color="white"
            fontSize="xs"
            px={2}
            fontWeight="600"
          >
            Active
          </Badge>
        </Flex>
        <HStack
          fontSize="xs"
          color={{ base: "gray.600", _dark: "whiteAlpha.600" }}
          gap={4}
        >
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
        boxShadow: {
          base: "0 8px 16px {colors.orbital.space.500/20}",
          _dark: "0 8px 16px {colors.orbital.electric.500/15}",
        },
      }}
      role="article"
      aria-label={`Scene from ${formattedDate}, ${scene.processed ? "processed" : "pending"}${scene.cloud_cover !== null && scene.cloud_cover !== undefined ? `, ${Math.round(scene.cloud_cover)}% cloud cover` : ""}`}
    >
      {scene.signed_url ? (
        <Image
          src={scene.signed_url}
          alt={`Scene ${scene.image_id}`}
          width="100%"
          height="100%"
          objectFit="cover"
          loading="lazy"
        />
      ) : (
        <Box
          h="100%"
          bg={
            scene.processed
              ? { base: "orbital.space.100", _dark: "orbital.space.950" }
              : "bg.subtle"
          }
        />
      )}

      <Box
        position="absolute"
        bottom={0}
        left={0}
        right={0}
        p={2}
        bg="blackAlpha.700"
        css={{
          backdropFilter: "blur(4px)",
        }}
      >
        <Flex justify="space-between" align="center">
          <Text fontSize="xs" color="white" fontWeight="600">
            {formattedDate}
          </Text>
          {scene.cloud_cover !== null && scene.cloud_cover !== undefined && (
            <Text fontSize="xs" color="orbital.electric.500" fontWeight="600">
              {Math.round(scene.cloud_cover)}% clouds
            </Text>
          )}
        </Flex>
      </Box>

      <Box position="absolute" top={2} right={2}>
        <Badge
          bg={scene.processed ? "green.700" : "gray.600"}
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
        color={{ base: "gray.400", _dark: "whiteAlpha.400" }}
        mb={3}
        aria-hidden="true"
      />
      <Text
        fontSize="sm"
        fontWeight="700"
        mb={1}
        fontFamily="heading"
        color={{ base: "gray.700", _dark: "whiteAlpha.800" }}
      >
        {message}
      </Text>
      <Text fontSize="xs" color={{ base: "gray.500", _dark: "whiteAlpha.600" }}>
        {description}
      </Text>
    </Flex>
  )
}
