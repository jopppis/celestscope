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
import { createFileRoute, useNavigate, useRouter } from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"
import { z } from "zod"

import type { ScenePublicWithRelations } from "@/client"
import { NotificationsService, ScenesService } from "@/client"
import useCustomToast from "@/hooks/useCustomToast"

const sceneDetailSearchSchema = z.object({
  returnTo: z.string().optional(),
})

import SceneMap from "@/components/Scenes/SceneMap"
import SceneMetadata from "@/components/Scenes/SceneMetadata"

export const Route = createFileRoute("/dashboard/scenes/$id")({
  component: SceneDetail,
  validateSearch: (search) => sceneDetailSearchSchema.parse(search),
})

function SceneDetail() {
  const { id } = Route.useParams()
  const { returnTo } = Route.useSearch()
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
    if (returnTo) {
      router.history.push(returnTo)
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
            <Heading size="xl" textAlign={{ base: "center", md: "left" }}>
              Scene Details
            </Heading>
            <Badge
              colorPalette={scene.processed ? "green" : "yellow"}
              variant="solid"
            >
              {scene.processed ? "Processed" : "Not Processed"}
            </Badge>
            {sceneWithRelations?.interpretation?.alert_triggered && (
              <>
                <Badge colorPalette="red" variant="solid">
                  Alert
                </Badge>
                {notification && (
                  <Badge
                    colorPalette={isRead ? "green" : "gray"}
                    variant={isRead ? "subtle" : "outline"}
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
            color="gray.500"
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
                  colorPalette="blue"
                  onClick={() => {
                    const returnTo =
                      window.location.pathname + window.location.search
                    navigate({
                      to: "/dashboard/monitorings/$id",
                      params: {
                        id: sceneWithRelations.monitoring_aoi!.monitoring_id,
                      },
                      search: { tab: "overview", returnTo },
                    })
                  }}
                >
                  View Monitoring
                </Button>
              </>
            )}
          </HStack>
        </VStack>
      </Flex>

      <Separator mb={6} />

      <VStack align="stretch" gap={6}>
        <Box>
          <Heading size="md" mb={4}>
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
              <Text color="gray.500">No image available</Text>
            </Box>
          )}
        </Box>

        <SceneMetadata scene={scene} />

        <SceneMap scene={scene} />
      </VStack>
    </Container>
  )
}
