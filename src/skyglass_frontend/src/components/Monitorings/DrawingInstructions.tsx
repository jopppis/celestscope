import { Box, Text, VStack } from "@chakra-ui/react"
import { MAX_AOI_AREA_SQ_KM } from "@/utils/monitoring"

interface DrawingInstructionsProps {
  buttonLabel?: string
}

const DrawingInstructions = ({
  buttonLabel = "the button",
}: DrawingInstructionsProps) => {
  return (
    <VStack align="stretch" gap={3}>
      <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
        Draw a polygon or rectangle on the map to define your monitoring area.
      </Text>
      <Box p={3} bg="blue.50" _dark={{ bg: "blue.900" }} borderRadius="md">
        <VStack align="stretch" gap={2}>
          <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
            • Click on the map to add points to polygon or to draw a rectangle
          </Text>
          <Text fontSize="sm" color="blue.700" _dark={{ color: "blue.300" }}>
            • Finish drawing the polygon by click on the first vertex, pressing
            Enter or clicking {buttonLabel}
          </Text>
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
