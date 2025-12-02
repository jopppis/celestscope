import { Box } from "@chakra-ui/react"

interface MapControlsProps {
  showAOIs: boolean
  showScenes: boolean
  onToggleAOIs: (show: boolean) => void
  onToggleScenes: (show: boolean) => void
}

const MapControls = ({
  showAOIs,
  showScenes,
  onToggleAOIs,
  onToggleScenes,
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
    >
      <Box display="flex" flexDirection="column" gap="2">
        <Box display="flex" alignItems="center" gap="2">
          <input
            type="checkbox"
            id="show-aois"
            checked={showAOIs}
            onChange={(e) => onToggleAOIs(e.target.checked)}
            style={{ cursor: "pointer" }}
          />
          <label
            htmlFor="show-aois"
            style={{ fontSize: "14px", cursor: "pointer" }}
          >
            Monitoring AOIs
          </label>
        </Box>
        <Box display="flex" alignItems="center" gap="2">
          <input
            type="checkbox"
            id="show-scenes"
            checked={showScenes}
            onChange={(e) => onToggleScenes(e.target.checked)}
            style={{ cursor: "pointer" }}
          />
          <label
            htmlFor="show-scenes"
            style={{ fontSize: "14px", cursor: "pointer" }}
          >
            Scenes
          </label>
        </Box>
      </Box>
    </Box>
  )
}

export default MapControls
