import { Box, Text, useBreakpointValue, VStack } from "@chakra-ui/react"
import { MAX_AOI_AREA_SQ_KM } from "@/utils/monitoring"

export type DrawingToolMode = "polygon" | "rectangle"

interface DrawingInstructionsProps {
  drawingToolMode?: DrawingToolMode
}

const DrawingInstructions = ({
  drawingToolMode = "rectangle",
}: DrawingInstructionsProps) => {
  const isPolygonMode = drawingToolMode === "polygon"
  const isDesktop = useBreakpointValue({ base: false, md: true })

  return (
    <VStack align="stretch" gap={3}>
      <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
        Draw an area on the map to define the monitored location.
      </Text>
      <Box p={3} bg="blue.50" _dark={{ bg: "blue.900" }} borderRadius="md">
        <VStack align="stretch" gap={2}>
          {isPolygonMode && (
            <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
              • Click on the map to add points to polygon
            </Text>
          )}
          {isPolygonMode && (
            <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
              • Finish drawing the polygon by clicking on the first vertex
              {isDesktop ? " or pressing Enter" : ""}
            </Text>
          )}
          <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
            • Maximum monitored area: {MAX_AOI_AREA_SQ_KM} km²
          </Text>
          <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
            • More AOIs can be added to monitoring later
          </Text>
        </VStack>
      </Box>
    </VStack>
  )
}

export default DrawingInstructions
