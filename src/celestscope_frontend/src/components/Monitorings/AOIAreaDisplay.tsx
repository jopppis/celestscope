import { Box, Text } from "@chakra-ui/react"

interface AOIAreaDisplayProps {
  calculatedArea: string | null
  areaError: string | null
}

const AOIAreaDisplay = ({ calculatedArea, areaError }: AOIAreaDisplayProps) => {
  return (
    <Box
      p={3}
      bg={areaError ? "red.50" : "green.50"}
      _dark={{ bg: areaError ? "red.900" : "green.900" }}
      borderRadius="md"
    >
      <Text
        fontSize="sm"
        color={areaError ? "red.600" : "green.600"}
        _dark={{ color: areaError ? "red.300" : "green.300" }}
      >
        {areaError || `Area: ${calculatedArea}`}
      </Text>
    </Box>
  )
}

export default AOIAreaDisplay
