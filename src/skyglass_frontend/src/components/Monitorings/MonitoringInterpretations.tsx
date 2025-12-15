import {
  Badge,
  Box,
  Button,
  Card,
  HStack,
  SegmentGroup,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"
import { useState } from "react"
import { FiBox } from "react-icons/fi"

import type { MonitoringPublic } from "@/client"
import { InterpretationsService, NotificationsService } from "@/client"
import useCustomToast from "@/hooks/useCustomToast"

interface MonitoringInterpretationsProps {
  monitoring: MonitoringPublic
}

type AlertFilter = "all" | "alerts" | "unread" | "read" | "no-alert"

const MonitoringInterpretations = ({
  monitoring,
}: MonitoringInterpretationsProps) => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [filter, setFilter] = useState<AlertFilter>("all")

  const { data: interpretationsData, isLoading } = useQuery({
    queryKey: ["interpretations", "monitoring", monitoring.id],
    queryFn: () =>
      InterpretationsService.readInterpretationsForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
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

  const allInterpretations = interpretationsData?.data ?? []
  const notifications = notificationsData?.data ?? []

  const getNotificationForInterpretation = (interpretationId: string) => {
    return notifications.find((n) => n.interpretation_id === interpretationId)
  }

  // Filter interpretations based on alert status
  const interpretations = allInterpretations.filter((interpretation) => {
    // For "all" filter, show everything
    if (filter === "all") return true

    // For "no-alert" filter, show only non-alerts
    if (filter === "no-alert") return !interpretation.alert_triggered

    // For "alerts" filter, show all alerts regardless of read status
    if (filter === "alerts") return interpretation.alert_triggered

    // For read/unread filters, only show alerts with specific read status
    if (!interpretation.alert_triggered) return false
    const notification = getNotificationForInterpretation(interpretation.id)

    if (filter === "unread")
      return !notification || notification.read_at === null
    if (filter === "read") return notification && notification.read_at !== null
    return false
  })

  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
      queryClient.invalidateQueries({ queryKey: ["interpretations"] })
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
      queryClient.invalidateQueries({ queryKey: ["interpretations"] })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const handleInterpretationClick = (sceneId: string) => {
    const returnTo = window.location.pathname + window.location.search
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
      search: { returnTo },
    })
  }

  if (isLoading) {
    return (
      <VStack align="stretch" gap={4}>
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} height="120px" />
        ))}
      </VStack>
    )
  }

  const emptyMessage =
    filter === "all"
      ? "No interpretations found for this monitoring"
      : filter === "alerts"
        ? "No alerts for this monitoring"
        : filter === "unread"
          ? "No unread alerts for this monitoring"
          : filter === "read"
            ? "No read alerts for this monitoring"
            : "No interpretations without alerts for this monitoring"

  return (
    <VStack align="stretch" gap={4}>
      <HStack justify="space-between" align="center" flexWrap="wrap">
        <Text fontSize="lg" fontWeight="semibold">
          {interpretations.length}{" "}
          {filter === "all"
            ? interpretations.length === 1
              ? "Interpretation"
              : "Interpretations"
            : filter === "alerts"
              ? interpretations.length === 1
                ? "Alert"
                : "Alerts"
              : filter === "unread"
                ? interpretations.length === 1
                  ? "Unread Alert"
                  : "Unread Alerts"
                : filter === "read"
                  ? interpretations.length === 1
                    ? "Read Alert"
                    : "Read Alerts"
                  : interpretations.length === 1
                    ? "Interpretation"
                    : "Interpretations"}
        </Text>
        <SegmentGroup.Root
          value={filter}
          onValueChange={(e) => setFilter(e.value as AlertFilter)}
          size="sm"
        >
          <SegmentGroup.Indicator />
          <SegmentGroup.Item value="all" cursor="pointer">
            <SegmentGroup.ItemText>All</SegmentGroup.ItemText>
            <SegmentGroup.ItemHiddenInput />
          </SegmentGroup.Item>
          <SegmentGroup.Item value="alerts" cursor="pointer">
            <SegmentGroup.ItemText>Alerts</SegmentGroup.ItemText>
            <SegmentGroup.ItemHiddenInput />
          </SegmentGroup.Item>
          <SegmentGroup.Item value="unread" cursor="pointer">
            <SegmentGroup.ItemText>Unread Alerts</SegmentGroup.ItemText>
            <SegmentGroup.ItemHiddenInput />
          </SegmentGroup.Item>
          <SegmentGroup.Item value="read" cursor="pointer">
            <SegmentGroup.ItemText>Read Alerts</SegmentGroup.ItemText>
            <SegmentGroup.ItemHiddenInput />
          </SegmentGroup.Item>
          <SegmentGroup.Item value="no-alert" cursor="pointer">
            <SegmentGroup.ItemText>No Alert</SegmentGroup.ItemText>
            <SegmentGroup.ItemHiddenInput />
          </SegmentGroup.Item>
        </SegmentGroup.Root>
      </HStack>

      {interpretations.length === 0 ? (
        <Box p={8} textAlign="center" color="gray.500">
          <FiBox size={48} style={{ margin: "0 auto" }} />
          <Text mt={2}>{emptyMessage}</Text>
        </Box>
      ) : null}

      {interpretations.map((interpretation) => {
        const notification = getNotificationForInterpretation(interpretation.id)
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
          <Card.Root
            key={interpretation.id}
            cursor="pointer"
            _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
            onClick={() => handleInterpretationClick(interpretation.scene_id)}
          >
            <Card.Body>
              <VStack align="stretch" gap={3}>
                <HStack justify="space-between" flexWrap="wrap" gap={2}>
                  <HStack gap={2}>
                    {interpretation.alert_triggered && (
                      <Badge colorPalette="red" variant="solid" size="sm">
                        Alert
                      </Badge>
                    )}
                    {interpretation.confidence !== null &&
                      interpretation.confidence !== undefined && (
                        <Badge
                          colorPalette={
                            interpretation.confidence >= 0.8
                              ? "green"
                              : interpretation.confidence >= 0.5
                                ? "yellow"
                                : "gray"
                          }
                          variant="outline"
                          size="sm"
                        >
                          {Math.round(interpretation.confidence * 100)}%
                          confidence
                        </Badge>
                      )}
                    {interpretation.alert_triggered && notification && (
                      <Badge
                        colorPalette={isRead ? "green" : "gray"}
                        variant={isRead ? "subtle" : "outline"}
                        size="sm"
                      >
                        {isRead ? "Read" : "Unread"}
                      </Badge>
                    )}
                  </HStack>
                  <HStack gap={2}>
                    {interpretation.alert_triggered &&
                      notification &&
                      !isRead && (
                        <Button
                          size="xs"
                          variant="ghost"
                          onClick={handleMarkAsRead}
                          disabled={markAsReadMutation.isPending}
                        >
                          Mark as read
                        </Button>
                      )}
                    {interpretation.alert_triggered &&
                      notification &&
                      isRead && (
                        <Button
                          size="xs"
                          variant="ghost"
                          onClick={handleMarkAsUnread}
                          disabled={markAsUnreadMutation.isPending}
                        >
                          Mark as unread
                        </Button>
                      )}
                    <Text fontSize="xs" color="gray.500">
                      {formatDate(interpretation.created_at)}
                    </Text>
                  </HStack>
                </HStack>

                <Text fontSize="sm" lineClamp={3}>
                  {interpretation.interpretation_text}
                </Text>

                <HStack gap={4} fontSize="xs" color="gray.500">
                  <Text>Model: {interpretation.model_name}</Text>
                  <Text>•</Text>
                  <Text>Version: {interpretation.prompt_version}</Text>
                  <Text>•</Text>
                  <Text>Scene: {interpretation.scene_id.slice(0, 8)}</Text>
                </HStack>
              </VStack>
            </Card.Body>
          </Card.Root>
        )
      })}
    </VStack>
  )
}

export default MonitoringInterpretations
