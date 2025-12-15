import { Box } from "@chakra-ui/react"
import type { ScenePublicWithRelations } from "@/client"
import type { AOI } from "./MapLayers"

interface MapControlsProps {
  showAOIs: boolean
  showScenes: boolean
  onToggleAOIs: (show: boolean) => void
  onToggleScenes: (show: boolean) => void
  onZoomToAOIs?: (active: boolean) => void
  onZoomToScenes?: (status: "processed" | "unprocessed" | "alert") => void
  hideSceneControls?: boolean
  aois?: AOI[]
  scenes?: ScenePublicWithRelations[]
}

interface LegendButtonProps {
  color: string
  dashed?: boolean
  title: string
  onClick: () => void
}

const LegendButton = ({ color, dashed, title, onClick }: LegendButtonProps) => (
  <Box
    as="button"
    minW="44px"
    minH="44px"
    display="flex"
    alignItems="center"
    justifyContent="center"
    cursor="pointer"
    title={title}
    aria-label={title}
    onClick={onClick}
    _hover={{ bg: "blackAlpha.100", _dark: { bg: "whiteAlpha.100" } }}
    borderRadius="md"
  >
    {dashed ? (
      <svg
        width="20"
        height="4"
        style={{ overflow: "visible" }}
        aria-hidden="true"
      >
        <line
          x1="0"
          y1="2"
          x2="20"
          y2="2"
          stroke={color}
          strokeWidth="3"
          strokeDasharray="4,3"
        />
      </svg>
    ) : (
      <Box w="20px" h="4px" bg={color} borderRadius="sm" />
    )}
  </Box>
)

const MapControls = ({
  showAOIs,
  showScenes,
  onToggleAOIs,
  onToggleScenes,
  onZoomToAOIs,
  onZoomToScenes,
  hideSceneControls = false,
  aois = [],
  scenes = [],
}: MapControlsProps) => {
  const activeAOICount = aois.filter((aoi) => aoi.active).length
  const inactiveAOICount = aois.filter((aoi) => !aoi.active).length

  const processedSceneCount = scenes.filter(
    (scene) =>
      (scene.processed ?? false) && !scene.interpretation?.alert_triggered
  ).length
  const unprocessedSceneCount = scenes.filter(
    (scene) => !(scene.processed ?? false)
  ).length
  const alertSceneCount = scenes.filter(
    (scene) => scene.interpretation?.alert_triggered === true
  ).length

  return (
    <Box
      position="absolute"
      bottom={{ base: "50px", md: "4" }}
      left="4"
      bg="white"
      _dark={{ bg: "gray.800" }}
      p="2"
      borderRadius="md"
      boxShadow="lg"
      zIndex="1000"
    >
      <Box display="flex" flexDirection="column" gap="1">
        <Box display="flex" alignItems="center">
          <Box
            as="label"
            display="flex"
            alignItems="center"
            gap="2"
            minW="90px"
            minH="44px"
            px="2"
            cursor="pointer"
            _hover={{ bg: "blackAlpha.50", _dark: { bg: "whiteAlpha.50" } }}
            borderRadius="md"
          >
            <input
              type="checkbox"
              id="show-aois"
              checked={showAOIs}
              onChange={(e) => onToggleAOIs(e.target.checked)}
              style={{ cursor: "pointer", width: "18px", height: "18px" }}
            />
            <span style={{ fontSize: "14px" }}>AOIs</span>
          </Box>
          <Box display="flex" alignItems="center">
            {activeAOICount > 0 && (
              <LegendButton
                color="#22c55e"
                title="Zoom to active AOIs"
                onClick={() => onZoomToAOIs?.(true)}
              />
            )}
            {inactiveAOICount > 0 && (
              <LegendButton
                color="#6b7280"
                title="Zoom to inactive AOIs"
                onClick={() => onZoomToAOIs?.(false)}
              />
            )}
          </Box>
        </Box>
        {!hideSceneControls && (
          <Box display="flex" alignItems="center">
            <Box
              as="label"
              display="flex"
              alignItems="center"
              gap="2"
              minW="90px"
              minH="44px"
              px="2"
              cursor="pointer"
              _hover={{ bg: "blackAlpha.50", _dark: { bg: "whiteAlpha.50" } }}
              borderRadius="md"
            >
              <input
                type="checkbox"
                id="show-scenes"
                checked={showScenes}
                onChange={(e) => onToggleScenes(e.target.checked)}
                style={{ cursor: "pointer", width: "18px", height: "18px" }}
              />
              <span style={{ fontSize: "14px" }}>Scenes</span>
            </Box>
            <Box display="flex" alignItems="center">
              {processedSceneCount > 0 && (
                <LegendButton
                  color="#22c55e"
                  dashed
                  title="Zoom to processed scenes"
                  onClick={() => onZoomToScenes?.("processed")}
                />
              )}
              {unprocessedSceneCount > 0 && (
                <LegendButton
                  color="#eab308"
                  dashed
                  title="Zoom to unprocessed scenes"
                  onClick={() => onZoomToScenes?.("unprocessed")}
                />
              )}
              {alertSceneCount > 0 && (
                <LegendButton
                  color="#ef4444"
                  dashed
                  title="Zoom to alert scenes"
                  onClick={() => onZoomToScenes?.("alert")}
                />
              )}
            </Box>
          </Box>
        )}
      </Box>
    </Box>
  )
}

export default MapControls
