import { Box, Button, HStack, IconButton, Text, VStack } from "@chakra-ui/react"
import { FiMapPin, FiX } from "react-icons/fi"

interface AOIFeature {
  id: string
  monitoringId: string
  monitoringName: string
  monitoringType: string
  active: boolean
  name: string
  geometry: string
}

interface SceneFeature {
  id: string
  datatakeId: string
  processed: boolean
  alertTriggered?: boolean
  cloudCover?: number
  createdAt: string
}

interface InfoPanelProps {
  aois: AOIFeature[]
  scenes: SceneFeature[]
  onAOIClick?: (monitoringId: string) => void
  onSceneClick?: (sceneId: string) => void
  onZoomToAOI?: (geometry: string) => void
  onClose: () => void
}

function formatMonitoringType(type: string): string {
  return type
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ")
}

function SceneItem({
  scene,
  onClick,
}: {
  scene: SceneFeature
  onClick?: () => void
}) {
  const getStatusColor = () => {
    if (!scene.processed) return "yellow.500"
    if (scene.alertTriggered) return "red.500"
    return "green.500"
  }

  const getStatusBg = () => {
    if (!scene.processed) return "yellow.50"
    if (scene.alertTriggered) return "red.50"
    return "green.50"
  }

  const getStatusText = () => {
    if (!scene.processed) return "Unprocessed"
    if (scene.alertTriggered) return "Alert Triggered"
    return "Processed"
  }

  const isClickable = !!onClick

  return (
    <VStack
      align="stretch"
      gap={2}
      py={2}
      borderTopWidth={1}
      borderColor="gray.200"
      cursor={isClickable ? "pointer" : "default"}
      _hover={isClickable ? { bg: "gray.50" } : {}}
      onClick={onClick}
    >
      <VStack align="stretch" gap={1}>
        <Text fontSize="sm" fontWeight="semibold" color="gray.800">
          {scene.id.substring(0, 12)}
        </Text>
        <HStack>
          <Box
            px={2}
            py={0.5}
            borderRadius="full"
            bg={getStatusBg()}
            color={getStatusColor()}
            fontSize="xs"
            fontWeight="medium"
          >
            {scene.alertTriggered && "⚠ "}
            {!scene.alertTriggered && "● "}
            {getStatusText()}
          </Box>
        </HStack>
      </VStack>

      <Text fontSize="xs" color="gray.600">
        {new Date(scene.createdAt).toLocaleString()}
        {scene.cloudCover !== null &&
          scene.cloudCover !== undefined &&
          ` • ${Math.round(scene.cloudCover)}% cloud`}
      </Text>
    </VStack>
  )
}

