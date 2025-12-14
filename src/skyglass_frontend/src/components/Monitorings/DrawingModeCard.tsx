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
import { calculateFormattedArea, validateAOIArea } from "@/utils/monitoring"
import { Field } from "../ui/field"
import AOIAreaDisplay from "./AOIAreaDisplay"
import DrawingInstructions from "./DrawingInstructions"

interface DrawingModeCardProps {
  monitoringId: string
  monitoringName: string
  drawnGeometry: Feature<Polygon> | null
  onClose: () => void
}

const DrawingModeCard = ({
  monitoringId,
  monitoringName,
  drawnGeometry,
  onClose,
}: DrawingModeCardProps) => {
  const [showHints, setShowHints] = useState(true)
  const [aoiName, setAoiName] = useState("")
  const [nameError, setNameError] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()

  const calculatedArea = calculateFormattedArea(drawnGeometry)
  const areaError = validateAOIArea(drawnGeometry)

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
    mutationFn: async () => {
      if (!drawnGeometry) {
        throw new Error("No geometry drawn")
      }

      const wkt = geojsonToWkt(drawnGeometry.geometry as GeoJSONPolygon)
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

  const canAdd = drawnGeometry !== null && !areaError && !nameError

  return (
    <Box
      position="fixed"
      top={{ base: "80px", md: "100px" }}
      left="50%"
      transform="translateX(-50%)"
      zIndex="1000"
      bg="white"
      _dark={{ bg: "gray.800" }}
      borderRadius="xl"
      boxShadow="xl"
      p={{ base: 4, md: 6 }}
      w={{ base: "calc(100% - 32px)", sm: "400px", md: "450px" }}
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
              aria-label={showHints ? "Hide hints" : "Show hints"}
            >
              {showHints ? <FaChevronUp /> : <FaChevronDown />}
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

        {showHints && (
          <>
            <DrawingInstructions />

            <Field
              invalid={!!nameError}
              errorText={nameError || undefined}
              label="AOI Name"
              helperText="Leave empty to use monitoring name"
            >
              <Input
                value={aoiName}
                onChange={handleNameChange}
                placeholder={monitoringName}
                maxLength={100}
              />
            </Field>
          </>
        )}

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
