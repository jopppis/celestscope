import { Box, Button, Flex, Heading, Input, Textarea, VStack, Text } from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { area } from "@turf/turf"
import MapboxDraw from "@mapbox/mapbox-gl-draw"
import "@mapbox/mapbox-gl-draw/dist/mapbox-gl-draw.css"
import maplibregl from "maplibre-gl"
import type { Map } from "maplibre-gl"
import { useEffect, useMemo, useState } from "react"
import { useForm } from "react-hook-form"
import { AoisService, MonitoringsService, MonitoringTypesService } from "@/client"
import { toaster } from "@/components/ui/toaster"
import {
  DrawerBody,
  DrawerCloseTrigger,
  DrawerContent,
  DrawerFooter,
  DrawerHeader,
  DrawerRoot
} from "@/components/ui/drawer"
import { Field } from "@/components/ui/field"
import { Radio, RadioGroup } from "@/components/ui/radio"

interface MonitoringWizardProps {
  isOpen: boolean
  onClose: () => void
  map: Map | null
}

interface MonitoringFormData {
  name: string
  description: string
  monitoring_type: string
  monitoring_definition: string
}

const MonitoringWizard = ({ isOpen, onClose, map }: MonitoringWizardProps) => {
  const [step, setStep] = useState(0)
  const [drawnGeometry, setDrawnGeometry] = useState<GeoJSON.Feature | null>(null)
  const [drawnArea, setDrawnArea] = useState<number>(0)
  const [draw, setDraw] = useState<MapboxDraw | null>(null)
  const [shouldResetOnClose, setShouldResetOnClose] = useState(false)
  const queryClient = useQueryClient()

  const {
    register,
    handleSubmit,
    formState: { errors },
    watch,
    setValue,
    reset,
  } = useForm<MonitoringFormData>({
    defaultValues: {
      name: "",
      description: "",
      monitoring_type: "natural_language",
      monitoring_definition: "",
    },
  })

  const selectedType = watch("monitoring_type")

  const { data: monitoringTypes, isLoading: typesLoading } = useQuery({
    queryKey: ["monitoringTypes"],
    queryFn: () => MonitoringTypesService.listMonitoringTypes(),
  })

  const createMonitoringMutation = useMutation({
    mutationFn: (data: MonitoringFormData) =>
      MonitoringsService.createMonitoring({
        requestBody: {
          name: data.name,
          description: data.description,
          monitoring_type: data.monitoring_type,
          monitoring_definition: data.monitoring_definition,
          active: true,
        },
      }),
    onSuccess: async (monitoring) => {
      if (drawnGeometry) {
        try {
          const wkt = geojsonToWKT(drawnGeometry.geometry as GeoJSON.Polygon)
          await AoisService.createAoi({
            monitoringId: monitoring.id,
            requestBody: {
              monitoring_id: monitoring.id,
              geometry_wkt: wkt,
            },
          })

          toaster.create({
            title: "Monitoring created successfully",
            type: "success",
          })

          queryClient.invalidateQueries({ queryKey: ["monitorings"] })

          if (map) {
            const bounds = new maplibregl.LngLatBounds()
            const coords = (drawnGeometry.geometry as GeoJSON.Polygon).coordinates[0]
            for (const coord of coords) {
              bounds.extend(coord as [number, number])
            }
            map.fitBounds(bounds, { padding: 50 })
          }

          setShouldResetOnClose(true)
          handleClose()
        } catch (error) {
          toaster.create({
            title: "Failed to create AOI",
            description: error instanceof Error ? error.message : "Unknown error",
            type: "error",
          })
        }
      }
    },
    onError: (error) => {
      toaster.create({
        title: "Failed to create monitoring",
        description: error instanceof Error ? error.message : "Unknown error",
        type: "error",
      })
    },
  })

  useEffect(() => {
    if (!map || !isOpen) return

    const drawInstance = new MapboxDraw({
      displayControlsDefault: false,
      controls: {
        polygon: true,
        trash: true,
      },
      defaultMode: "draw_polygon",
    })

    map.addControl(drawInstance as unknown as maplibregl.IControl, "top-left")
    setDraw(drawInstance)

    const handleCreate = (e: { features: GeoJSON.Feature[] }) => {
      if (e.features.length > 0) {
        const feature = e.features[0]
        setDrawnGeometry(feature)
        calculateArea(feature)
        if (step === 0) {
          setStep(1)
        }
      }
    }

    const handleUpdate = (e: { features: GeoJSON.Feature[] }) => {
      if (e.features.length > 0) {
        const feature = e.features[0]
        setDrawnGeometry(feature)
        calculateArea(feature)
      }
    }

    const handleDelete = () => {
      setDrawnGeometry(null)
      setDrawnArea(0)
      if (step > 0) {
        setStep(0)
      }
    }

    map.on("draw.create", handleCreate as never)
    map.on("draw.update", handleUpdate as never)
    map.on("draw.delete", handleDelete as never)

    return () => {
      if (map && drawInstance) {
        map.off("draw.create", handleCreate as never)
        map.off("draw.update", handleUpdate as never)
        map.off("draw.delete", handleDelete as never)
        map.removeControl(drawInstance as unknown as maplibregl.IControl)
      }
    }
  }, [map, isOpen])

  const calculateArea = (feature: GeoJSON.Feature) => {
    if (feature.geometry.type === "Polygon") {
      const areaInSquareMeters = area(feature)
      const areaInSquareKm = areaInSquareMeters / 1_000_000
      setDrawnArea(areaInSquareKm)
    }
  }

  const handleClose = () => {
    if (shouldResetOnClose) {
      setStep(0)
      setDrawnGeometry(null)
      setDrawnArea(0)
      reset()
      if (draw) {
        draw.deleteAll()
      }
      setShouldResetOnClose(false)
    }
    onClose()
  }

  const handleCancel = () => {
    setShouldResetOnClose(true)
    handleClose()
  }

  const handleNext = () => {
    if (step === 0) {
      if (!drawnGeometry) {
        toaster.create({
          title: "Please draw an Area of Interest on the map",
          type: "error",
        })
        return
      }
      if (drawnArea > 1000) {
        toaster.create({
          title: "Area too large",
          description: "Maximum area is 1000 sq km",
          type: "error",
        })
        return
      }
    } else if (step === 1) {
      if (!watch("name")) {
        toaster.create({
          title: "Name is required",
          type: "error",
        })
        return
      }
    } else if (step === 2) {
      if (!watch("monitoring_type")) {
        toaster.create({
          title: "Monitoring type is required",
          type: "error",
        })
        return
      }
      const requiresDefinition = monitoringTypes?.data.find(
        (t) => t.type === watch("monitoring_type")
      )?.requires_definition
      if (requiresDefinition && !watch("monitoring_definition")) {
        toaster.create({
          title: "Monitoring definition is required for this type",
          type: "error",
        })
        return
      }
    }
    setStep((prev) => prev + 1)
  }

  const handleBack = () => {
    setStep((prev) => prev - 1)
  }

  const onSubmit = (data: MonitoringFormData) => {
    if (!drawnGeometry) {
      toaster.create({
        title: "No geometry drawn",
        type: "error",
      })
      return
    }
    createMonitoringMutation.mutate(data)
  }

  const selectedTypeInfo = useMemo(
    () => monitoringTypes?.data.find((t) => t.type === selectedType),
    [monitoringTypes, selectedType]
  )

  return (
    <DrawerRoot open={isOpen} size="md">
      <DrawerContent>
        <DrawerHeader>
          <Heading size="lg">Create New Monitoring</Heading>
          <Text color="gray.500" fontSize="sm">
            Step {step + 1} of 4
          </Text>
        </DrawerHeader>
        <DrawerCloseTrigger onClick={handleCancel} />

        <DrawerBody>
          <form id="monitoring-form" onSubmit={handleSubmit(onSubmit)}>
            {step === 0 && (
              <VStack gap={4} align="stretch">
                <Box>
                  <Text fontWeight="medium" mb={2}>
                    Draw Area of Interest
                  </Text>
                  <Text fontSize="sm" color="gray.500" mb={4}>
                    Use the polygon tool on the map to draw the area you want to monitor.
                    Maximum area: 1000 sq km.
                  </Text>

                  {drawnGeometry && (
                    <Box
                      p={3}
                      bg={drawnArea > 1000 ? "red.50" : "green.50"}
                      _dark={{
                        bg: drawnArea > 1000 ? "red.900" : "green.900",
                      }}
                      borderRadius="md"
                    >
                      <Text fontWeight="medium">
                        Area: {drawnArea.toFixed(2)} sq km
                      </Text>
                      {drawnArea > 1000 && (
                        <Text fontSize="sm" color="red.600" _dark={{ color: "red.300" }}>
                          Area exceeds maximum limit of 1000 sq km
                        </Text>
                      )}
                    </Box>
                  )}

                  {!drawnGeometry && (
                    <Box p={3} bg="gray.50" _dark={{ bg: "gray.800" }} borderRadius="md">
                      <Text fontSize="sm" color="gray.500">
                        No area drawn yet. Use the polygon tool on the map to draw an area.
                      </Text>
                    </Box>
                  )}
                </Box>
              </VStack>
            )}

            {step === 1 && (
              <VStack gap={4} align="stretch">
                <Field
                  label="Monitoring Name"
                  required
                  invalid={!!errors.name}
                  errorText={errors.name?.message}
                >
                  <Input
                    {...register("name", {
                      required: "Name is required",
                      minLength: { value: 3, message: "Name must be at least 3 characters" },
                    })}
                    placeholder="e.g., Forest Change Detection"
                  />
                </Field>

                <Field label="Description" invalid={!!errors.description}>
                  <Textarea
                    {...register("description")}
                    placeholder="Describe what you want to monitor..."
                    rows={4}
                  />
                </Field>
              </VStack>
            )}

            {step === 2 && (
              <VStack gap={4} align="stretch">
                <Field
                  label="Monitoring Type"
                  required
                  helperText="Select the type of monitoring you want to perform"
                >
                  {typesLoading ? (
                    <Text>Loading monitoring types...</Text>
                  ) : (
                    <RadioGroup
                      value={watch("monitoring_type")}
                      onValueChange={(e) => setValue("monitoring_type", e.value)}
                    >
                      <VStack align="stretch" gap={3}>
                        {monitoringTypes?.data.map((type) => (
                          <Radio key={type.type} value={type.type}>
                            <Box>
                              <Text fontWeight="medium">{type.name}</Text>
                              <Text fontSize="sm" color="gray.500">
                                {type.description}
                              </Text>
                            </Box>
                          </Radio>
                        ))}
                      </VStack>
                    </RadioGroup>
                  )}
                </Field>

                {selectedTypeInfo?.requires_definition && (
                  <Field
                    label="Monitoring Definition"
                    required
                    invalid={!!errors.monitoring_definition}
                    helperText="Describe in natural language what changes you want to detect"
                  >
                    <Textarea
                      {...register("monitoring_definition", {
                        required: selectedTypeInfo?.requires_definition
                          ? "Definition is required for this monitoring type"
                          : false,
                      })}
                      placeholder="e.g., Detect any new buildings or construction activity"
                      rows={4}
                    />
                  </Field>
                )}
              </VStack>
            )}

            {step === 3 && (
              <VStack gap={4} align="stretch">
                <Heading size="md">Review and Confirm</Heading>

                <Box p={4} bg="gray.50" _dark={{ bg: "gray.800" }} borderRadius="md">
                  <VStack align="stretch" gap={3}>
                    <Box>
                      <Text fontWeight="medium" fontSize="sm" color="gray.500">
                        Name
                      </Text>
                      <Text>{watch("name")}</Text>
                    </Box>

                    {watch("description") && (
                      <Box>
                        <Text fontWeight="medium" fontSize="sm" color="gray.500">
                          Description
                        </Text>
                        <Text>{watch("description")}</Text>
                      </Box>
                    )}

                    <Box>
                      <Text fontWeight="medium" fontSize="sm" color="gray.500">
                        Monitoring Type
                      </Text>
                      <Text>{selectedTypeInfo?.name}</Text>
                    </Box>

                    {watch("monitoring_definition") && (
                      <Box>
                        <Text fontWeight="medium" fontSize="sm" color="gray.500">
                          Definition
                        </Text>
                        <Text>{watch("monitoring_definition")}</Text>
                      </Box>
                    )}

                    <Box>
                      <Text fontWeight="medium" fontSize="sm" color="gray.500">
                        Area of Interest
                      </Text>
                      <Text>{drawnArea.toFixed(2)} sq km</Text>
                    </Box>
                  </VStack>
                </Box>
              </VStack>
            )}
          </form>
        </DrawerBody>

        <DrawerFooter>
          <Flex justify="space-between" width="100%">
            <Button variant="outline" onClick={handleCancel}>
              Cancel
            </Button>
            <Flex gap={2}>
              {step > 0 && (
                <Button variant="outline" onClick={handleBack}>
                  Back
                </Button>
              )}
              {step < 3 ? (
                <Button onClick={handleNext}>Next</Button>
              ) : (
                <Button
                  type="submit"
                  form="monitoring-form"
                  loading={createMonitoringMutation.isPending}
                >
                  Create Monitoring
                </Button>
              )}
            </Flex>
          </Flex>
        </DrawerFooter>
      </DrawerContent>
    </DrawerRoot>
  )
}

function geojsonToWKT(geometry: GeoJSON.Polygon): string {
  const coordinates = geometry.coordinates[0]
  const points = coordinates.map((coord) => `${coord[0]} ${coord[1]}`).join(", ")
  return `POLYGON((${points}))`
}

export default MonitoringWizard
