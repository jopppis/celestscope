import { Box, Button, HStack, Input, Text, VStack } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import type { Feature, Polygon } from "geojson"
import { useState } from "react"
import { FaChevronDown, FaChevronUp, FaPlus, FaTimes } from "react-icons/fa"
import { type GeoJSONPolygon, stringify as geojsonToWkt } from "wellknown"
import { AoisService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import { calculateFormattedArea, validateAOIArea } from "@/utils/monitoringArea"
import { Field } from "../ui/field"
import AOIAreaDisplay from "./AOIAreaDisplay"
import DrawingInstructions, {
  type DrawingToolMode,
} from "./DrawingInstructions"

interface DrawingModeCardProps {
  monitoringId: string
  monitoringName: string
  drawnGeometry: Feature<Polygon> | null
  drawingFeature: Feature<Polygon> | null
  onClose: () => void
  onFinalizeDrawing?: () => void
  drawingToolMode?: DrawingToolMode
}

const DrawingModeCard = ({
  monitoringId,
  monitoringName,
  drawnGeometry,
  drawingFeature,
  onClose,
  onFinalizeDrawing,
  drawingToolMode = "rectangle",
}: DrawingModeCardProps) => {
  const [isExpanded, setIsExpanded] = useState(true)
  const [aoiName, setAoiName] = useState("")
  const [nameError, setNameError] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()

  const activeFeature = drawingFeature || drawnGeometry

  /*
   * Calculate validation feature:
   * When drawing a polygon, the active feature includes the cursor position as a vertex.
   * This can cause the area to be invalid (too large) just by moving the mouse.
   * We want to validate the "committed" shape (excluding the cursor) for the Add button state.
   */
  let validationFeature = activeFeature
  if (
    drawingToolMode === "polygon" &&
    !drawnGeometry && // Still drawing
    activeFeature &&
    activeFeature.geometry.type === "Polygon" &&
    activeFeature.geometry.coordinates[0]?.length >= 4
  ) {
    const coords = activeFeature.geometry.coordinates[0]
    // Mapbox Draw polygon usually has [p1, ..., pn, cursor, p1]
    // We want to validate [p1, ..., pn, p1]
    // So we remove the 2nd to last point (cursor)
    const newCoords = [...coords]
    newCoords.splice(newCoords.length - 2, 1)

    validationFeature = {
      ...activeFeature,
      geometry: {
        ...activeFeature.geometry,
        coordinates: [newCoords],
      },
    }
  }

  const calculatedArea = calculateFormattedArea(activeFeature)
  const areaError = validateAOIArea(activeFeature) // For display (includes cursor feedback)
  const validationAreaError = validateAOIArea(validationFeature) // For button validation

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setAoiName(value)
    if (value.length > 100) {
      setNameError("AOI name must not exceed 100 characters")
    } else {
      setNameError(null)
    }
  }

  const createAOIMutation = useMutation({
    mutationFn: async (feature: Feature<Polygon>) => {
      const wkt = geojsonToWkt(feature.geometry as GeoJSONPolygon)
      return await AoisService.createAoi({
        monitoringId: monitoringId,
        requestBody: {
          monitoring_id: monitoringId,
          name: aoiName || monitoringName,
          geometry: wkt,
        },
      })
    },
    onSuccess: async () => {
      showSuccessToast("AOI added successfully.")
      await Promise.all([
        queryClient.refetchQueries({ queryKey: ["aois", monitoringId] }),
        queryClient.refetchQueries({ queryKey: ["monitoring", monitoringId] }),
      ])
      onClose()
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  // Button enable logic based on drawing mode
  const hasValidGeometry = drawnGeometry !== null

  let canAdd: boolean
  if (drawingToolMode === "rectangle") {
    // Rectangle mode: only allow when complete
    canAdd = hasValidGeometry && !validationAreaError && !nameError
  } else {
    // Polygon mode: allow with 3+ real points (5+ coords) OR complete geometry
    const hasEnoughPolygonPoints =
      validationFeature !== null &&
      validationFeature.geometry.coordinates[0]?.length >= 4 // 3 unique points + closing point
    canAdd =
      (hasValidGeometry || hasEnoughPolygonPoints) &&
      !validationAreaError &&
      !nameError
  }

  const handleAdd = () => {
    onFinalizeDrawing?.()
    if (validationFeature) {
      createAOIMutation.mutate(validationFeature)
    }
  }

  if (!isExpanded) {
    return (
      <Box
        position="fixed"
        bottom={{ base: "16px", md: "24px" }}
        left="50%"
        transform="translateX(-50%)"
        zIndex="1000"
        bg="white"
        _dark={{ bg: "gray.800" }}
        borderRadius="full"
        boxShadow="xl"
        px={4}
        py={2}
      >
        <HStack gap={3}>
          <Button size="sm" variant="ghost" onClick={onClose}>
            <FaTimes />
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setIsExpanded(true)}
            aria-label="Expand panel"
          >
            <FaChevronUp />
            Draw AOI
          </Button>
          <Button
            size="sm"
            colorPalette="green"
            onClick={handleAdd}
            loading={createAOIMutation.isPending}
            disabled={!canAdd}
          >
            <FaPlus />
            Add
          </Button>
        </HStack>
      </Box>
    )
  }

  return (
    <Box
      position="fixed"
      bottom={{ base: "16px", md: "24px" }}
      right={{ base: "16px", md: "24px" }}
      zIndex="1000"
      bg="white"
      _dark={{ bg: "gray.800" }}
      borderRadius="xl"
      boxShadow="xl"
      p={{ base: 3, md: 4 }}
      w={{ base: "calc(100% - 32px)", sm: "320px", md: "360px" }}
      maxW="400px"
    >
      <VStack gap={3} align="stretch">
        <HStack justify="space-between" align="center">
          <Text fontWeight="semibold" fontSize="md">
            Draw AOI
          </Text>
          <HStack gap={1}>
            <Button
              size="xs"
              variant="ghost"
              onClick={() => setIsExpanded(false)}
              aria-label="Minimize panel"
            >
              <FaChevronDown />
            </Button>
            <Button
              size="xs"
              variant="ghost"
              onClick={onClose}
              aria-label="Close drawing mode"
            >
              <FaTimes />
            </Button>
          </HStack>
        </HStack>

        <DrawingInstructions
          buttonLabel="Add AOI button"
          drawingToolMode={drawingToolMode}
        />

        <Field
          invalid={!!nameError}
          errorText={nameError || undefined}
          label="AOI Name"
          helperText="Leave empty to use monitoring name"
        >
          <Input
            size="sm"
            value={aoiName}
            onChange={handleNameChange}
            placeholder={monitoringName}
            maxLength={100}
          />
        </Field>

        {activeFeature && (
          <AOIAreaDisplay
            calculatedArea={calculatedArea}
            areaError={areaError}
          />
        )}

        <HStack gap={2} justify="space-between">
          <Button size="sm" variant="ghost" onClick={onClose}>
            <FaTimes />
            Cancel
          </Button>
          <Button
            size="sm"
            variant={"accent" as any}
            onClick={handleAdd}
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
