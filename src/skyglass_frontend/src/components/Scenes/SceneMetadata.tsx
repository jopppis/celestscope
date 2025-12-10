import type { ScenePublic, ScenePublicWithRelations } from "@/client"
import {
  Badge,
  Box,
  Card,
  Grid,
  HStack,
  Heading,
  Text,
  VStack,
} from "@chakra-ui/react"

interface SceneMetadataProps {
  scene: ScenePublic | ScenePublicWithRelations
}

const SceneMetadata = ({ scene }: SceneMetadataProps) => {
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
      <Heading size="md" mb={4}>
        Metadata
      </Heading>
      <Grid templateColumns={{ base: "1fr", md: "1fr 1fr" }} gap={4}>
        <Card.Root>
          <Card.Header>
            <Heading size="sm">Scene Information</Heading>
          </Card.Header>
          <Card.Body>
            <VStack align="stretch" gap={3}>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  Scene ID
                </Text>
                <Text fontSize="sm" fontFamily="mono">
                  {scene.id}
                </Text>
              </Box>
              {sceneWithRelations?.monitoring_aoi && (
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    AOI ID
                  </Text>
                  <Text fontSize="sm" fontFamily="mono">
                    {sceneWithRelations.monitoring_aoi.id}
                  </Text>
                </Box>
              )}
              <Box>
                <Text fontSize="sm" color="gray.500">
                  Processing Status
                </Text>
                <Badge
                  colorPalette={scene.processed ? "green" : "yellow"}
                  size="sm"
                  mt={1}
                >
                  {scene.processed ? "Processed" : "Not Processed"}
                </Badge>
              </Box>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  Cloud Cover
                </Text>
                <Text fontSize="sm">
                  {scene.cloud_cover !== null && scene.cloud_cover !== undefined
                    ? `${Math.round(scene.cloud_cover * 100)}%`
                    : "N/A"}
                </Text>
              </Box>
              <Box>
                <Text fontSize="sm" color="gray.500">
                  Data Coverage
                </Text>
                <Text fontSize="sm">
                  {scene.data_coverage !== null &&
                  scene.data_coverage !== undefined
                    ? `${Math.round(scene.data_coverage * 100)}%`
                    : "N/A"}
                </Text>
              </Box>
            </VStack>
          </Card.Body>
        </Card.Root>

        {sceneWithRelations?.image && (
          <Card.Root>
            <Card.Header>
              <Heading size="sm">Satellite Image Information</Heading>
            </Card.Header>
            <Card.Body>
              <VStack align="stretch" gap={3}>
                <Box>
                  <Text fontSize="sm" color="gray.500">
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
                  <Text fontSize="sm" color="gray.500">
                    Satellite Platform
                  </Text>
                  <Text fontSize="sm">
                    {sceneWithRelations.image.satellite_platform || "N/A"}
                  </Text>
                </Box>
                <Box>
                  <Text fontSize="sm" color="gray.500">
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
              <Heading size="sm">Interpretation</Heading>
            </Card.Header>
            <Card.Body>
              <VStack align="stretch" gap={3}>
                <Box>
                  <Text fontSize="sm" color="gray.500">
                    Status
                  </Text>
                  <HStack mt={1}>
                    <Badge
                      colorPalette={
                        sceneWithRelations.interpretation.alert_triggered
                          ? "red"
                          : "green"
                      }
                      size="sm"
                    >
                      {sceneWithRelations.interpretation.alert_triggered
                        ? "Alert"
                        : "No Alert"}
                    </Badge>
                  </HStack>
                </Box>
                {sceneWithRelations.interpretation.confidence !== null &&
                  sceneWithRelations.interpretation.confidence !==
                    undefined && (
                    <Box>
                      <Text fontSize="sm" color="gray.500">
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
                  <Text fontSize="sm" color="gray.500">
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
