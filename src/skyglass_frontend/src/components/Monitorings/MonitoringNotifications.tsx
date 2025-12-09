import {
  Badge,
  Box,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { FiMail } from "react-icons/fi"

import type { MonitoringPublic, DeliveryStatus } from "@/client"
import { NotificationsService } from "@/client"

interface MonitoringNotificationsProps {
  monitoring: MonitoringPublic
}

const MonitoringNotifications = ({
  monitoring,
}: MonitoringNotificationsProps) => {
  const { data: notificationsData, isLoading } = useQuery({
    queryKey: ["notifications", "monitoring", monitoring.id],
    queryFn: () =>
      NotificationsService.readNotificationsForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
      }),
  })

  const notifications = notificationsData?.data ?? []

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

  const getDeliveryStatusBadge = (status?: DeliveryStatus) => {
    switch (status) {
      case "sent":
        return (
          <Badge colorPalette="green" variant="solid" size="sm">
            Sent
          </Badge>
        )
      case "pending":
        return (
          <Badge colorPalette="yellow" variant="solid" size="sm">
            Pending
          </Badge>
        )
      case "failed":
        return (
          <Badge colorPalette="red" variant="solid" size="sm">
            Failed
          </Badge>
        )
      default:
        return (
          <Badge colorPalette="gray" variant="outline" size="sm">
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

  if (notifications.length === 0) {
    return (
      <Box p={8} textAlign="center" color="gray.500">
        <FiMail size={48} style={{ margin: "0 auto" }} />
        <Text mt={2}>No notifications sent for this monitoring</Text>
      </Box>
    )
  }

  return (
    <VStack align="stretch" gap={4}>
      <Text fontSize="lg" fontWeight="semibold">
        {notifications.length}{" "}
        {notifications.length === 1 ? "Notification" : "Notifications"}
      </Text>

      <Box overflowX="auto">
        <Table.Root variant="outline" size="sm">
          <Table.Header>
            <Table.Row>
              <Table.ColumnHeader>Status</Table.ColumnHeader>
              <Table.ColumnHeader>Created</Table.ColumnHeader>
              <Table.ColumnHeader>Sent</Table.ColumnHeader>
              <Table.ColumnHeader>Read</Table.ColumnHeader>
              <Table.ColumnHeader>Interpretation</Table.ColumnHeader>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {notifications.map((notification) => (
              <Table.Row key={notification.id}>
                <Table.Cell>
                  {getDeliveryStatusBadge(notification.delivery_status)}
                </Table.Cell>
                <Table.Cell>
                  <Text fontSize="sm">
                    {formatDate(notification.created_at)}
                  </Text>
                </Table.Cell>
                <Table.Cell>
                  <Text fontSize="sm">{formatDate(notification.sent_at)}</Text>
                </Table.Cell>
                <Table.Cell>
                  {notification.read_at ? (
                    <Badge colorPalette="blue" variant="outline" size="sm">
                      Read
                    </Badge>
                  ) : (
                    <Badge colorPalette="gray" variant="subtle" size="sm">
                      Unread
                    </Badge>
                  )}
                </Table.Cell>
                <Table.Cell>
                  <Text fontSize="xs" fontFamily="mono" color="gray.600">
                    {notification.interpretation_id.slice(0, 8)}
                  </Text>
                </Table.Cell>
              </Table.Row>
            ))}
          </Table.Body>
        </Table.Root>
      </Box>

      {notifications.some((n) => n.delivery_status === "failed") && (
        <Box p={4} bg="red.50" _dark={{ bg: "red.900/20" }} borderRadius="md">
          <Text fontSize="sm" color="red.700" _dark={{ color: "red.300" }}>
            Some notifications failed to deliver. Check the failed notifications
            for more details.
          </Text>
        </Box>
      )}
    </VStack>
  )
}

export default MonitoringNotifications
