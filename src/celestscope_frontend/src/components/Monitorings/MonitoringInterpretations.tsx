import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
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

import type {
  InterpretationPublic,
  MonitoringPublic,
  NotificationPublicWithRelations_Output,
} from "@/client"
import { InterpretationsService, NotificationsService } from "@/client"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination"
import useCustomToast from "@/hooks/useCustomToast"
import { pushToNavStack } from "@/utils"

interface MonitoringInterpretationsProps {
  monitoring: MonitoringPublic
}

type AlertFilter = "all" | "alerts" | "unread" | "read" | "no-alert"
const PER_PAGE = 20
const NOTIFICATION_FETCH_BATCH_SIZE = 100

type InterpretationRow = {
  interpretation: InterpretationPublic
  notification?: NotificationPublicWithRelations_Output
}

const MonitoringInterpretations = ({
  monitoring,
}: MonitoringInterpretationsProps) => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const [filter, setFilter] = useState<AlertFilter>("all")
  const [page, setPage] = useState(1)

  const usesNotificationsAsPrimarySource =
    filter === "alerts" || filter === "unread" || filter === "read"

  const alertTriggeredFilter =
    filter === "alerts" ? true : filter === "no-alert" ? false : null

  const { data: interpretationsData, isLoading: isLoadingInterpretations } =
    useQuery({
      queryKey: [
        "interpretations",
        "monitoring",
        monitoring.id,
        filter,
        page,
        PER_PAGE,
      ],
      queryFn: () =>
        InterpretationsService.readInterpretationsForMonitoring({
          monitoringId: monitoring.id,
          skip: (page - 1) * PER_PAGE,
          limit: PER_PAGE,
          alertTriggered: alertTriggeredFilter,
        }),
      enabled: !usesNotificationsAsPrimarySource,
    })

  const alertInterpretationIds =
    interpretationsData?.data
      .filter((interpretation) => interpretation.alert_triggered)
      .map((interpretation) => interpretation.id) ?? []

  const { data: notificationsData, isLoading: isLoadingNotifications } =
    useQuery({
      queryKey: [
        "notifications",
        "monitoring",
        "interpretations",
        monitoring.id,
        filter,
        page,
        PER_PAGE,
      ],
      queryFn: () =>
        NotificationsService.readAllNotificationsForUser({
          monitoringId: monitoring.id,
          skip: (page - 1) * PER_PAGE,
          limit: PER_PAGE,
          read: filter === "read" ? true : filter === "unread" ? false : null,
          isImageNotification: false,
          includeRelations: true,
        }),
      enabled: usesNotificationsAsPrimarySource,
    })

  const { data: pageNotificationsData, isLoading: isLoadingPageNotifications } =
    useQuery({
      queryKey: [
        "notifications",
        "monitoring",
        "interpretation-page-map",
        monitoring.id,
        page,
        PER_PAGE,
        alertInterpretationIds,
      ],
      queryFn: async () => {
        const remainingInterpretationIds = new Set(alertInterpretationIds)
        const matchedNotifications: NotificationPublicWithRelations_Output[] =
          []
        let skip = 0

        while (remainingInterpretationIds.size > 0) {
          const pageResponse =
            await NotificationsService.readAllNotificationsForUser({
              monitoringId: monitoring.id,
              skip,
              limit: NOTIFICATION_FETCH_BATCH_SIZE,
              isImageNotification: false,
              includeRelations: true,
            })

          const pageNotifications =
            (pageResponse.data as NotificationPublicWithRelations_Output[]) ??
            []

          for (const notification of pageNotifications) {
            if (
              notification.interpretation_id &&
              remainingInterpretationIds.has(notification.interpretation_id)
            ) {
              matchedNotifications.push(notification)
              remainingInterpretationIds.delete(notification.interpretation_id)
            }
          }

          if (pageNotifications.length < NOTIFICATION_FETCH_BATCH_SIZE) {
            break
          }

          skip += NOTIFICATION_FETCH_BATCH_SIZE
        }

        return matchedNotifications
      },
      enabled:
        !usesNotificationsAsPrimarySource && alertInterpretationIds.length > 0,
    })

  const interpretationPageRows: InterpretationRow[] =
    interpretationsData?.data.map((interpretation) => ({
      interpretation,
      notification: (pageNotificationsData ?? []).find(
        (n) => n.interpretation_id === interpretation.id
      ) as NotificationPublicWithRelations_Output | undefined,
    })) ?? []

  const notificationPageRows: InterpretationRow[] =
    (
      notificationsData?.data as
        | NotificationPublicWithRelations_Output[]
        | undefined
    )
      ?.filter((notification) => {
        const interpretation = notification.interpretation
        return !!interpretation && interpretation.alert_triggered
      })
      .map((notification) => ({
        interpretation: notification.interpretation as InterpretationPublic,
        notification,
      })) ?? []

  const rows = usesNotificationsAsPrimarySource
    ? notificationPageRows
    : interpretationPageRows
  const count = usesNotificationsAsPrimarySource
    ? (notificationsData?.count ?? 0)
    : (interpretationsData?.count ?? 0)
  const isLoading = usesNotificationsAsPrimarySource
    ? isLoadingNotifications
    : isLoadingInterpretations || isLoadingPageNotifications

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
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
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
      <HStack justify="flex-end" align="center" flexWrap="wrap">
        <SegmentGroup.Root
          value={filter}
          onValueChange={(e) => {
            setPage(1)
            setFilter(e.value as AlertFilter)
          }}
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

      {rows.length === 0 ? (
        <Box
          p={8}
          textAlign="center"
          color="gray.600"
          _dark={{ color: "gray.400" }}
        >
          <FiBox size={48} style={{ margin: "0 auto" }} />
          <Text mt={2}>{emptyMessage}</Text>
        </Box>
      ) : null}

      {rows.map(({ interpretation, notification }) => {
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
                      <Badge
                        bg="alert"
                        color="gray.950"
                        variant="solid"
                        size="sm"
                      >
                        Alert
                      </Badge>
                    )}
                    {interpretation.confidence !== null &&
                      interpretation.confidence !== undefined && (
                        <Badge
                          bg={
                            interpretation.confidence >= 0.8
                              ? "success.bg"
                              : interpretation.confidence >= 0.5
                                ? "alert"
                                : "status.muted"
                          }
                          color={
                            interpretation.confidence >= 0.8
                              ? "white"
                              : interpretation.confidence >= 0.5
                                ? "gray.950"
                                : "white"
                          }
                          variant="solid"
                          size="sm"
                        >
                          {Math.round(interpretation.confidence * 100)}%
                          confidence
                        </Badge>
                      )}
                    {interpretation.alert_triggered && notification && (
                      <Badge
                        bg={isRead ? "success.bg" : "status.muted"}
                        color="white"
                        variant="solid"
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
                    <Text
                      fontSize="xs"
                      color="gray.600"
                      _dark={{ color: "gray.400" }}
                    >
                      {formatDate(interpretation.created_at)}
                    </Text>
                  </HStack>
                </HStack>

                <Text fontSize="sm" lineClamp={3}>
                  {interpretation.interpretation_text}
                </Text>

                <HStack
                  gap={4}
                  fontSize="xs"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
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

      {count > 0 && (
        <Flex
          justify="space-between"
          align="center"
          flexWrap="wrap"
          gap={2}
          mt={2}
        >
          <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
            Showing {rows.length} of {count}{" "}
            {count === 1 ? "interpretation" : "interpretations"}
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
    </VStack>
  )
}

export default MonitoringInterpretations
