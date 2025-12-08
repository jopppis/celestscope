import { Box } from "@chakra-ui/react"

interface MapControlsProps {
  showAOIs: boolean
  showScenes: boolean
  onToggleAOIs: (show: boolean) => void
  onToggleScenes: (show: boolean) => void
  onZoomToAOIs?: (active: boolean) => void
  onZoomToScenes?: (status: "processed" | "unprocessed" | "alert") => void
  hideSceneControls?: boolean
}

const MapControls = ({
  showAOIs,
  showScenes,
  onToggleAOIs,
  onToggleScenes,
  onZoomToAOIs,
  onZoomToScenes,
  hideSceneControls = false,
}: MapControlsProps) => {
  return (
    <Box
      position="absolute"
      bottom="4"
      left="4"
      bg="white"
      _dark={{ bg: "gray.800" }}
      p="3"
      borderRadius="md"
      boxShadow="lg"
      zIndex="1"
      minW="200px"
    >
      <Box display="flex" flexDirection="column" gap="2">
        <Box display="flex" alignItems="center">
          <Box display="flex" alignItems="center" gap="2" w="80px">
            <input
              type="checkbox"
              id="show-aois"
              checked={showAOIs}
              onChange={(e) => onToggleAOIs(e.target.checked)}
              style={{ cursor: "pointer" }}
            />
            <label
              htmlFor="show-aois"
              style={{ fontSize: "13px", cursor: "pointer" }}
            >
              AOIs
            </label>
          </Box>
          <Box display="flex" alignItems="center" gap="1.5">
            <Box
              w="16px"
              h="2px"
              bg="#22c55e"
              cursor="pointer"
              title="Zoom to active AOIs"
              onClick={() => onZoomToAOIs?.(true)}
              _hover={{ opacity: 0.7 }}
            />
            <Box
              w="16px"
              h="2px"
              bg="#6b7280"
              cursor="pointer"
              title="Zoom to inactive AOIs"
              onClick={() => onZoomToAOIs?.(false)}
              _hover={{ opacity: 0.7 }}
            />
          </Box>
        </Box>
        {!hideSceneControls && (
          <Box display="flex" alignItems="center">
            <Box display="flex" alignItems="center" gap="2" w="80px">
              <input
                type="checkbox"
                id="show-scenes"
                checked={showScenes}
                onChange={(e) => onToggleScenes(e.target.checked)}
                style={{ cursor: "pointer" }}
              />
              <label
                htmlFor="show-scenes"
                style={{ fontSize: "13px", cursor: "pointer" }}
              >
                Scenes
              </label>
            </Box>
            <Box display="flex" alignItems="center" gap="1.5">
              <Box
                cursor="pointer"
                title="Zoom to processed scenes"
                onClick={() => onZoomToScenes?.("processed")}
                _hover={{ opacity: 0.7 }}
              >
                <svg
                  width="16"
                  height="2"
                  style={{ overflow: "visible" }}
                  aria-hidden="true"
                >
                  <line
                    x1="0"
                    y1="1"
                    x2="16"
                    y2="1"
                    stroke="#22c55e"
                    strokeWidth="2"
                    strokeDasharray="3,2"
                  />
                </svg>
              </Box>
              <Box
                cursor="pointer"
                title="Zoom to unprocessed scenes"
                onClick={() => onZoomToScenes?.("unprocessed")}
                _hover={{ opacity: 0.7 }}
              >
                <svg
                  width="16"
                  height="2"
                  style={{ overflow: "visible" }}
                  aria-hidden="true"
                >
                  <line
                    x1="0"
                    y1="1"
                    x2="16"
                    y2="1"
                    stroke="#eab308"
                    strokeWidth="2"
                    strokeDasharray="3,2"
                  />
                </svg>
              </Box>
              <Box
                cursor="pointer"
                title="Zoom to alert scenes"
                onClick={() => onZoomToScenes?.("alert")}
                _hover={{ opacity: 0.7 }}
              >
                <svg
                  width="16"
                  height="2"
                  style={{ overflow: "visible" }}
                  aria-hidden="true"
                >
                  <line
                    x1="0"
                    y1="1"
                    x2="16"
                    y2="1"
                    stroke="#ef4444"
                    strokeWidth="2"
                    strokeDasharray="3,2"
                  />
                </svg>
              </Box>
            </Box>
          </Box>
        )}
      </Box>
    </Box>
  )
}

export default MapControls
