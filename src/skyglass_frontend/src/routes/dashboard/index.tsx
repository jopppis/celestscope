import {
  Badge,
  Box,
  Button,
  Card,
  Container,
  Flex,
  Grid,
  Heading,
  HStack,
  Icon,
  Image,
  SimpleGrid,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, Link as RouterLink } from "@tanstack/react-router"
import {
  FiActivity,
  FiAlertTriangle,
  FiBell,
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
import useAuth from "@/hooks/useAuth"
import useCustomToast from "@/hooks/useCustomToast"

export const Route = createFileRoute("/dashboard/")({
  component: Dashboard,
})

function Dashboard() {
  const { user: currentUser } = useAuth()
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
      _before={{
        content: '""',
        position: "absolute",
        top: 0,
        left: 0,
        right: 0,
        height: "400px",
        bgGradient: {
          base: "linear(to-br, blue.900, purple.900, teal.900)",
          _dark: "linear(to-br, blue.950, purple.950, teal.950)",
        },
        opacity: 0.4,
        zIndex: -1,
        filter: "blur(80px)",
      }}
    >
      <Container maxW="full">
        <VStack align="stretch" gap={4}>
          <Box>
            <Heading
              size="2xl"
              fontWeight="700"
              letterSpacing="tight"
              bgGradient="linear(to-r, blue.400, teal.300)"
              mb={2}
            >
              Mission Control
            </Heading>
            <Text fontSize="lg" color="gray.500" fontFamily="mono">
              Welcome back, {currentUser?.full_name || currentUser?.email}
            </Text>
          </Box>

          <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap={6}>
            <StatCard
              label="Active Monitorings"
              value={stats?.active_monitorings}
              total={stats?.total_monitorings}
              icon={FiActivity}
              color="blue"
              isLoading={statsLoading}
            />
            <StatCard
              label="Scenes Processed"
              value={stats?.total_scenes}
              icon={FiLayers}
              color="teal"
              isLoading={statsLoading}
            />
            <StatCard
              label="Alerts Triggered"
              value={stats?.total_alerts}
              icon={FiAlertTriangle}
              color="orange"
              isLoading={statsLoading}
            />
            <StatCard
              label="Notifications"
              value={stats?.total_notifications}
              icon={FiBell}
              color="purple"
              isLoading={statsLoading}
            />
          </SimpleGrid>

          <Grid templateColumns={{ base: "1fr", lg: "2fr 1fr" }} gap={6}>
            <Card.Root
              bg={{ base: "white", _dark: "gray.800" }}
              borderWidth="1px"
              borderColor={{ base: "gray.200", _dark: "gray.700" }}
              shadow="lg"
              overflow="hidden"
              position="relative"
              _before={{
                content: '""',
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                height: "4px",
                bgGradient: "linear(to-r, orange.400, red.500)",
              }}
            >
              <Card.Body p={6}>
                <Flex justify="space-between" align="center" mb={4}>
                  <Heading size="lg" fontWeight="600">
                    Recent Unread Alerts
                  </Heading>
                  <RouterLink to="/dashboard/alerts/" search={{ page: 1 }}>
                    <Button variant="ghost" size="sm" colorPalette="orange">
                      View all
                    </Button>
                  </RouterLink>
                </Flex>
                {alertsLoading ? (
                  <VStack gap={3}>
                    {[1, 2, 3].map((i) => (
                      <Skeleton key={i} height="80px" width="100%" />
                    ))}
                  </VStack>
                ) : (
                  (() => {
                    const unreadAlerts = (recentAlerts?.data ?? []).filter(
                      (alert: InterpretationPublic) => {
                        const notification = notificationsData?.data?.find(
                          (n) => n.interpretation_id === alert.id
                        )
                        return !notification || notification.read_at === null
                      }
                    )

                    return unreadAlerts.length > 0 ? (
                      <VStack gap={3} align="stretch">
                        {unreadAlerts.map((alert: InterpretationPublic) => {
                          const notification = notificationsData?.data?.find(
                            (n) => n.interpretation_id === alert.id
                          )
                          return (
                            <AlertCard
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
                      </VStack>
                    ) : (
                      <EmptyState
                        icon={FiAlertTriangle}
                        message="No unread alerts"
                        description="Unread alerts will appear here when created by monitorings"
                      />
                    )
                  })()
                )}
              </Card.Body>
            </Card.Root>

            <Card.Root
              bg={{ base: "white", _dark: "gray.800" }}
              borderWidth="1px"
              borderColor={{ base: "gray.200", _dark: "gray.700" }}
              shadow="lg"
              overflow="hidden"
              position="relative"
              _before={{
                content: '""',
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                height: "4px",
                bgGradient: "linear(to-r, blue.400, teal.500)",
              }}
            >
              <Card.Body p={6}>
                <Heading size="lg" fontWeight="600" mb={4}>
                  Active Monitorings
                </Heading>
                {monitoringsLoading ? (
                  <VStack gap={3}>
                    {[1, 2, 3].map((i) => (
                      <Skeleton key={i} height="70px" width="100%" />
                    ))}
                  </VStack>
                ) : monitorings?.data && monitorings.data.length > 0 ? (
                  <VStack gap={3} align="stretch">
                    {monitorings.data
                      .filter((m: MonitoringSummary) => m.active)
                      .slice(0, 5)
                      .map((monitoring: MonitoringSummary) => (
                        <MonitoringCard
                          key={monitoring.id}
                          monitoring={monitoring}
                        />
                      ))}
                  </VStack>
                ) : (
                  <EmptyState
                    icon={FiEye}
                    message="No active monitorings"
                    description="Create your first monitoring to get started"
                  />
                )}
              </Card.Body>
            </Card.Root>
          </Grid>

          <Card.Root
            bg={{ base: "white", _dark: "gray.800" }}
            borderWidth="1px"
            borderColor={{ base: "gray.200", _dark: "gray.700" }}
            shadow="lg"
            overflow="hidden"
            position="relative"
            _before={{
              content: '""',
              position: "absolute",
              top: 0,
              left: 0,
              right: 0,
              height: "4px",
              bgGradient: "linear(to-r, teal.400, green.500)",
            }}
          >
            <Card.Body p={6}>
              <Heading size="lg" fontWeight="600" mb={4}>
                Recent Scenes
              </Heading>
              {scenesLoading ? (
                <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} gap={4}>
                  {[1, 2, 3, 4, 5, 6].map((i) => (
                    <Skeleton key={i} height="120px" />
                  ))}
                </SimpleGrid>
              ) : recentScenes?.data && recentScenes.data.length > 0 ? (
                <SimpleGrid columns={{ base: 1, md: 2, lg: 3 }} gap={4}>
                  {recentScenes.data.map((scene: ScenePublic) => (
                    <SceneCard key={scene.id} scene={scene} />
                  ))}
                </SimpleGrid>
              ) : (
                <EmptyState
                  icon={FiLayers}
                  message="No scenes yet"
                  description="Scenes will appear here as they are processed"
                />
              )}
            </Card.Body>
          </Card.Root>

          <Card.Root
            bg={{ base: "white", _dark: "gray.800" }}
            borderWidth="1px"
            borderColor={{ base: "gray.200", _dark: "gray.700" }}
            shadow="lg"
            p={6}
          >
            <Heading size="md" mb={4}>
              Quick Actions
            </Heading>
            <SimpleGrid columns={{ base: 1, sm: 2 }} gap={4}>
              <RouterLink
                to="/dashboard/map"
                search={{ createMonitoring: true }}
              >
                <Button size="lg" colorPalette="blue" w="full">
                  <FiPlus />
                  Create Monitoring
                </Button>
              </RouterLink>
              <RouterLink to="/dashboard/map">
                <Button
                  size="lg"
                  variant="outline"
                  colorPalette="teal"
                  w="full"
                >
                  <FiMap />
                  View Map
                </Button>
              </RouterLink>
            </SimpleGrid>
          </Card.Root>
        </VStack>
      </Container>
    </Box>
  )
}

interface StatCardProps {
  label: string
  value?: number
  total?: number
  icon: React.ElementType
  color: string
  isLoading: boolean
}

function StatCard({
  label,
  value,
  total,
  icon: IconComponent,
  color,
  isLoading,
}: StatCardProps) {
  return (
    <Card.Root
      bg={{ base: "white", _dark: "gray.800" }}
      borderWidth="1px"
      borderColor={{ base: "gray.200", _dark: "gray.700" }}
      shadow="md"
      transition="all 0.3s"
      _hover={{
        shadow: "xl",
        transform: "translateY(-2px)",
      }}
    >
      <Card.Body p={4}>
        <Flex justify="space-between" align="flex-start" mb={2}>
          <Box
            p={2}
            borderRadius="md"
            bg={`${color}.50`}
            _dark={{ bg: `${color}.900` }}
          >
            <Icon as={IconComponent} fontSize="xl" color={`${color}.500`} />
          </Box>
        </Flex>
        {isLoading ? (
          <Skeleton height="32px" width="60%" mb={1} />
        ) : (
          <Text fontSize="2xl" fontWeight="bold" fontFamily="mono" mb={0.5}>
            {value ?? 0}
            {total !== undefined && (
              <Text as="span" fontSize="lg" color="gray.500" ml={1}>
                / {total}
              </Text>
            )}
          </Text>
        )}
        <Text fontSize="xs" color="gray.500" fontWeight="500">
          {label}
        </Text>
      </Card.Body>
    </Card.Root>
  )
}

function AlertCard({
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

  return (
    <RouterLink
      to="/dashboard/scenes/$id"
      params={{ id: alert.scene_id }}
      search={{ returnTo: "/dashboard" }}
      style={{ textDecoration: "none" }}
    >
      <Box
        p={4}
        borderRadius="md"
        borderWidth="1px"
        borderColor={{ base: "orange.200", _dark: "orange.800" }}
        bg={{ base: "orange.50", _dark: "orange.950" }}
        transition="all 0.2s"
        cursor="pointer"
        _hover={{
          shadow: "md",
          borderColor: { base: "orange.300", _dark: "orange.700" },
        }}
      >
        <Flex justify="space-between" align="flex-start" mb={2}>
          <HStack>
            <Icon as={FiAlertTriangle} color="orange.500" />
            <Badge colorPalette="orange">Alert</Badge>
            {alert.confidence && (
              <Badge colorPalette="gray">
                {Math.round(alert.confidence * 100)}% confidence
              </Badge>
            )}
            {notificationId && (
              <Badge
                colorPalette={isRead ? "green" : "gray"}
                variant={isRead ? "subtle" : "outline"}
              >
                {isRead ? "Read" : "Unread"}
              </Badge>
            )}
          </HStack>
          <HStack gap={2}>
            {notificationId && !isRead && (
              <Button
                size="xs"
                variant="ghost"
                onClick={handleMarkAsRead}
                disabled={markAsReadMutation.isPending}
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
              >
                Mark as unread
              </Button>
            )}
            <Text fontSize="xs" color="gray.500" fontFamily="mono">
              {formattedDate}
            </Text>
          </HStack>
        </Flex>
        <Text fontSize="sm" color="gray.700" _dark={{ color: "gray.300" }}>
          {alert.interpretation_text.slice(0, 150)}
          {alert.interpretation_text.length > 150 ? "..." : ""}
        </Text>
      </Box>
    </RouterLink>
  )
}

function MonitoringCard({ monitoring }: { monitoring: MonitoringSummary }) {
  return (
    <RouterLink
      to="/dashboard/monitorings/$id"
      params={{ id: monitoring.id }}
      search={{ tab: "overview" }}
      style={{ textDecoration: "none" }}
    >
      <Box
        p={4}
        borderRadius="md"
        borderWidth="1px"
        borderColor={{ base: "gray.200", _dark: "gray.700" }}
        bg={{ base: "gray.50", _dark: "gray.900" }}
        transition="all 0.2s"
        cursor="pointer"
        _hover={{
          shadow: "md",
          borderColor: { base: "blue.300", _dark: "blue.700" },
        }}
      >
        <Flex justify="space-between" align="flex-start" mb={2}>
          <Text fontWeight="600" fontSize="sm">
            {monitoring.name}
          </Text>
          <Badge colorPalette="green" size="sm">
            Active
          </Badge>
        </Flex>
        <HStack fontSize="xs" color="gray.500" fontFamily="mono" gap={4}>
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

function SceneCard({ scene }: { scene: ScenePublic }) {
  const formattedDate = new Date(scene.created_at).toLocaleDateString(
    undefined,
    {
      month: "short",
      day: "numeric",
      year: "numeric",
    }
  )

  return (
    <RouterLink
      to="/dashboard/scenes/$id"
      params={{ id: scene.id }}
      search={{ returnTo: "/dashboard" }}
      style={{ textDecoration: "none" }}
    >
      <Card.Root
        borderWidth="1px"
        borderColor={{ base: "gray.200", _dark: "gray.700" }}
        bg={{ base: "gray.50", _dark: "gray.900" }}
        overflow="hidden"
        transition="all 0.2s"
        cursor="pointer"
        _hover={{
          shadow: "lg",
          transform: "scale(1.02)",
        }}
      >
        <Box h="100px" position="relative" overflow="hidden">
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
                  ? { base: "teal.100", _dark: "teal.900" }
                  : { base: "gray.300", _dark: "gray.700" }
              }
              _before={{
                content: '""',
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                bgGradient: "linear(to-br, transparent, blackAlpha.300)",
              }}
            />
          )}
          <Flex
            position="absolute"
            top={2}
            right={2}
            zIndex={1}
            gap={2}
            direction="column"
            align="flex-end"
          >
            <Badge colorPalette={scene.processed ? "green" : "gray"} size="sm">
              {scene.processed ? "Processed" : "Pending"}
            </Badge>
            {scene.cloud_cover !== null && scene.cloud_cover !== undefined && (
              <Badge colorPalette="blue" size="sm">
                {Math.round(scene.cloud_cover)}% cloud
              </Badge>
            )}
          </Flex>
        </Box>
        <Card.Body p={3}>
          <Text fontSize="xs" color="gray.500" fontFamily="mono" mb={1}>
            Scene ID: {scene.image_id.slice(0, 12)}...
          </Text>
          <Text fontSize="xs" color="gray.600" _dark={{ color: "gray.400" }}>
            {formattedDate}
          </Text>
        </Card.Body>
      </Card.Root>
    </RouterLink>
  )
}

function EmptyState({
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
      py={12}
      px={4}
      textAlign="center"
    >
      <Box
        p={4}
        borderRadius="full"
        bg={{ base: "gray.100", _dark: "gray.700" }}
        mb={4}
      >
        <Icon as={IconComponent} fontSize="3xl" color="gray.400" />
      </Box>
      <Text fontSize="lg" fontWeight="600" mb={2}>
        {message}
      </Text>
      <Text fontSize="sm" color="gray.500" maxW="sm">
        {description}
      </Text>
    </Flex>
  )
}
