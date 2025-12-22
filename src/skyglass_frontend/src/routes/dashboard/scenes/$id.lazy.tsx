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
  useNavigate,
  useRouter,
} from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"

import type { ScenePublicWithRelations } from "@/client"
import { NotificationsService, ScenesService } from "@/client"
import DeleteScene from "@/components/Scenes/DeleteScene"
import SceneMap from "@/components/Scenes/SceneMap"
import SceneMetadata from "@/components/Scenes/SceneMetadata"
import useCustomToast from "@/hooks/useCustomToast"
import { popFromNavStack } from "@/utils"

export const Route = createLazyFileRoute("/dashboard/scenes/$id")({
  component: SceneDetail,
})

function SceneDetail() {
  const { id } = Route.useParams()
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

  const sceneWithRelations = scene as ScenePublicWithRelations | undefined
  const interpretationId = sceneWithRelations?.interpretation?.id

  const { data: notificationsData } = useQuery({
    queryKey: ["notifications", "all", "with-relations"],
    queryFn: () =>
      NotificationsService.readAllNotificationsForUser({
        skip: 0,
        limit: 10000,
        includeRelations: true,
      }),
    enabled:
      !!interpretationId &&
      sceneWithRelations?.interpretation?.alert_triggered === true,
  })

  const notification = notificationsData?.data?.find(
    (n) => n.interpretation_id === interpretationId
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
        <Skeleton height="40px" width="300px" mt={12} mb={4} />
        <Skeleton height="200px" />
      </Container>
    )
  }

  if (!scene) {
    return (
      <Container maxW="full">
        <Text mt={12}>Scene not found</Text>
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
        alignItems={{ base: "center", md: "start" }}
        mb={6}
      >
        <VStack align={{ base: "center", md: "start" }} gap={2}>
          <HStack
            justify={{ base: "center", md: "start" }}
            flexWrap="wrap"
            gap={2}
          >
            <Heading
              as="h1"
              size="xl"
              textAlign={{ base: "center", md: "left" }}
              color="fg"
            >
              Scene Details
            </Heading>
            {scene.skipped ? (
              <Badge
                bg="status.muted"
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
              >
                Skipped
              </Badge>
            ) : (
              <Badge
                bg={scene.processed ? "success.bg" : "status.muted"}
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
              >
                {scene.processed ? "Processed" : "Not Processed"}
              </Badge>
            )}
            {sceneWithRelations?.interpretation?.alert_triggered && (
              <>
                <Badge bg="alert" color="gray.950" fontSize="xs" px={2}>
                  Alert
                </Badge>
                {notification && (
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
                {notification && !isRead && (
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={handleMarkAsRead}
                    disabled={markAsReadMutation.isPending}
                  >
                    Mark as read
                  </Button>
                )}
                {notification && isRead && (
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={handleMarkAsUnread}
                    disabled={markAsUnreadMutation.isPending}
                  >
                    Mark as unread
                  </Button>
                )}
              </>
            )}
          </HStack>
          <HStack
            gap={4}
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            justify={{ base: "center", md: "start" }}
            flexWrap="wrap"
          >
            <Text>
              Created: {new Date(scene.created_at).toLocaleDateString()}
            </Text>
            <Text>•</Text>
            <Text>
              Updated: {new Date(scene.updated_at).toLocaleDateString()}
            </Text>
            {sceneWithRelations?.monitoring_aoi?.monitoring_id && (
              <>
                <Text>•</Text>
                <Button
                  variant="ghost"
                  size="sm"
                  color="fg"
                  _hover={{ bg: "bg.subtle" }}
                  onClick={() => {
                    navigate({
                      to: "/dashboard/monitorings/$id",
                      params: {
                        id: sceneWithRelations.monitoring_aoi!.monitoring_id,
                      },
                      search: { tab: "overview" },
                    })
                  }}
                >
                  View Monitoring
                </Button>
              </>
            )}
            <Text>•</Text>
            <DeleteScene id={id} onDeleted={handleBack} />
          </HStack>
        </VStack>
      </Flex>

      <Separator mb={6} />

      <VStack align="stretch" gap={6}>
        <Box>
          <Heading as="h2" size="md" mb={4} color="fg">
            Scene Image
          </Heading>
          {scene.signed_url ? (
            <Image
              src={scene.signed_url}
              alt={`Satellite scene ${scene.image_id} captured on ${new Date(
                ("image" in scene && scene.image?.acquisition_datetime) ||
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

        <SceneMetadata scene={scene} />

        <SceneMap scene={scene} />
      </VStack>
    </Container>
  )
}
