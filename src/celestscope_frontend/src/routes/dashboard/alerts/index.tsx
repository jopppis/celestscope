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
import { createFileRoute, getRouteApi } from "@tanstack/react-router"
import { useEffect, useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp, FiImage, FiSearch } from "react-icons/fi"
import { z } from "zod"

import type { NotificationPublicWithRelations_Output } from "@/client"
import { NotificationsService, UsersService } from "@/client"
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

const routeApi = getRouteApi("/dashboard/alerts/")

function Alerts() {
  const navigate = routeApi.useNavigate()
  const search = routeApi.useSearch()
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

  const [localSearchQuery, setLocalSearchQuery] = useState(searchQuery)
  const debouncedSearchQuery = useDebounce(localSearchQuery, 300)

  useEffect(() => {
    if (debouncedSearchQuery !== searchQuery) {
      navigate({
        search: (prev) => ({
          ...prev,
          page: 1,
          search: debouncedSearchQuery || undefined,
        }),
      })
    }
  }, [debouncedSearchQuery, searchQuery, navigate])

  useEffect(() => {
    setLocalSearchQuery(searchQuery)
  }, [searchQuery])

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const setPage = (page: number) => updateFilters({ page })

  const { data: notificationsData, isLoading } = useQuery({
    queryKey: [
      "notifications",
      "alerts",
      page,
      searchQuery,
      monitoringFilter,
      satelliteFilter,
      readStatusFilter,
      notificationTypeFilter,
      sortBy,
      sortOrder,
    ],
    queryFn: () =>
      NotificationsService.readAllNotificationsForUser({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
        includeRelations: true,
        includeSignedUrl: true,
        search: searchQuery || null,
        monitoringId: monitoringFilter !== "all" ? monitoringFilter : null,
        satellitePlatform: satelliteFilter !== "all" ? satelliteFilter : null,
        read: readStatusFilter === "all" ? null : readStatusFilter === "read",
        isImageNotification:
          notificationTypeFilter === "all"
            ? null
            : notificationTypeFilter === "image",
        sortBy,
        sortOrder,
      }),
  })

  const { data: unreadCountData } = useQuery({
    queryKey: ["notifications", "alerts", "unread-count"],
    queryFn: () =>
      NotificationsService.readAllNotificationsForUser({
        limit: 1,
        read: false,
      }),
  })

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings", "summary"],
    queryFn: () => UsersService.getUserMonitoringsSummary(),
  })

  const { data: satellitePlatforms } = useQuery({
    queryKey: ["users", "satellite-platforms"],
    queryFn: () => UsersService.getSatellitePlatforms(),
    staleTime: 5 * 60 * 1000,
  })

  const alerts =
    (notificationsData?.data as NotificationPublicWithRelations_Output[]) ?? []
  const count = notificationsData?.count ?? 0
  const monitorings = monitoringsData?.data ?? []
  const unreadCount = unreadCountData?.count ?? 0

  const monitoringNameMap = useMemo(() => {
    const map = new Map<string, string>()
    monitorings.forEach((monitoring) => {
      map.set(monitoring.id, monitoring.name)
    })
    return map
  }, [monitorings])

  const uniqueMonitorings = useMemo(() => {
    return monitorings
      .map((monitoring) => ({
        id: monitoring.id,
        name: monitoring.name,
      }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [monitorings])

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

  const handleRowClick = (sceneId?: string) => {
    if (!sceneId) return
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
      updateFilters({
        page: 1,
        sortOrder: sortOrder === "asc" ? "desc" : "asc",
      })
    } else {
      updateFilters({ page: 1, sortBy: column, sortOrder: "desc" })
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

  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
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
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  const markAllAsReadMutation = useMutation({
    mutationFn: () => NotificationsService.markAllNotificationsAsRead(),
    onSuccess: () => {
      showSuccessToast("All alerts marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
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

  if (isLoading) {
    return (
      <Container maxW="full">
        <Heading
          as="h1"
          size="lg"
          textAlign={{ base: "center", md: "left" }}
          py={{ base: 1, md: 2 }}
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
        py={{ base: 1, md: 2 }}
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
                page: 1,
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
                page: 1,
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
            {(satellitePlatforms ?? []).map((satellite) => (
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
                page: 1,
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
                page: 1,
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

        {count === 0 ? (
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
                  Try adjusting your filters to see more results.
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
                {alerts.map((notification) => {
                  const scene = notification.scene
                  const monitoringId = scene?.monitoring_aoi?.monitoring_id
                  const isImageNotification =
                    notification.interpretation?.is_image_notification === true
                  const isRead = notification.read_at !== null
                  const fullResolutionUrl = scene?.signed_url || null
                  const previewUrl =
                    scene?.signed_thumbnail_url || fullResolutionUrl
                  const sceneDate =
                    scene?.acquisition_datetime || scene?.created_at || null

                  return (
                    <Table.Row
                      key={notification.id}
                      cursor={scene?.id ? "pointer" : "default"}
                      _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
                      onClick={() => handleRowClick(scene?.id)}
                    >
                      <Table.Cell>
                        <Box
                          width="100px"
                          height="100px"
                          cursor={fullResolutionUrl ? "pointer" : "default"}
                          onClick={(e) => {
                            e.stopPropagation()
                            if (fullResolutionUrl && scene?.id && sceneDate) {
                              setSelectedImage({
                                url: fullResolutionUrl,
                                sceneId: scene.id,
                                date: sceneDate,
                              })
                            }
                          }}
                          _hover={fullResolutionUrl ? { opacity: 0.8 } : {}}
                          transition="opacity 0.2s"
                        >
                          {previewUrl ? (
                            <Image
                              src={previewUrl}
                              alt={`Scene ${sceneDate ?? notification.created_at}`}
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
                        {monitoringId ? (
                          <Text
                            fontSize="sm"
                            fontWeight="medium"
                            color="accent.text"
                            _hover={{ textDecoration: "underline" }}
                            onClick={(e) =>
                              handleMonitoringClick(e, monitoringId)
                            }
                          >
                            {monitoringNameMap.get(monitoringId) ||
                              "View Monitoring"}
                          </Text>
                        ) : (
                          <Text fontSize="sm" color="gray.500">
                            N/A
                          </Text>
                        )}
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {scene?.monitoring_aoi?.name || "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {sceneDate ? formatDate(sceneDate) : "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <Text fontSize="sm">
                          {scene?.satellite_platform || "N/A"}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        {scene?.cloud_cover !== null &&
                        scene?.cloud_cover !== undefined ? (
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
                          {formatDate(notification.created_at)}
                        </Text>
                      </Table.Cell>
                      <Table.Cell>
                        <HStack gap={1}>
                          <Badge
                            bg={isImageNotification ? "success.bg" : "alert"}
                            color={isImageNotification ? "white" : "gray.950"}
                            fontSize="xs"
                            px={2}
                          >
                            {isImageNotification ? "New Image" : "Alert"}
                          </Badge>
                          <Badge
                            bg={isRead ? "success.bg" : "status.muted"}
                            color="white"
                            fontSize="xs"
                            px={2}
                            fontWeight="600"
                          >
                            {isRead ? "Read" : "Unread"}
                          </Badge>
                        </HStack>
                      </Table.Cell>
                      <Table.Cell>
                        {!isRead ? (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) =>
                              handleMarkAsRead(e, notification.id)
                            }
                            disabled={markAsReadMutation.isPending}
                          >
                            Mark as read
                          </Button>
                        ) : (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) =>
                              handleMarkAsUnread(e, notification.id)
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
              Showing {alerts.length} of {count}{" "}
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
