import {
  Badge,
  Box,
  Card,
  Grid,
  Heading,
  HStack,
  Text,
  VStack,
} from "@chakra-ui/react"
import type { ScenePublic, ScenePublicWithRelations } from "@/client"

interface SceneMetadataProps {
  scene: ScenePublic | ScenePublicWithRelations
  isRead?: boolean
}

const SceneMetadata = ({ scene, isRead }: SceneMetadataProps) => {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const isSceneWithRelations = (
    s: ScenePublic | ScenePublicWithRelations
  ): s is ScenePublicWithRelations => {
    return "image" in s || "interpretation" in s || "monitoring_aoi" in s
  }

  const sceneWithRelations = isSceneWithRelations(scene) ? scene : null

  return (
    <Box>
      <Heading as="h2" size="md" mb={4} color="fg">
        Metadata
      </Heading>
      <Grid templateColumns={{ base: "1fr", md: "1fr 1fr" }} gap={4}>
        <Card.Root>
          <Card.Header>
            <Heading as="h3" size="sm" color="fg">
              Scene Information
            </Heading>
          </Card.Header>
          <Card.Body>
            <VStack align="stretch" gap={3}>
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Scene ID
                </Text>
                <Text fontSize="sm" fontFamily="mono">
                  {scene.id}
                </Text>
              </Box>
              {sceneWithRelations?.monitoring_aoi && (
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    AOI
                  </Text>
                  <Text fontSize="sm">
                    {sceneWithRelations.monitoring_aoi.name}
                  </Text>
                </Box>
              )}
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Processing Status
                </Text>
                {scene.skipped ? (
                  <Badge bg="status.muted" color="white" size="sm" mt={1}>
                    Skipped
                  </Badge>
                ) : (
                  <Badge
                    bg={scene.processed ? "success.bg" : "alert"}
                    color={scene.processed ? "white" : "gray.950"}
                    size="sm"
                    mt={1}
                  >
                    {scene.processed ? "Processed" : "Not Processed"}
                  </Badge>
                )}
              </Box>
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Cloud Cover
                </Text>
                <Text fontSize="sm">
                  {scene.cloud_cover !== null && scene.cloud_cover !== undefined
                    ? `${Math.round(scene.cloud_cover)}%`
                    : "N/A"}
                </Text>
              </Box>
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Data Coverage
                </Text>
                <Text fontSize="sm">
                  {scene.data_coverage !== null &&
                  scene.data_coverage !== undefined
                    ? `${Math.round(scene.data_coverage)}%`
                    : "N/A"}
                </Text>
              </Box>
            </VStack>
          </Card.Body>
        </Card.Root>

        {sceneWithRelations?.image && (
          <Card.Root>
            <Card.Header>
              <Heading as="h3" size="sm" color="fg">
                Satellite Image Information
              </Heading>
            </Card.Header>
            <Card.Body>
              <VStack align="stretch" gap={3}>
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Acquisition Time
                  </Text>
                  <Text fontSize="sm">
                    {sceneWithRelations.image.acquisition_datetime
                      ? formatDate(
                          sceneWithRelations.image.acquisition_datetime
                        )
                      : "N/A"}
                  </Text>
                </Box>
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Satellite Platform
                  </Text>
                  <Text fontSize="sm">
                    {sceneWithRelations.image.satellite_platform || "N/A"}
                  </Text>
                </Box>
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Image ID
                  </Text>
                  <Text fontSize="sm" fontFamily="mono">
                    {sceneWithRelations.image.id}
                  </Text>
                </Box>
              </VStack>
            </Card.Body>
          </Card.Root>
        )}

        {sceneWithRelations?.interpretation && (
          <Card.Root>
            <Card.Header>
              <Heading as="h3" size="sm" color="fg">
                Interpretation
              </Heading>
            </Card.Header>
            <Card.Body>
              <VStack align="stretch" gap={3}>
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Status
                  </Text>
                  <HStack mt={1}>
                    <Badge
                      bg={
                        sceneWithRelations.interpretation.alert_triggered
                          ? "alert"
                          : "success.bg"
                      }
                      color={
                        sceneWithRelations.interpretation.alert_triggered
                          ? "gray.950"
                          : "white"
                      }
                      size="sm"
                    >
                      {sceneWithRelations.interpretation.alert_triggered
                        ? "Alert"
                        : "No Alert"}
                    </Badge>
                    {sceneWithRelations.interpretation.alert_triggered &&
                      isRead !== undefined && (
                        <Badge
                          bg={isRead ? "success.bg" : "status.muted"}
                          color="white"
                          size="sm"
                        >
                          {isRead ? "Read" : "Unread"}
                        </Badge>
                      )}
                  </HStack>
                </Box>
                {sceneWithRelations.interpretation.confidence !== null &&
                  sceneWithRelations.interpretation.confidence !==
                    undefined && (
                    <Box>
                      <Text
                        fontSize="sm"
                        color="gray.600"
                        _dark={{ color: "gray.400" }}
                      >
                        Confidence
                      </Text>
                      <Text fontSize="sm">
                        {Math.round(
                          sceneWithRelations.interpretation.confidence * 100
                        )}
                        %
                      </Text>
                    </Box>
                  )}
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Interpretation
                  </Text>
                  <Text fontSize="sm" mt={1}>
                    {sceneWithRelations.interpretation.interpretation_text}
                  </Text>
                </Box>
              </VStack>
            </Card.Body>
          </Card.Root>
        )}
      </Grid>
    </Box>
  )
}

export default SceneMetadata
