import {
  Badge,
  Box,
  Button,
  Container,
  EmptyState,
  Flex,
  Heading,
  HStack,
  Image,
  Input,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { useEffect, useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp, FiImage, FiSearch } from "react-icons/fi"
import { z } from "zod"

import type {
  NotificationPublicWithRelations_Output,
  ScenePublicWithRelations_Output,
} from "@/client"
import {
  MonitoringsService,
  NotificationsService,
  ScenesService,
} from "@/client"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination"
import { TableContainer } from "@/components/ui/table-container"
import useCustomToast from "@/hooks/useCustomToast"
import { useDebounce } from "@/hooks/useDebounce"
import { pushToNavStack } from "@/utils"

const alertsSearchSchema = z.object({
  page: z.number().catch(1),
  search: z.string().optional(),
  satellite: z.string().optional(),
  monitoring: z.string().optional(),
  readStatus: z.enum(["all", "unread", "read"]).optional(),
  notificationType: z.enum(["all", "alert", "image"]).optional(),
  sortBy: z
    .enum([
      "acquisition_time",
      "cloud_cover",
      "created",
      "aoi_name",
      "monitoring_name",
    ])
    .optional(),
  sortOrder: z.enum(["asc", "desc"]).optional(),
})

const PER_PAGE = 20

export const Route = createFileRoute("/dashboard/alerts/")({
  component: Alerts,
  validateSearch: (search) => alertsSearchSchema.parse(search),
})

function Alerts() {
  const navigate = useNavigate({ from: Route.fullPath })
  const search = Route.useSearch()
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const searchQuery = search.search ?? ""
  const satelliteFilter = search.satellite ?? "all"
  const monitoringFilter = search.monitoring ?? "all"
  const readStatusFilter = search.readStatus ?? "all"
  const notificationTypeFilter = search.notificationType ?? "all"
  const sortBy = search.sortBy ?? "created"
  const sortOrder = search.sortOrder ?? "desc"
  const page = search.page

  // Local state for immediate input updates
  const [localSearchQuery, setLocalSearchQuery] = useState(searchQuery)
  const debouncedSearchQuery = useDebounce(localSearchQuery, 300)

  // Sync debounced value to URL params
  useEffect(() => {
    if (debouncedSearchQuery !== searchQuery) {
      navigate({
        search: (prev) => ({
          ...prev,
          search: debouncedSearchQuery || undefined,
        }),
      })
    }
  }, [debouncedSearchQuery, searchQuery, navigate])

  // Sync URL changes back to local state (e.g., browser back button)
  useEffect(() => {
    setLocalSearchQuery(searchQuery)
  }, [searchQuery])

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const setPage = (page: number) => updateFilters({ page })

  const { data: scenesData, isLoading } = useQuery({
    queryKey: ["scenes", "all", "with-relations", "with-signed-url", "alerts"],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        limit: 1000,
        includeRelations: true,
        includeSignedUrl: true,
      }),
  })

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings", "all"],
    queryFn: () =>
      MonitoringsService.readMonitorings({
        skip: 0,
        limit: 1000,
      }),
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

  const allScenes = (scenesData?.data ??
    []) as ScenePublicWithRelations_Output[]
  const monitorings = monitoringsData?.data ?? []
  const notifications = notificationsData?.data ?? []

  // Create a map of monitoring_id -> monitoring name
  const monitoringNameMap = useMemo(() => {
    const map = new Map<string, string>()
    monitorings.forEach((monitoring) => {
      map.set(monitoring.id, monitoring.name)
    })
    return map
  }, [monitorings])

  // Create a map of (interpretation_id or scene_id) -> notification read status
  const notificationReadMap = useMemo(() => {
    const map = new Map<string, boolean>()
    notifications.forEach((notification) => {
      const isRead = notification.read_at !== null
      if (notification.interpretation_id) {
        map.set(`interp:${notification.interpretation_id}`, isRead)
      } else if (notification.scene_id) {
        map.set(`scene:${notification.scene_id}`, isRead)
      }
    })
    return map
  }, [notifications])

  // Create a map of interpretation_id -> notification_id
  const interpretationToNotificationMap = useMemo(() => {
    const map = new Map<string, string>()
    notifications.forEach((notification) => {
      if (notification.interpretation_id) {
        map.set(notification.interpretation_id, notification.id)
      }
    })
    return map
  }, [notifications])

  // Create a map of scene_id -> notification for image-only notifications
  const imageNotificationBySceneMap = useMemo(() => {
    const map = new Map<string, NotificationPublicWithRelations_Output>()
    notifications.forEach((notification) => {
      if (!notification.interpretation_id && notification.scene_id) {
        map.set(notification.scene_id, notification)
      }
    })
    return map
  }, [notifications])

  // Filter for scenes with alert-triggered interpretations OR image-only notifications
  const alertScenes = useMemo(() => {
    const aiAlerts = allScenes.filter(
      (scene) => scene.interpretation?.alert_triggered === true
    )
    const imageAlerts = allScenes.filter(
      (scene) =>
        imageNotificationBySceneMap.has(scene.id) &&
        scene.interpretation?.alert_triggered !== true
    )
    return [...aiAlerts, ...imageAlerts]
  }, [allScenes, imageNotificationBySceneMap])

  // Get unique satellites for filter dropdown
  const uniqueSatellites = useMemo(() => {
    const satellites = new Set(
      alertScenes
        .map((scene) => scene.satellite_platform)
        .filter((platform): platform is string => !!platform)
    )
    return Array.from(satellites).sort()
  }, [alertScenes])

  // Get unique monitorings for filter dropdown
  const uniqueMonitorings = useMemo(() => {
    const monitoringIds = new Set(
      alertScenes
        .map((scene) => scene.monitoring_aoi?.monitoring_id)
        .filter((id): id is string => !!id)
    )
    return Array.from(monitoringIds)
      .map((id) => ({
        id,
        name: monitoringNameMap.get(id) || "Unknown",
      }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [alertScenes, monitoringNameMap])

  const filteredAndSortedScenes = useMemo(() => {
    let filtered = alertScenes

    // Filter by search query (AOI name or monitoring name)
    if (searchQuery) {
      filtered = filtered.filter((scene) => {
        const query = searchQuery.toLowerCase()
        const aoiName = scene.monitoring_aoi?.name?.toLowerCase() || ""
        const monitoringId = scene.monitoring_aoi?.monitoring_id
        const monitoringName =
          monitoringId && monitoringNameMap.get(monitoringId)
            ? monitoringNameMap.get(monitoringId)!.toLowerCase()
            : "Unknown"
        return aoiName.includes(query) || monitoringName.includes(query)
      })
    }

    // Filter by monitoring
    if (monitoringFilter !== "all") {
      filtered = filtered.filter(
        (scene) => scene.monitoring_aoi?.monitoring_id === monitoringFilter
      )
    }

    // Filter by satellite
    if (satelliteFilter !== "all") {
      filtered = filtered.filter(
        (scene) => scene.satellite_platform === satelliteFilter
      )
    }

    // Filter by read status
    if (readStatusFilter !== "all") {
      filtered = filtered.filter((scene) => {
        const interpretationId = scene.interpretation?.id
        let isRead: boolean
        if (interpretationId) {
          isRead =
            notificationReadMap.get(`interp:${interpretationId}`) ?? false
        } else {
          isRead = notificationReadMap.get(`scene:${scene.id}`) ?? false
        }
        return readStatusFilter === "read" ? isRead : !isRead
      })
    }

    // Filter by notification type
    if (notificationTypeFilter !== "all") {
      filtered = filtered.filter((scene) => {
        const isAiAlert = scene.interpretation?.alert_triggered === true
        return notificationTypeFilter === "alert" ? isAiAlert : !isAiAlert
      })
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "acquisition_time") {
        const dateA = new Date(a.acquisition_datetime || a.created_at).getTime()
        const dateB = new Date(b.acquisition_datetime || b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      if (sortBy === "cloud_cover") {
        const cloudA = a.cloud_cover ?? 0
        const cloudB = b.cloud_cover ?? 0
        return sortOrder === "asc" ? cloudA - cloudB : cloudB - cloudA
      }
      if (sortBy === "created") {
        const dateA = new Date(a.created_at).getTime()
        const dateB = new Date(b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      if (sortBy === "aoi_name") {
        const aoiA = a.monitoring_aoi?.name || ""
        const aoiB = b.monitoring_aoi?.name || ""
        return sortOrder === "asc"
          ? aoiA.localeCompare(aoiB)
          : aoiB.localeCompare(aoiA)
      }
      if (sortBy === "monitoring_name") {
        const monitoringIdA = a.monitoring_aoi?.monitoring_id
        const monitoringIdB = b.monitoring_aoi?.monitoring_id
        const monitoringNameA =
          monitoringIdA && monitoringNameMap.get(monitoringIdA)
            ? monitoringNameMap.get(monitoringIdA)!
            : ""
        const monitoringNameB =
          monitoringIdB && monitoringNameMap.get(monitoringIdB)
            ? monitoringNameMap.get(monitoringIdB)!
            : ""
        return sortOrder === "asc"
          ? monitoringNameA.localeCompare(monitoringNameB)
          : monitoringNameB.localeCompare(monitoringNameA)
      }
      return 0
    })

    return sorted
  }, [
    alertScenes,
    searchQuery,
    monitoringFilter,
    satelliteFilter,
    readStatusFilter,
    notificationTypeFilter,
    sortBy,
    sortOrder,
    monitoringNameMap,
    notificationReadMap,
  ])

  // Paginate filtered results
  const paginatedScenes = useMemo(() => {
    const startIndex = (page - 1) * PER_PAGE
    return filteredAndSortedScenes.slice(startIndex, startIndex + PER_PAGE)
  }, [filteredAndSortedScenes, page])

  const scenes = paginatedScenes
  const count = filteredAndSortedScenes.length

  const [selectedImage, setSelectedImage] = useState<{
    url: string
    sceneId: string
    date: string
  } | null>(null)

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const handleRowClick = (sceneId: string) => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
    })
  }

  const handleMonitoringClick = (e: React.MouseEvent, monitoringId: string) => {
    e.stopPropagation()
    pushToNavStack()
    navigate({
      to: "/dashboard/monitorings/$id",
      params: { id: monitoringId },
      search: { tab: "overview" },
    })
  }

  const handleSort = (
    column:
      | "acquisition_time"
      | "cloud_cover"
      | "created"
      | "aoi_name"
      | "monitoring_name"
  ) => {
    if (sortBy === column) {
      updateFilters({ sortOrder: sortOrder === "asc" ? "desc" : "asc" })
    } else {
      updateFilters({ sortBy: column, sortOrder: "desc" })
    }
  }

  const getSortIcon = (
    column:
      | "acquisition_time"
      | "cloud_cover"
      | "created"
      | "aoi_name"
      | "monitoring_name"
  ) => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  // Mutation for marking individual notification as read
  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
      queryClient.invalidateQueries({
        queryKey: ["scenes"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as read")
    },
  })

  // Mutation for marking individual notification as unread
  const markAsUnreadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsUnread({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as unread")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
      queryClient.invalidateQueries({
        queryKey: ["scenes"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  // Mutation for marking all notifications as read
  const markAllAsReadMutation = useMutation({
    mutationFn: () => NotificationsService.markAllNotificationsAsRead(),
    onSuccess: () => {
      showSuccessToast("All alerts marked as read")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
      queryClient.invalidateQueries({
        queryKey: ["scenes"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark all alerts as read")
    },
  })

  const handleMarkAsRead = (e: React.MouseEvent, notificationId: string) => {
    e.stopPropagation()
    markAsReadMutation.mutate(notificationId)
  }

  const handleMarkAsUnread = (e: React.MouseEvent, notificationId: string) => {
    e.stopPropagation()
    markAsUnreadMutation.mutate(notificationId)
  }

  const handleMarkAllAsRead = () => {
    markAllAsReadMutation.mutate()
  }

  // Count unread alerts
  const unreadCount = useMemo(() => {
    return alertScenes.filter((scene) => {
      const interpretationId = scene.interpretation?.id
      let isRead: boolean
      if (interpretationId) {
        isRead = notificationReadMap.get(`interp:${interpretationId}`) ?? false
      } else {
        isRead = notificationReadMap.get(`scene:${scene.id}`) ?? false
      }
      return !isRead
    }).length
  }, [alertScenes, notificationReadMap])

  if (isLoading) {
    return (
      <Container maxW="full">
        <Heading
          as="h1"
          size="lg"
          textAlign={{ base: "center", md: "left" }}
          py={2}
        >
          Alerts
        </Heading>
        <VStack align="stretch" gap={4}>
          {[...Array(5)].map((_, i) => (
            <Skeleton key={i} height="100px" />
          ))}
        </VStack>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={2}
      >
        Alerts
      </Heading>

      <VStack align="stretch" gap={4}>
        {unreadCount > 0 && (
          <HStack justify="flex-end" align="center" flexWrap="wrap" gap={2}>
            <Button
              variant={"accent" as any}
              size="sm"
              onClick={handleMarkAllAsRead}
              disabled={markAllAsReadMutation.isPending}
            >
              Mark All as Read ({unreadCount})
            </Button>
          </HStack>
        )}

        <HStack gap={2} flexWrap="wrap">
          <Input
            placeholder="Search by AOI or monitoring..."
            value={localSearchQuery}
            onChange={(e) => setLocalSearchQuery(e.target.value)}
            maxW="250px"
            size="sm"
          />
          <select
            aria-label="Filter by monitoring"
            value={monitoringFilter}
            onChange={(e) =>
              updateFilters({
                monitoring:
                  e.target.value !== "all" ? e.target.value : undefined,
              })
            }
            style={{
              maxWidth: "200px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Monitorings</option>
            {uniqueMonitorings.map((monitoring) => (
              <option key={monitoring.id} value={monitoring.id}>
                {monitoring.name}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by satellite"
            value={satelliteFilter}
            onChange={(e) =>
              updateFilters({
                satellite:
                  e.target.value !== "all" ? e.target.value : undefined,
              })
            }
            style={{
              maxWidth: "180px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Satellites</option>
            {uniqueSatellites.map((satellite) => (
              <option key={satellite} value={satellite}>
                {satellite}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by read status"
            value={readStatusFilter}
            onChange={(e) =>
              updateFilters({
                readStatus:
                  e.target.value !== "all"
                    ? (e.target.value as "unread" | "read")
                    : undefined,
              })
            }
            style={{
              maxWidth: "180px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Status</option>
            <option value="unread">Unread</option>
            <option value="read">Read</option>
          </select>
          <select
            aria-label="Filter by notification type"
            value={notificationTypeFilter}
            onChange={(e) =>
              updateFilters({
                notificationType:
                  e.target.value !== "all"
                    ? (e.target.value as "alert" | "image")
                    : undefined,
              })
            }
            style={{
              maxWidth: "180px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Types</option>
            <option value="alert">AI Alerts</option>
            <option value="image">New Images</option>
          </select>
        </HStack>

        {alertScenes.length === 0 ? (
          <EmptyState.Root>
            <EmptyState.Content>
              <EmptyState.Indicator>
                <FiSearch />
              </EmptyState.Indicator>
              <VStack textAlign="center">
                <EmptyState.Title>No notifications found</EmptyState.Title>
                <EmptyState.Description>
                  You don't have any notifications yet. Notifications are
                  created when new satellite images arrive or when AI
                  interpretations detect events in your monitoring areas.
                </EmptyState.Description>
              </VStack>
            </EmptyState.Content>
          </EmptyState.Root>
        ) : scenes.length === 0 ? (
          <EmptyState.Root>
            <EmptyState.Content>
              <EmptyState.Indicator>
                <FiSearch />
              </EmptyState.Indicator>
              <VStack textAlign="center">
                <EmptyState.Title>
                  No alerts match the current filters
                </EmptyState.Title>
                <EmptyState.Description>
                  Try adjusting your filters to see more results
                </EmptyState.Description>
              </VStack>
            </EmptyState.Content>
          </EmptyState.Root>
        ) : (
          <TableContainer>
            <Table.Root size="sm">
              <Table.Header>
                <Table.Row>
                  <Table.ColumnHeader>Preview</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("monitoring_name")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Monitoring</Text>
                      {getSortIcon("monitoring_name")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("aoi_name")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>AOI</Text>
                      {getSortIcon("aoi_name")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("acquisition_time")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Acquisition Time</Text>
                      {getSortIcon("acquisition_time")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Satellite</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("cloud_cover")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Cloud Cover</Text>
                      {getSortIcon("cloud_cover")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("created")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Alert Time</Text>
                      {getSortIcon("created")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Status</Table.ColumnHeader>
                  <Table.ColumnHeader>Actions</Table.ColumnHeader>
                </Table.Row>
              </Table.Header>
              <Table.Body>
                {scenes.map((scene) => {
                  const interpretationId = scene.interpretation?.id
                  const isAiAlert =
                    scene.interpretation?.alert_triggered === true
                  const imageNotification = imageNotificationBySceneMap.get(
                    scene.id
                  )

                  // Get notification ID from either interpretation or image notification
                  const notificationId = interpretationId
                    ? interpretationToNotificationMap.get(interpretationId)
                    : imageNotification?.id

                  // Get read status using prefixed keys
                  const isRead = interpretationId
                    ? (notificationReadMap.get(`interp:${interpretationId}`) ??
                      false)
                    : (notificationReadMap.get(`scene:${scene.id}`) ?? false)

                  // Get notification time (interpretation created_at for AI alerts, notification created_at for image alerts)
                  const notificationTime = isAiAlert
                    ? scene.interpretation?.created_at
                    : imageNotification?.created_at

                  return (
                    <Table.Row
                      key={scene.id}
                      cursor="pointer"
                      _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
                      onClick={() => handleRowClick(scene.id)}
                    >
                      <Table.Cell>
                        <Box
                          width="100px"
                          height="100px"
                          cursor={scene.signed_url ? "pointer" : "default"}
                          onClick={(e) => {
                            e.stopPropagation()
                            scene.signed_url &&
                              setSelectedImage({
                                url: scene.signed_url,
                                sceneId: scene.id,
                                date:
                                  scene.acquisition_datetime ||
                                  scene.created_at,
                              })
                          }}
                          _hover={scene.signed_url ? { opacity: 0.8 } : {}}
                          transition="opacity 0.2s"
                        >
                          {scene.signed_url ? (
                            <Image
                              src={scene.signed_url}
                              alt={`Scene ${scene.acquisition_datetime || scene.created_at}`}
                              width="100%"
                              height="100%"
                              objectFit="cover"
                              borderRadius="md"
                              loading="lazy"
                            />
                          ) : (
                            <Box
                              width="100%"
                              height="100%"
                              bg="gray.100"
                              _dark={{ bg: "gray.700" }}
                              borderRadius="md"
                              display="flex"
                              alignItems="center"
                              justifyContent="center"
                            >
                              <FiImage size={24} />
                            </Box>
                          )}
                        </Box>
                      </Table.Cell>
                      <Table.Cell>
                        {scene.monitoring_aoi?.monitoring_id ? (
                          <Text
                            fontSize="sm"
                            fontWeight="medium"
                            color="accent.text"
                            _hover={{ textDecoration: "underline" }}
                            onClick={(e) =>
                              handleMonitoringClick(
                                e,
                                scene.monitoring_aoi!.monitoring_id
                              )
                            }
                          >
                            {monitoringNameMap.get(
                              scene.monitoring_aoi.monitoring_id
                            ) || "View Monitoring"}
                          </Text>
                        ) : (
                          <Text fontSize="sm" color="gray.500">
                            N/A
                          </Text>
                        )}
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {scene.monitoring_aoi?.name || "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {scene.acquisition_datetime
                            ? formatDate(scene.acquisition_datetime)
                            : "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {scene.satellite_platform || "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        {scene.cloud_cover !== null &&
                        scene.cloud_cover !== undefined ? (
                          <Text fontSize="sm">
                            {Math.round(scene.cloud_cover)}%
                          </Text>
                        ) : (
                          <Text fontSize="sm" color="gray.500">
                            N/A
                          </Text>
                        )}
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {notificationTime
                            ? formatDate(notificationTime)
                            : "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <HStack gap={1}>
                          <Badge
                            bg={isAiAlert ? "alert" : "success.bg"}
                            color={isAiAlert ? "gray.950" : "white"}
                            fontSize="xs"
                            px={2}
                          >
                            {isAiAlert ? "Alert" : "New Image"}
                          </Badge>
                          {notificationId && (
                            <Badge
                              bg={isRead ? "success.bg" : "status.muted"}
                              color="white"
                              fontSize="xs"
                              px={2}
                              fontWeight="600"
                            >
                              {isRead ? "Read" : "Unread"}
                            </Badge>
                          )}
                        </HStack>
                      </Table.Cell>
                      <Table.Cell>
                        {notificationId && !isRead && (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) => handleMarkAsRead(e, notificationId)}
                            disabled={markAsReadMutation.isPending}
                          >
                            Mark as read
                          </Button>
                        )}
                        {notificationId && isRead && (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) =>
                              handleMarkAsUnread(e, notificationId)
                            }
                            disabled={markAsUnreadMutation.isPending}
                          >
                            Mark as unread
                          </Button>
                        )}
                      </Table.Cell>
                    </Table.Row>
                  )
                })}
              </Table.Body>
            </Table.Root>
          </TableContainer>
        )}

        {count > 0 && (
          <Flex
            justify="space-between"
            align="center"
            flexWrap="wrap"
            gap={2}
            mt={4}
          >
            <Text fontSize="sm" color="gray.500">
              Showing {scenes.length} of {count}{" "}
              {count === 1 ? "alert" : "alerts"}
            </Text>
            {count > PER_PAGE && (
              <PaginationRoot
                count={count}
                pageSize={PER_PAGE}
                page={page}
                onPageChange={({ page }) => setPage(page)}
              >
                <Flex>
                  <PaginationPrevTrigger />
                  <PaginationItems />
                  <PaginationNextTrigger />
                </Flex>
              </PaginationRoot>
            )}
          </Flex>
        )}

        <DialogRoot
          open={selectedImage !== null}
          onOpenChange={(e: { open: boolean }) =>
            !e.open && setSelectedImage(null)
          }
          size="xl"
        >
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Scene Image</DialogTitle>
            </DialogHeader>
            <DialogBody>
              {selectedImage && (
                <Image
                  src={selectedImage.url}
                  alt={`Satellite scene ${selectedImage.sceneId} captured on ${new Date(selectedImage.date).toLocaleDateString()}`}
                  width="100%"
                  height="auto"
                  maxHeight="80vh"
                  objectFit="contain"
                />
              )}
            </DialogBody>
            <DialogCloseTrigger />
          </DialogContent>
        </DialogRoot>
      </VStack>
    </Container>
  )
}
