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
import type { ScenePublic, ScenePublicWithRelations_Output } from "@/client"

interface SceneMetadataProps {
  scene: ScenePublic | ScenePublicWithRelations_Output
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
    s: ScenePublic | ScenePublicWithRelations_Output
  ): s is ScenePublicWithRelations_Output => {
    return "images" in s || "interpretation" in s || "monitoring_aoi" in s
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
              <Box>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Datatake ID
                </Text>
                <Text fontSize="sm" fontFamily="mono">
                  {scene.datatake_id}
                </Text>
              </Box>
              {sceneWithRelations?.satellite_platform && (
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Satellite Platform
                  </Text>
                  <Text fontSize="sm">
                    {sceneWithRelations.satellite_platform}
                  </Text>
                </Box>
              )}
              {sceneWithRelations?.acquisition_datetime && (
                <Box>
                  <Text
                    fontSize="sm"
                    color="gray.600"
                    _dark={{ color: "gray.400" }}
                  >
                    Acquisition Start Time
                  </Text>
                  <Text fontSize="sm">
                    {formatDate(sceneWithRelations.acquisition_datetime)}
                  </Text>
                </Box>
              )}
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

        {(() => {
          const images = sceneWithRelations?.images
          if (!images || images.length === 0) return null
          return (
            <Card.Root>
              <Card.Header>
                <Heading as="h3" size="sm" color="fg">
                  Satellite Images ({images.length})
                </Heading>
              </Card.Header>
              <Card.Body>
                <VStack align="stretch" gap={4}>
                  {images.map((image, index) => (
                    <VStack
                      key={image.id}
                      align="stretch"
                      gap={2}
                      pb={index < images.length - 1 ? 3 : 0}
                      borderBottomWidth={index < images.length - 1 ? 1 : 0}
                      borderColor="gray.200"
                      _dark={{ borderColor: "gray.700" }}
                    >
                      <Box>
                        <Text
                          fontSize="sm"
                          color="gray.600"
                          _dark={{ color: "gray.400" }}
                        >
                          Acquisition Time
                        </Text>
                        <Text fontSize="sm">
                          {image.acquisition_datetime
                            ? formatDate(image.acquisition_datetime)
                            : "N/A"}
                        </Text>
                      </Box>
                      <Box>
                        <Text
                          fontSize="sm"
                          color="gray.600"
                          _dark={{ color: "gray.400" }}
                        >
                          Product ID
                        </Text>
                        <Text fontSize="sm" fontFamily="mono">
                          {image.product_id}
                        </Text>
                      </Box>
                    </VStack>
                  ))}
                </VStack>
              </Card.Body>
            </Card.Root>
          )
        })()}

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
