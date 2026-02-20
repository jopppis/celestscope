import {
  Badge,
  Box,
  Button,
  Container,
  Flex,
  Heading,
  HStack,
  Image,
  Separator,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import {
  createLazyFileRoute,
  getRouteApi,
  useNavigate,
  useRouter,
} from "@tanstack/react-router"
import { useEffect, useRef } from "react"
import { FiArrowLeft } from "react-icons/fi"

import type { ScenePublicWithRelations_Output } from "@/client"
import {
  MonitoringsService,
  NotificationsService,
  ScenesService,
} from "@/client"
import DeleteScene from "@/components/Scenes/DeleteScene"
import SceneMap from "@/components/Scenes/SceneMap"
import SceneMetadata from "@/components/Scenes/SceneMetadata"
import useCustomToast from "@/hooks/useCustomToast"
import { popFromNavStack } from "@/utils"

export const Route = createLazyFileRoute("/dashboard/scenes/$id")({
  component: SceneDetail,
})

const routeApi = getRouteApi("/dashboard/scenes/$id")

function SceneDetail() {
  const { id } = routeApi.useParams()
  const navigate = useNavigate()
  const router = useRouter()
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: scene, isLoading } = useQuery({
    queryKey: ["scene", "with-relations", "with-signed-url", id],
    queryFn: () =>
      ScenesService.readScene({
        sceneId: id,
        includeSignedUrl: true,
        includeRelations: true,
      }),
  })

  const sceneWithRelations = scene as
    | ScenePublicWithRelations_Output
    | undefined
  const interpretationId = sceneWithRelations?.interpretation?.id
  const monitoringId = sceneWithRelations?.monitoring_aoi?.monitoring_id

  const { data: monitoring } = useQuery({
    queryKey: ["monitoring", monitoringId],
    queryFn: () =>
      MonitoringsService.readMonitoring({
        monitoringId: monitoringId!,
      }),
    enabled: !!monitoringId,
  })

  const { data: notificationsData } = useQuery({
    queryKey: ["notifications", "scene", id, "with-relations"],
    queryFn: () =>
      NotificationsService.readAllNotificationsForUser({
        skip: 0,
        limit: 10,
        includeRelations: true,
        sceneId: id,
      }),
    enabled:
      !!interpretationId &&
      sceneWithRelations?.interpretation?.alert_triggered === true,
  })

  const notification = notificationsData?.data?.find(
    (n) => n.scene_id === id && n.interpretation_id === interpretationId
  )
  const isRead = notification?.read_at !== null

  const markAsReadMutation = useMutation({
    mutationFn: (notificationId: string) =>
      NotificationsService.markNotificationAsRead({ notificationId }),
    onSuccess: () => {
      showSuccessToast("Alert marked as read")
      queryClient.invalidateQueries({ queryKey: ["notifications"] })
      queryClient.invalidateQueries({ queryKey: ["scene"] })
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
      queryClient.invalidateQueries({ queryKey: ["scene"] })
    },
    onError: () => {
      showErrorToast("Failed to mark alert as unread")
    },
  })

  const handleMarkAsRead = () => {
    if (notification?.id) {
      markAsReadMutation.mutate(notification.id)
    }
  }

  const handleMarkAsUnread = () => {
    if (notification?.id) {
      markAsUnreadMutation.mutate(notification.id)
    }
  }

  // Automatically mark notification as read on initial page load only
  const hasAutoMarkedRef = useRef(false)
  useEffect(() => {
    if (notification?.id && !isRead && !hasAutoMarkedRef.current) {
      hasAutoMarkedRef.current = true
      NotificationsService.markNotificationAsRead({
        notificationId: notification.id,
      }).then(() => {
        queryClient.invalidateQueries({ queryKey: ["notifications"] })
      })
    }
  }, [notification?.id, isRead, queryClient])

  const handleBack = () => {
    const stackUrl = popFromNavStack()
    if (stackUrl) {
      router.history.push(stackUrl)
    } else {
      navigate({ to: "/dashboard/map" })
    }
  }

  if (isLoading) {
    return (
      <Container maxW="full">
        <Heading as="h1" size="xl" mt={12} mb={4}>
          Scene Details
        </Heading>
        <Skeleton height="200px" />
      </Container>
    )
  }

  if (!scene) {
    return (
      <Container maxW="full">
        <Heading as="h1" size="xl" mt={12} mb={4}>
          Scene Details
        </Heading>
        <Text>Scene not found</Text>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Button variant="ghost" onClick={handleBack} mt={12} mb={4}>
        <FiArrowLeft />
        Back
      </Button>

      <Flex
        direction={{ base: "column", md: "row" }}
        justifyContent="space-between"
        alignItems={{ base: "stretch", md: "start" }}
        gap={4}
        mb={6}
      >
        <VStack align={{ base: "center", md: "start" }} gap={2}>
          <Flex
            direction={{ base: "column", sm: "row" }}
            align={{ base: "center", sm: "center" }}
            gap={2}
          >
            <Heading
              as="h1"
              size={{ base: "lg", md: "xl" }}
              textAlign={{ base: "center", md: "left" }}
              color="fg"
            >
              Scene Details
            </Heading>
            {scene.skipped && (
              <Badge
                bg="status.muted"
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
              >
                Skipped
              </Badge>
            )}
            {!scene.skipped && !scene.processed && (
              <Badge
                bg="status.muted"
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
              >
                Not Processed
              </Badge>
            )}
            {sceneWithRelations?.interpretation?.alert_triggered && (
              <>
                <Badge bg="alert" color="gray.950" fontSize="xs" px={2}>
                  Alert
                </Badge>
                {notification && !isRead && (
                  <Badge
                    bg="status.muted"
                    color="white"
                    fontSize="xs"
                    px={2}
                    fontWeight="600"
                  >
                    Unread
                  </Badge>
                )}
              </>
            )}
          </Flex>
          <Flex
            direction={{ base: "column", sm: "row" }}
            gap={{ base: 1, sm: 4 }}
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
          >
            <Text>
              Created: {new Date(scene.created_at).toLocaleDateString()}
            </Text>
            <Text display={{ base: "none", sm: "block" }}>•</Text>
            <Text>
              Updated: {new Date(scene.updated_at).toLocaleDateString()}
            </Text>
          </Flex>
        </VStack>

        <HStack gap={2} flexWrap="wrap">
          {sceneWithRelations?.interpretation?.alert_triggered &&
            notification &&
            !isRead && (
              <Button
                variant="outline"
                borderColor="border"
                color="fg"
                _hover={{ bg: "bg.subtle", borderColor: "fg.muted" }}
                size="sm"
                onClick={handleMarkAsRead}
                disabled={markAsReadMutation.isPending}
              >
                Mark as read
              </Button>
            )}
          {sceneWithRelations?.interpretation?.alert_triggered &&
            notification &&
            isRead && (
              <Button
                variant="outline"
                borderColor="border"
                color="fg"
                _hover={{ bg: "bg.subtle", borderColor: "fg.muted" }}
                size="sm"
                onClick={handleMarkAsUnread}
                disabled={markAsUnreadMutation.isPending}
              >
                Mark as unread
              </Button>
            )}
          <DeleteScene id={id} onDeleted={handleBack} />
        </HStack>
      </Flex>

      {monitoringId && (
        <Box mb={6}>
          <Flex
            direction={{ base: "column", sm: "row" }}
            align={{ base: "start", sm: "center" }}
            gap={{ base: 1, sm: 3 }}
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
          >
            <HStack gap={2}>
              <Text>Monitoring:</Text>
              <Text
                fontWeight="600"
                color="accent.text"
                cursor="pointer"
                _hover={{ textDecoration: "underline" }}
                onClick={() =>
                  navigate({
                    to: "/dashboard/monitorings/$id",
                    params: { id: monitoringId },
                    search: { tab: "overview" },
                  })
                }
              >
                {monitoring?.name || "Loading..."}
              </Text>
              {monitoring?.active === false && (
                <Badge bg="status.muted" color="white" fontSize="xs" px={2}>
                  Inactive
                </Badge>
              )}
            </HStack>
            {sceneWithRelations?.monitoring_aoi?.name && (
              <>
                <Text display={{ base: "none", sm: "block" }}>•</Text>
                <HStack gap={2}>
                  <Text>AOI:</Text>
                  <Text fontWeight="600" color="fg">
                    {sceneWithRelations.monitoring_aoi.name}
                  </Text>
                </HStack>
              </>
            )}
          </Flex>
          {monitoring?.monitoring_definition && (
            <Text
              fontSize="sm"
              color="gray.600"
              _dark={{ color: "gray.400" }}
              mt={2}
            >
              {monitoring.monitoring_definition}
            </Text>
          )}
        </Box>
      )}

      <Separator mb={6} />

      <VStack align="stretch" gap={6}>
        <Box>
          <Heading as="h2" size="md" mb={4} color="fg">
            Scene Image
          </Heading>
          {scene.signed_url ? (
            <Image
              src={scene.signed_url}
              alt={`Satellite scene ${scene.id} captured on ${new Date(
                ("images" in scene && scene.acquisition_datetime) ||
                  scene.created_at
              ).toLocaleDateString()}`}
              width="100%"
              maxHeight="600px"
              objectFit="contain"
              borderRadius="md"
              border="1px solid"
              borderColor="gray.200"
              _dark={{ borderColor: "gray.700" }}
            />
          ) : (
            <Box
              height="400px"
              bg="gray.100"
              _dark={{ bg: "gray.700" }}
              borderRadius="md"
              display="flex"
              alignItems="center"
              justifyContent="center"
            >
              <Text color="gray.600" _dark={{ color: "gray.400" }}>
                No image available
              </Text>
            </Box>
          )}
        </Box>

        <SceneMetadata scene={scene} isRead={isRead} />

        <SceneMap scene={scene} />
      </VStack>
    </Container>
  )
}