export default function InfoPanel({
  aois,
  scenes,
  onAOIClick,
  onSceneClick,
  onZoomToAOI,
  onClose,
}: InfoPanelProps) {
  const handleAOIClick = (monitoringId: string) => {
    onAOIClick?.(monitoringId)
  }

  const handleSceneClick = (sceneId: string) => {
    onSceneClick?.(sceneId)
  }

  const handleZoomToAOI = (geometry: string, e: React.MouseEvent) => {
    e.stopPropagation()
    onZoomToAOI?.(geometry)
  }

  const isEmpty = aois.length === 0 && scenes.length === 0

  if (isEmpty) {
    return null
  }

  return (
    <Box
      position="absolute"
      right={0}
      bottom={0}
      top={0}
      width={{ base: "100%", md: "360px" }}
      height="100%"
      maxH="100%"
      bg="white"
      borderRadius="0"
      borderLeftWidth={1}
      borderColor="gray.200"
      boxShadow="0 -4px 12px rgba(0, 0, 0, 0.1)"
      zIndex={1000}
      overflowY="auto"
    >
      <VStack align="stretch" gap={0} h="full">
        <HStack
          justify="space-between"
          align="center"
          p={4}
          borderBottomWidth={1}
          borderColor="gray.200"
          bg="gray.50"
          borderRadius={{ base: "16px 16px 0 0", md: "lg lg 0 0" }}
        >
          <Text fontSize="md" fontWeight="bold" color="gray.800">
            Map Information
          </Text>
          <IconButton
            aria-label="Close panel"
            size="sm"
            variant="ghost"
            onClick={onClose}
          >
            <FiX />
          </IconButton>
        </HStack>

        <VStack align="stretch" gap={4} p={4}>
          {aois.length > 0 && (
            <VStack align="stretch" gap={2}>
              <Text
                fontSize="xs"
                fontWeight="semibold"
                color="gray.600"
                textTransform="uppercase"
                letterSpacing="wide"
              >
                Monitoring Areas ({aois.length})
              </Text>
              <VStack align="stretch" gap={0}>
                {aois.map((aoi, index) => (
                  <VStack
                    key={aoi.id}
                    align="stretch"
                    gap={1}
                    py={2}
                    px={2}
                    borderTopWidth={index > 0 ? 1 : 0}
                    borderColor="gray.200"
                    cursor={onAOIClick ? "pointer" : "default"}
                    borderRadius="md"
                    _hover={onAOIClick ? { bg: "gray.50" } : {}}
                    onClick={
                      onAOIClick
                        ? () => handleAOIClick(aoi.monitoringId)
                        : undefined
                    }
                  >
                    <VStack align="stretch" gap={1}>
                      <VStack align="stretch" gap={0}>
                        <Text
                          fontSize="sm"
                          fontWeight="semibold"
                          color="gray.800"
                        >
                          {aoi.name}
                        </Text>
                        {aoi.name !== aoi.monitoringName && (
                          <Text fontSize="xs" color="gray.500">
                            {aoi.monitoringName}
                          </Text>
                        )}
                      </VStack>
                      <HStack>
                        <Box
                          px={2}
                          py={0.5}
                          borderRadius="full"
                          bg={aoi.active ? "green.50" : "gray.100"}
                          color={aoi.active ? "green.600" : "gray.600"}
                          fontSize="xs"
                          fontWeight="medium"
                        >
                          ● {aoi.active ? "Active" : "Inactive"}
                        </Box>
                      </HStack>
                    </VStack>
                    <HStack justify="space-between" align="center">
                      <Text fontSize="xs" color="gray.600">
                        {formatMonitoringType(aoi.monitoringType)}
                      </Text>
                      {onZoomToAOI && aoi.geometry && (
                        <Button
                          size="xs"
                          variant="ghost"
                          colorPalette="blue"
                          onClick={(e) => handleZoomToAOI(aoi.geometry, e)}
                        >
                          <FiMapPin />
                          Zoom To
                        </Button>
                      )}
                    </HStack>
                  </VStack>
                ))}
              </VStack>
            </VStack>
          )}

          {scenes.length > 0 && (
            <VStack
              align="stretch"
              gap={2}
              borderTopWidth={aois.length > 0 ? 2 : 0}
              borderColor="gray.200"
              pt={aois.length > 0 ? 2 : 0}
            >
              <Text
                fontSize="xs"
                fontWeight="semibold"
                color="gray.600"
                textTransform="uppercase"
                letterSpacing="wide"
              >
                Scenes ({scenes.length})
              </Text>
              <VStack align="stretch" gap={0}>
                {scenes.map((scene, index) => (
                  <Box
                    key={scene.id}
                    px={2}
                    borderTopWidth={index > 0 ? 1 : 0}
                    borderColor="gray.200"
                    borderRadius="md"
                    _hover={onSceneClick ? { bg: "gray.50" } : {}}
                  >
                    <SceneItem
                      scene={scene}
                      onClick={
                        onSceneClick
                          ? () => handleSceneClick(scene.id)
                          : undefined
                      }
                    />
                  </Box>
                ))}
              </VStack>
            </VStack>
          )}
        </VStack>
      </VStack>
    </Box>
  )
}
