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
import { useQuery } from "@tanstack/react-query"
import { createFileRoute, useNavigate, useRouter } from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"
import { z } from "zod"

import { ScenesService } from "@/client"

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

  const { data: scene, isLoading } = useQuery({
    queryKey: ["scene", "with-relations", "with-signed-url", id],
    queryFn: () =>
      ScenesService.readScene({
        sceneId: id,
        includeSignedUrl: true,
        includeRelations: true,
      }),
  })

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
          <HStack justify={{ base: "center", md: "start" }}>
            <Heading size="xl" textAlign={{ base: "center", md: "left" }}>
              Scene Details
            </Heading>
            <Badge
              colorPalette={scene.processed ? "green" : "yellow"}
              variant="solid"
            >
              {scene.processed ? "Processed" : "Not Processed"}
            </Badge>
          </HStack>
          <HStack
            gap={4}
            fontSize="sm"
            color="gray.500"
            justify={{ base: "center", md: "start" }}
          >
            <Text>
              Created: {new Date(scene.created_at).toLocaleDateString()}
            </Text>
            <Text>•</Text>
            <Text>
              Updated: {new Date(scene.updated_at).toLocaleDateString()}
            </Text>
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
