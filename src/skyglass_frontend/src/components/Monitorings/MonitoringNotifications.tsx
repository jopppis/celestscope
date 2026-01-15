import {
  Badge,
  Box,
  Button,
  Flex,
  HStack,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { getRouteApi, useNavigate } from "@tanstack/react-router"
import { useMemo } from "react"
import { FiChevronDown, FiChevronUp, FiMail } from "react-icons/fi"

import type {
  DeliveryStatus,
  MonitoringPublic,
  NotificationPublicWithRelations_Output,
} from "@/client"
import { NotificationsService } from "@/client"
import { TableContainer } from "@/components/ui/table-container"
import useCustomToast from "@/hooks/useCustomToast"
import { pushToNavStack } from "@/utils"

const route = getRouteApi("/dashboard/monitorings/$id")

interface MonitoringNotificationsProps {
  monitoring: MonitoringPublic
}

const MonitoringNotifications = ({
  monitoring,
}: MonitoringNotificationsProps) => {
  const navigate = useNavigate({ from: "/dashboard/monitorings/$id" })
  const search = route.useSearch()
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const statusFilter = search.notificationsStatus ?? "all"
  const readFilter = search.notificationsReadStatus ?? "all"
  const sortBy = search.notificationsSortBy ?? "date"
  const sortOrder = search.notificationsSortOrder ?? "desc"

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Notification marked as read")
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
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
      queryClient.invalidateQueries({
        queryKey: ["notifications"],
      })
    },
    onError: () => {
      showErrorToast("Failed to mark notification as unread")
    },
  })

  const { data: notificationsData, isLoading } = useQuery({
    queryKey: ["notifications", "monitoring", "with-relations", monitoring.id],
    queryFn: () =>
      NotificationsService.readNotificationsForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
        includeRelations: true,
      }),
  })

  const allNotifications = (notificationsData?.data ??
    []) as NotificationPublicWithRelations_Output[]

  const filteredAndSortedNotifications = useMemo(() => {
    let filtered = allNotifications

    // Filter by delivery status
    if (statusFilter !== "all") {
      filtered = filtered.filter(
        (notification) => notification.email_delivery_status === statusFilter
      )
    }

    // Filter by read status
    if (readFilter === "read") {
      filtered = filtered.filter(
        (notification) => notification.read_at !== null
      )
    } else if (readFilter === "unread") {
      filtered = filtered.filter(
        (notification) => notification.read_at === null
      )
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "date") {
        const dateA = new Date(a.created_at).getTime()
        const dateB = new Date(b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      if (sortBy === "sent") {
        const dateA = a.email_sent_at ? new Date(a.email_sent_at).getTime() : 0
        const dateB = b.email_sent_at ? new Date(b.email_sent_at).getTime() : 0
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      return 0
    })

    return sorted
  }, [allNotifications, statusFilter, readFilter, sortBy, sortOrder])

  const notifications = filteredAndSortedNotifications

  const handleNotificationClick = (sceneId: string | undefined) => {
    if (sceneId) {
      pushToNavStack()
      navigate({
        to: "/dashboard/scenes/$id",
        params: { id: sceneId },
      })
    }
  }

  const handleSort = (column: "date" | "sent") => {
    if (sortBy === column) {
      updateFilters({
        notificationsSortOrder: sortOrder === "asc" ? "desc" : "asc",
      })
    } else {
      updateFilters({
        notificationsSortBy: column,
        notificationsSortOrder: "desc",
      })
    }
  }

  const getSortIcon = (column: "date" | "sent") => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  const formatDate = (dateString: string | null) => {
    if (!dateString) return "N/A"
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const getDeliveryStatusBadge = (status?: DeliveryStatus | null) => {
    if (status === null) {
      return (
        <Badge bg="gray.500" color="white" variant="solid" size="sm">
          Off
        </Badge>
      )
    }
    switch (status) {
      case "sent":
        return (
          <Badge bg="success.bg" color="white" variant="solid" size="sm">
            Sent
          </Badge>
        )
      case "pending":
        return (
          <Badge bg="alert" color="gray.950" variant="solid" size="sm">
            Pending
          </Badge>
        )
      case "failed":
        return (
          <Badge bg="alert" color="gray.950" variant="solid" size="sm">
            Failed
          </Badge>
        )
      default:
        return (
          <Badge bg="status.muted" color="white" variant="outline" size="sm">
            Unknown
          </Badge>
        )
    }
  }

  if (isLoading) {
    return (
      <VStack align="stretch" gap={4}>
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} height="100px" />
        ))}
      </VStack>
    )
  }

  return (
    <VStack align="stretch" gap={4}>
      <HStack gap={2} flexWrap="wrap">
        <select
          aria-label="Filter by delivery status"
          value={statusFilter}
          onChange={(e) =>
            updateFilters({
              notificationsStatus:
                e.target.value !== "all" ? e.target.value : undefined,
            })
          }
          style={{
            maxWidth: "150px",
            padding: "0.5rem",
            borderRadius: "0.375rem",
            borderWidth: "1px",
            fontSize: "0.875rem",
          }}
        >
          <option value="all">All Delivery</option>
          <option value="sent">Sent</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <select
          aria-label="Filter by read status"
          value={readFilter}
          onChange={(e) =>
            updateFilters({
              notificationsReadStatus:
                e.target.value !== "all" ? e.target.value : undefined,
            })
          }
          style={{
            maxWidth: "150px",
            padding: "0.5rem",
            borderRadius: "0.375rem",
            borderWidth: "1px",
            fontSize: "0.875rem",
          }}
        >
          <option value="all">All Read Status</option>
          <option value="read">Read</option>
          <option value="unread">Unread</option>
        </select>
      </HStack>

      {allNotifications.length === 0 ? (
        <Box
          p={8}
          textAlign="center"
          color="gray.600"
          _dark={{ color: "gray.400" }}
        >
          <FiMail size={48} style={{ margin: "0 auto" }} />
          <Text mt={2}>No notifications sent for this monitoring</Text>
        </Box>
      ) : notifications.length === 0 ? (
        <Box
          p={8}
          textAlign="center"
          color="gray.600"
          _dark={{ color: "gray.400" }}
        >
          <FiMail size={48} style={{ margin: "0 auto" }} />
          <Text mt={2}>No notifications match the current filters</Text>
        </Box>
      ) : (
        <TableContainer>
          <Table.Root size="sm">
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeader>Status</Table.ColumnHeader>
                <Table.ColumnHeader
                  cursor="pointer"
                  onClick={() => handleSort("date")}
                  _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                >
                  <HStack gap={1}>
                    <Text>Created</Text>
                    {getSortIcon("date")}
                  </HStack>
                </Table.ColumnHeader>
                <Table.ColumnHeader
                  cursor="pointer"
                  onClick={() => handleSort("sent")}
                  _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                >
                  <HStack gap={1}>
                    <Text>Sent</Text>
                    {getSortIcon("sent")}
                  </HStack>
                </Table.ColumnHeader>
                <Table.ColumnHeader>Interpretation</Table.ColumnHeader>
                <Table.ColumnHeader>Actions</Table.ColumnHeader>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {notifications.map((notification) => {
                const isRead = notification.read_at !== null

                const handleMarkAsRead = (e: React.MouseEvent) => {
                  e.stopPropagation()
                  markAsReadMutation.mutate(notification.id)
                }

                const handleMarkAsUnread = (e: React.MouseEvent) => {
                  e.stopPropagation()
                  markAsUnreadMutation.mutate(notification.id)
                }

                return (
                  <Table.Row
                    key={notification.id}
                    cursor={
                      notification.interpretation?.scene_id
                        ? "pointer"
                        : "default"
                    }
                    _hover={
                      notification.interpretation?.scene_id
                        ? { bg: "gray.50", _dark: { bg: "gray.800" } }
                        : {}
                    }
                    onClick={() =>
                      handleNotificationClick(
                        notification.interpretation?.scene_id
                      )
                    }
                  >
                    <Table.Cell>
                      <HStack gap={1}>
                        {getDeliveryStatusBadge(
                          notification.email_delivery_status
                        )}
                        <Badge
                          bg={isRead ? "success.bg" : "status.muted"}
                          color="white"
                          variant={isRead ? "subtle" : "outline"}
                          size="sm"
                        >
                          {isRead ? "Read" : "Unread"}
                        </Badge>
                      </HStack>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="sm">
                        {formatDate(notification.created_at)}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="sm">
                        {formatDate(notification.email_sent_at)}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="xs" fontFamily="mono" color="gray.600">
                        {notification.interpretation_id
                          ? notification.interpretation_id.slice(0, 8)
                          : "N/A"}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      {!isRead && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={handleMarkAsRead}
                          disabled={markAsReadMutation.isPending}
                        >
                          Mark as read
                        </Button>
                      )}
                      {isRead && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={handleMarkAsUnread}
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

      {notifications.length > 0 && (
        <Flex
          justify="space-between"
          align="center"
          flexWrap="wrap"
          gap={2}
          mt={4}
        >
          <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
            Showing {notifications.length} of {allNotifications.length}{" "}
            {allNotifications.length === 1 ? "notification" : "notifications"}
          </Text>
        </Flex>
      )}

      {notifications.length > 0 &&
        notifications.some((n) => n.email_delivery_status === "failed") && (
          <Box p={4} bg="red.50" _dark={{ bg: "red.900/20" }} borderRadius="md">
            <Text fontSize="sm" color="red.700" _dark={{ color: "red.300" }}>
              Some notifications failed to deliver. Check the failed
              notifications for more details.
            </Text>
          </Box>
        )}
    </VStack>
  )
}

export default MonitoringNotifications
