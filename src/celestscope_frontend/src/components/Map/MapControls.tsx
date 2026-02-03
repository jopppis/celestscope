import { Box } from "@chakra-ui/react"
import type { ScenePublicWithRelations_Output } from "@/client"
import type { AOI } from "./MapLayers"

interface MapControlsProps {
  showAOIs: boolean
  showScenes: boolean
  onToggleAOIs: (show: boolean) => void
  onToggleScenes: (show: boolean) => void
  hideSceneControls?: boolean
  aois?: AOI[]
  scenes?: ScenePublicWithRelations_Output[]
  showSatelliteImagery?: boolean
  onToggleSatelliteImagery?: (show: boolean) => void
  satelliteImagerySceneId?: string | null
}

interface LegendIndicatorProps {
  color: string
  dashed?: boolean
}

const LegendIndicator = ({ color, dashed }: LegendIndicatorProps) => (
  <Box display="flex" alignItems="center" justifyContent="center">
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
  hideSceneControls = false,
  aois = [],
  scenes = [],
  showSatelliteImagery = false,
  onToggleSatelliteImagery,
  satelliteImagerySceneId,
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
      bottom={{ base: "8px", md: "3" }} // Closer to bottom on mobile
      left="3"
      bg="rgba(255, 255, 255, 0.55)" // Slightly transparent
      _dark={{ bg: "rgba(26, 32, 44, 0.55)" }} // Dark mode transparency
      p="2"
      borderRadius="md"
      boxShadow="lg"
      zIndex="1000"
    >
      <Box display="flex" flexDirection="column" gap="1">
        <Box
          as="label"
          display="flex"
          alignItems="center"
          gap="2"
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
          <Box display="flex" alignItems="center" gap="1" ml="1">
            {activeAOICount > 0 && <LegendIndicator color="#22c55e" />}
            {inactiveAOICount > 0 && <LegendIndicator color="#6b7280" />}
          </Box>
        </Box>
        {!hideSceneControls && (
          <Box
            as="label"
            display="flex"
            alignItems="center"
            gap="2"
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
            <Box display="flex" alignItems="center" gap="1" ml="1">
              {processedSceneCount > 0 && (
                <LegendIndicator color="#22c55e" dashed />
              )}
              {unprocessedSceneCount > 0 && (
                <LegendIndicator color="#eab308" dashed />
              )}
              {alertSceneCount > 0 && (
                <LegendIndicator color="#ef4444" dashed />
              )}
            </Box>
          </Box>
        )}
        {satelliteImagerySceneId && onToggleSatelliteImagery && (
          <Box
            as="label"
            display="flex"
            alignItems="center"
            gap="2"
            minH="44px"
            px="2"
            cursor="pointer"
            _hover={{ bg: "blackAlpha.50", _dark: { bg: "whiteAlpha.50" } }}
            borderRadius="md"
          >
            <input
              type="checkbox"
              id="show-satellite-imagery"
              checked={showSatelliteImagery}
              onChange={(e) => onToggleSatelliteImagery(e.target.checked)}
              style={{ cursor: "pointer", width: "18px", height: "18px" }}
            />
            <span style={{ fontSize: "14px" }}>Satellite Image</span>
            <Box display="flex" alignItems="center" gap="1" ml="1">
              <Box
                w="16px"
                h="16px"
                bg="linear-gradient(135deg, #3b82f6 25%, #10b981 50%, #eab308 75%)"
                borderRadius="sm"
                border="1px solid"
                borderColor="gray.400"
              />
            </Box>
          </Box>
        )}
      </Box>
    </Box>
  )
}

export default MapControls
