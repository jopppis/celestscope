import { AoisService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import { calculateFormattedArea, validateAOIArea } from "@/utils/monitoring"
import { Box, Button, HStack, Text, VStack } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import type { Feature, Polygon } from "geojson"
import { useState } from "react"
import { FaChevronDown, FaChevronUp, FaPlus, FaTimes } from "react-icons/fa"
import { type GeoJSONPolygon, stringify as geojsonToWkt } from "wellknown"
import AOIAreaDisplay from "./AOIAreaDisplay"
import DrawingInstructions from "./DrawingInstructions"

interface DrawingModeCardProps {
  monitoringId: string
  drawnGeometry: Feature<Polygon> | null
  onClose: () => void
}

const DrawingModeCard = ({
  monitoringId,
  drawnGeometry,
  onClose,
}: DrawingModeCardProps) => {
  const [showHints, setShowHints] = useState(true)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()

  const calculatedArea = calculateFormattedArea(drawnGeometry)
  const areaError = validateAOIArea(drawnGeometry)

  const createAOIMutation = useMutation({
    mutationFn: async () => {
      if (!drawnGeometry) {
        throw new Error("No geometry drawn")
      }

      const wkt = geojsonToWkt(
        drawnGeometry.geometry as unknown as GeoJSONPolygon
      )
      return await AoisService.createAoi({
        monitoringId: monitoringId,
        requestBody: {
          monitoring_id: monitoringId,
          geometry: wkt,
        },
      })
    },
    onSuccess: async () => {
      showSuccessToast("AOI added successfully.")
      // Invalidate and wait for queries to refetch
      await queryClient.invalidateQueries({ queryKey: ["aois", monitoringId] })
      await queryClient.invalidateQueries({
        queryKey: ["monitoring", monitoringId],
      })
      // Small delay to ensure map updates before closing drawing mode
      setTimeout(() => {
        onClose()
      }, 100)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  const canAdd = drawnGeometry !== null && !areaError

  return (
    <Box
      position="fixed"
      top="100px"
      left="50%"
      transform="translateX(-50%)"
      zIndex="1000"
      bg="white"
      _dark={{ bg: "gray.800" }}
      borderRadius="xl"
      boxShadow="xl"
      p={6}
      minW="400px"
      maxW="500px"
    >
      <VStack gap={4} align="stretch">
        <HStack justify="space-between" align="center">
          <Text fontWeight="semibold" fontSize="lg">
            Draw AOI
          </Text>
          <HStack gap={1}>
            <Button
              size="xs"
              variant="ghost"
              onClick={() => setShowHints(!showHints)}
              title={showHints ? "Hide hints" : "Show hints"}
            >
              {showHints ? <FaChevronUp /> : <FaChevronDown />}
            </Button>
            <Button size="xs" variant="ghost" onClick={onClose}>
              <FaTimes />
            </Button>
          </HStack>
        </HStack>

        {showHints && <DrawingInstructions />}

        {drawnGeometry && (
          <AOIAreaDisplay
            calculatedArea={calculatedArea}
            areaError={areaError}
          />
        )}

        <HStack gap={2} justify="space-between">
          <Button variant="ghost" onClick={onClose}>
            <FaTimes />
            Cancel
          </Button>
          <Button
            colorPalette="green"
            onClick={() => createAOIMutation.mutate()}
            loading={createAOIMutation.isPending}
            disabled={!canAdd}
          >
            <FaPlus />
            Add AOI
          </Button>
        </HStack>
      </VStack>
    </Box>
  )
}

export default DrawingModeCard
