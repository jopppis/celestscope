import {
  Box,
  Button,
  HStack,
  Input,
  NativeSelectField,
  NativeSelectRoot,
  Stack,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import type { Feature, Polygon } from "geojson"
import { useEffect, useState } from "react"
import { Controller, useForm } from "react-hook-form"
import {
  FaChevronDown,
  FaChevronLeft,
  FaChevronRight,
  FaChevronUp,
  FaTimes,
} from "react-icons/fa"
import { type GeoJSONPolygon, stringify as geojsonToWkt } from "wellknown"
import {
  AoisService,
  type MonitoringCreate,
  MonitoringsService,
  type MonitoringType,
  type MonitoringTypePublic,
  MonitoringTypesService,
  type NotificationFrequency,
} from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useAuth from "@/hooks/useAuth"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  getTodayDateFormat,
  MIN_DEFINITION_LENGTH,
  MIN_NAME_LENGTH,
  START_TIME_LIMIT_FREE_DAYS,
  START_TIME_LIMIT_PRO_DAYS,
} from "@/utils/monitoring"
import { calculateFormattedArea, validateAOIArea } from "@/utils/monitoringArea"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "../ui/dialog"
import { Field } from "../ui/field"
import { Radio, RadioGroup } from "../ui/radio"
import AOIAreaDisplay from "./AOIAreaDisplay"
import DrawingInstructions from "./DrawingInstructions"

interface WizardFormData {
  name: string
  description: string
  monitoring_type: MonitoringType
  monitoring_definition: string
  aoi_name: string
  max_cloud_cover: number | null | undefined
  monitoring_start_time: string | null | undefined
  email_notifications_enabled: boolean | null
  notification_frequency: NotificationFrequency | null
}

interface CreateMonitoringWizardProps {
  isOpen: boolean
  onOpenChange: (open: boolean) => void
  drawnGeometry: Feature<Polygon> | null
  drawingFeature: Feature<Polygon> | null
  onDrawingModeChange: (enabled: boolean) => void
  onClose: () => void
}

const STEPS = ["Basic Info", "Monitoring Type", "Draw AOI", "Review"]

const getInitialValues = (): WizardFormData => ({
  name: "",
  description: "",
  monitoring_type: "natural_language",
  monitoring_definition: "",
  aoi_name: "",
  max_cloud_cover: 50,
  monitoring_start_time: getTodayDateFormat(),
  email_notifications_enabled: null,
  notification_frequency: null,
})

const CreateMonitoringWizard = ({
  isOpen,
  onOpenChange,
  drawnGeometry,
  drawingFeature,
  onDrawingModeChange,
  onClose,
}: CreateMonitoringWizardProps) => {
  const [currentStep, setCurrentStep] = useState(0)
  const [areaError, setAreaError] = useState<string | null>(null)
  const [showAdvanced, setShowAdvanced] = useState(false)

  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const { user: currentUser } = useAuth()

  const {
    register,
    handleSubmit,
    control,
    watch,
    reset,
    trigger,
    formState: { errors },
  } = useForm<WizardFormData>({
    mode: "onChange",
    reValidateMode: "onChange",
    defaultValues: getInitialValues(),
  })

  const { data: monitoringTypes } = useQuery({
    queryKey: ["monitoringTypes"],
    queryFn: MonitoringTypesService.listMonitoringTypes,
  })

  const selectedType = watch("monitoring_type")
  const selectedTypeInfo = monitoringTypes?.data.find(
    (t: MonitoringTypePublic) => t.type === selectedType
  )

  const createMonitoringMutation = useMutation({
    mutationFn: async (data: WizardFormData) => {
      if (!currentUser?.id) {
        throw new Error("User not authenticated. Please log in again.")
      }
      if (!drawnGeometry) {
        throw new Error(
          "No area of interest drawn. Please go back and draw an AOI."
        )
      }

      const monitoringData: MonitoringCreate = {
        name: data.name,
        description: data.description || null,
        monitoring_type: data.monitoring_type,
        monitoring_definition: selectedTypeInfo?.requires_definition
          ? data.monitoring_definition
          : null,
        active: true,
        user_id: currentUser.id,
        max_cloud_cover: data.max_cloud_cover ?? 50,
        monitoring_start_time: data.monitoring_start_time
          ? (() => {
              const [y, m, d] = data.monitoring_start_time
                .split("-")
                .map(Number)
              return new Date(y, m - 1, d).toISOString()
            })()
          : null,
        email_notifications_enabled: data.email_notifications_enabled,
        notification_frequency: data.notification_frequency,
      }

      const monitoring = await MonitoringsService.createMonitoring({
        requestBody: monitoringData,
      })

      const wkt = geojsonToWkt(
        drawnGeometry.geometry as unknown as GeoJSONPolygon
      )
      await AoisService.createAoi({
        monitoringId: monitoring.id,
        requestBody: {
          monitoring_id: monitoring.id,
          name: data.aoi_name || data.name,
          geometry: wkt,
        },
      })

      return monitoring
    },
    onSuccess: () => {
      showSuccessToast("Monitoring created successfully.")
      handleClose()
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({
        predicate: (query) =>
          query.queryKey[0] === "monitoring" ||
          query.queryKey[0] === "monitorings" ||
          query.queryKey[0] === "monitoringsSummary" ||
          query.queryKey[0] === "userStats",
      })
    },
  })

  const handleClose = () => {
    onOpenChange(false)
    setCurrentStep(0)
    setAreaError(null)
    onClose()
    reset(getInitialValues())
  }

  useEffect(() => {
    const activeFeature = drawingFeature || drawnGeometry
    const error = validateAOIArea(activeFeature)
    setAreaError(error)
  }, [drawingFeature, drawnGeometry])

  useEffect(() => {
    if (isOpen) {
      reset(getInitialValues())
    }
  }, [isOpen, reset])

  useEffect(() => {
    onDrawingModeChange(isOpen && currentStep === 2)
  }, [isOpen, currentStep, onDrawingModeChange])

  const canProceed = () => {
    switch (currentStep) {
      case 0:
        return (
          watch("name").trim().length >= MIN_NAME_LENGTH &&
          watch("name").length <= 100 &&
          !errors.name &&
          !errors.max_cloud_cover
        )
      case 1:
        if (selectedTypeInfo?.requires_definition) {
          return (
            watch("monitoring_definition").trim().length >=
              MIN_DEFINITION_LENGTH && !errors.monitoring_definition
          )
        }
        return true
      case 2:
        return drawnGeometry !== null && !areaError && !errors.aoi_name
      case 3:
        return true
      default:
        return false
    }
  }

  const handleNext = () => {
    if (currentStep < STEPS.length - 1) {
      setCurrentStep(currentStep + 1)
    }
  }

  const handleBack = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1)
    }
  }

  const onSubmit = (data: WizardFormData) => {
    createMonitoringMutation.mutate(data)
  }

  const formValues = watch()
  const activeFeature = drawingFeature || drawnGeometry
  const calculatedArea = calculateFormattedArea(activeFeature)

  const isDrawingStep = currentStep === 2
  const showModal = isOpen && !isDrawingStep

  return (
    <>
      <DialogRoot
        size="lg"
        placement="center"
        open={showModal}
        onOpenChange={({ open }) => {
          if (!open && !isDrawingStep) handleClose()
        }}
      >
        <DialogContent bg="bg" _dark={{ bg: "gray.800" }}>
          <DialogHeader>
            <DialogTitle>Create New Monitoring</DialogTitle>
          </DialogHeader>

          <DialogBody>
            <VStack gap={4} align="stretch">
              <HStack gap={2} justify="center" mb={4}>
                {STEPS.map((step, idx) => (
                  <HStack key={step} gap={1}>
                    <Box
                      w="8"
                      h="8"
                      borderRadius="full"
                      bg={
                        idx < currentStep
                          ? "green.500"
                          : idx === currentStep
                            ? "blue.500"
                            : "bg.muted"
                      }
                      color={idx <= currentStep ? "white" : "fg.muted"}
                      display="flex"
                      alignItems="center"
                      justifyContent="center"
                      fontWeight="bold"
                      fontSize="sm"
                    >
                      {idx + 1}
                    </Box>
                    {idx < STEPS.length - 1 && (
                      <Box
                        w="6"
                        h="1"
                        bg={idx < currentStep ? "green.500" : "bg.muted"}
                      />
                    )}
                  </HStack>
                ))}
              </HStack>

              <Text fontWeight="semibold" fontSize="lg" mb={2}>
                {STEPS[currentStep]}
              </Text>

              {currentStep === 0 && (
                <VStack gap={4} align="stretch">
                  <Field
                    required
                    invalid={!!errors.name}
                    errorText={errors.name?.message}
                    label="Monitoring Name"
                  >
                    <Controller
                      name="name"
                      control={control}
                      rules={{
                        required: "Name is required",
                        minLength: {
                          value: MIN_NAME_LENGTH,
                          message: `Name must be at least ${MIN_NAME_LENGTH} characters`,
                        },
                        maxLength: {
                          value: 100,
                          message: "Name must not exceed 100 characters",
                        },
                      }}
                      render={({ field }) => (
                        <Input
                          {...field}
                          onChange={(e) => {
                            field.onChange(e)
                            trigger("name")
                          }}
                          placeholder="e.g., My Forest Monitoring"
                        />
                      )}
                    />
                  </Field>

                  <Field
                    invalid={!!errors.description}
                    errorText={errors.description?.message}
                    label="Description"
                  >
                    <Textarea
                      {...register("description")}
                      placeholder="Optional description of what you want to monitor"
                      rows={3}
                    />
                  </Field>

                  <Box>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setShowAdvanced(!showAdvanced)}
                      w="full"
                      justifyContent="space-between"
                    >
                      Advanced Configuration
                      {showAdvanced ? <FaChevronUp /> : <FaChevronDown />}
                    </Button>

                    {showAdvanced && (
                      <VStack gap={4} align="stretch" mt={4}>
                        <Field
                          invalid={!!errors.monitoring_start_time}
                          errorText={errors.monitoring_start_time?.message}
                          label="Monitoring Start Time"
                          helperText="The earliest time to start monitoring for changes. If not set, monitoring will start from now."
                        >
                          <Controller
                            name="monitoring_start_time"
                            control={control}
                            rules={{
                              validate: (value) => {
                                if (!value || currentUser?.role === "ADMIN")
                                  return true

                                const [y, m, d] = value.split("-").map(Number)
                                const selectedDate = new Date(y, m - 1, d)
                                const now = new Date()
                                now.setHours(0, 0, 0, 0)
                                const diffDays =
                                  (now.getTime() - selectedDate.getTime()) /
                                  (1000 * 3600 * 24)

                                const limit =
                                  currentUser?.role === "FREE"
                                    ? START_TIME_LIMIT_FREE_DAYS
                                    : START_TIME_LIMIT_PRO_DAYS

                                if (diffDays > limit) {
                                  return `${currentUser?.role === "FREE" ? "Free" : "Pro/Enterprise"} users can only monitor up to ${limit} days in the past.`
                                }
                                return true
                              },
                            }}
                            render={({ field }) => {
                              const limit =
                                currentUser?.role === "FREE"
                                  ? START_TIME_LIMIT_FREE_DAYS
                                  : currentUser?.role === "ADMIN"
                                    ? 0
                                    : START_TIME_LIMIT_PRO_DAYS

                              const minDateStr =
                                currentUser?.role === "ADMIN"
                                  ? undefined
                                  : (() => {
                                      const d = new Date()
                                      d.setDate(d.getDate() - limit)
                                      const year = d.getFullYear()
                                      const month = String(
                                        d.getMonth() + 1
                                      ).padStart(2, "0")
                                      const day = String(d.getDate()).padStart(
                                        2,
                                        "0"
                                      )
                                      return `${year}-${month}-${day}`
                                    })()

                              return (
                                <Input
                                  type="date"
                                  {...field}
                                  value={field.value ?? ""}
                                  min={minDateStr}
                                  onMouseDown={(e) => {
                                    // Only trigger showPicker for clicks outside the icon area
                                    // The icon is typically ~30px from the right edge
                                    const rect =
                                      e.currentTarget.getBoundingClientRect()
                                    if (e.clientX < rect.right - 30) {
                                      e.preventDefault()
                                      e.currentTarget.showPicker()
                                    }
                                    // Let the browser handle icon clicks natively
                                  }}
                                  onTouchStart={(e) => {
                                    // Handle touch events for mobile devices
                                    const rect =
                                      e.currentTarget.getBoundingClientRect()
                                    const touch = e.touches[0]
                                    if (
                                      touch &&
                                      touch.clientX < rect.right - 30
                                    ) {
                                      e.preventDefault()
                                      e.currentTarget.showPicker()
                                    }
                                    // Let the browser handle icon touches natively
                                  }}
                                  css={{
                                    // Ensure the calendar icon is visible on mobile
                                    "&::-webkit-calendar-picker-indicator": {
                                      opacity: 1,
                                      cursor: "pointer",
                                      width: "20px",
                                      height: "20px",
                                    },
                                  }}
                                  onChange={(e) => {
                                    field.onChange(e)
                                    trigger("monitoring_start_time")
                                  }}
                                />
                              )
                            }}
                          />
                        </Field>

                        <Field
                          invalid={!!errors.max_cloud_cover}
                          errorText={errors.max_cloud_cover?.message}
                          label="Max Cloud Cover (%)"
                          helperText="Maximum cloud cover percentage (0-100). Images exceeding this threshold will be skipped. Defaults to 50% if not set."
                        >
                          <Controller
                            name="max_cloud_cover"
                            control={control}
                            rules={{
                              validate: (value) => {
                                if (
                                  value === undefined ||
                                  value === null ||
                                  Number.isNaN(value)
                                ) {
                                  return "Please enter a valid number between 0 and 100"
                                }
                                if (value < 0) {
                                  return "Cloud cover must be at least 0%"
                                }
                                if (value > 100) {
                                  return "Cloud cover must be at most 100%"
                                }
                                return true
                              },
                            }}
                            render={({ field }) => (
                              <Input
                                type="number"
                                min="0"
                                max="100"
                                step="0.1"
                                value={
                                  field.value === undefined ||
                                  field.value === null
                                    ? ""
                                    : field.value
                                }
                                onChange={(e) => {
                                  const value =
                                    e.target.value === ""
                                      ? null
                                      : parseFloat(e.target.value)
                                  field.onChange(value)
                                  setTimeout(
                                    () => trigger("max_cloud_cover"),
                                    300
                                  )
                                }}
                                onBlur={field.onBlur}
                                placeholder="e.g., 50"
                              />
                            )}
                          />
                        </Field>

                        {currentUser?.email_notifications_enabled === false ? (
                          <Box
                            p={3}
                            bg="orange.50"
                            borderRadius="md"
                            borderWidth="1px"
                            borderColor="orange.200"
                            _dark={{
                              bg: "orange.900",
                              borderColor: "orange.800",
                            }}
                          >
                            <Text
                              fontSize="sm"
                              color="orange.800"
                              _dark={{ color: "orange.200" }}
                            >
                              Email notifications are disabled in your global
                              settings. Enable them in your user settings to
                              configure per-monitoring email preferences.
                            </Text>
                          </Box>
                        ) : (
                          <>
                            <Field label="Email Notifications">
                              <Controller
                                name="email_notifications_enabled"
                                control={control}
                                render={({ field }) => (
                                  <RadioGroup
                                    value={
                                      field.value === null
                                        ? "use_global"
                                        : "disable"
                                    }
                                    onValueChange={(e) => {
                                      if (e.value === "use_global") {
                                        field.onChange(null)
                                      } else {
                                        field.onChange(false)
                                      }
                                    }}
                                    colorPalette="teal"
                                  >
                                    <Stack gap={2}>
                                      <Radio value="use_global">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Use global setting (
                                            {currentUser?.email_notifications_enabled
                                              ? "Enabled"
                                              : "Disabled"}
                                            )
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Use your account-wide email
                                            notification preference
                                          </Text>
                                        </Box>
                                      </Radio>
                                      <Radio value="disable">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Disable for this monitoring
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Never send email notifications for
                                            this monitoring
                                          </Text>
                                        </Box>
                                      </Radio>
                                    </Stack>
                                  </RadioGroup>
                                )}
                              />
                            </Field>

                            <Field label="Notification Frequency">
                              <Controller
                                name="notification_frequency"
                                control={control}
                                render={({ field }) => (
                                  <RadioGroup
                                    value={
                                      field.value === null
                                        ? "use_global"
                                        : field.value === "IMMEDIATE"
                                          ? "IMMEDIATE"
                                          : field.value === "DAILY_DIGEST"
                                            ? "DAILY_DIGEST"
                                            : "WEEKLY_DIGEST"
                                    }
                                    onValueChange={(e) => {
                                      if (e.value === "use_global") {
                                        field.onChange(null)
                                      } else {
                                        field.onChange(
                                          e.value as NotificationFrequency
                                        )
                                      }
                                    }}
                                    colorPalette="teal"
                                    disabled={
                                      watch("email_notifications_enabled") ===
                                      false
                                    }
                                  >
                                    <Stack gap={2}>
                                      <Radio value="use_global">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Use global setting (
                                            {currentUser?.notification_frequency ===
                                            "IMMEDIATE"
                                              ? "Immediate"
                                              : currentUser?.notification_frequency ===
                                                  "DAILY_DIGEST"
                                                ? "Daily Digest"
                                                : "Weekly Digest"}
                                            )
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Use your account-wide notification
                                            frequency
                                          </Text>
                                        </Box>
                                      </Radio>
                                      <Radio value="IMMEDIATE">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Immediate
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Receive an email as soon as an alert
                                            is triggered
                                          </Text>
                                        </Box>
                                      </Radio>
                                      <Radio value="DAILY_DIGEST">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Daily Digest
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Receive a daily summary of all
                                            alerts
                                          </Text>
                                        </Box>
                                      </Radio>
                                      <Radio value="WEEKLY_DIGEST">
                                        <Box>
                                          <Text fontWeight="medium">
                                            Weekly Digest
                                          </Text>
                                          <Text fontSize="sm" color="gray.500">
                                            Receive a weekly summary of all
                                            alerts
                                          </Text>
                                        </Box>
                                      </Radio>
                                    </Stack>
                                  </RadioGroup>
                                )}
                              />
                            </Field>
                          </>
                        )}
                      </VStack>
                    )}
                  </Box>
                </VStack>
              )}

              {currentStep === 1 && (
                <VStack gap={4} align="stretch">
                  <Field
                    required
                    invalid={!!errors.monitoring_type}
                    errorText={errors.monitoring_type?.message}
                    label="Monitoring Type"
                  >
                    <Controller
                      name="monitoring_type"
                      control={control}
                      rules={{ required: "Please select a monitoring type" }}
                      render={({ field }) => (
                        <NativeSelectRoot>
                          <NativeSelectField {...field}>
                            {monitoringTypes?.data.map(
                              (t: MonitoringTypePublic) => (
                                <option key={t.type} value={t.type}>
                                  {t.name}
                                </option>
                              )
                            )}
                          </NativeSelectField>
                        </NativeSelectRoot>
                      )}
                    />
                  </Field>

                  {selectedTypeInfo && (
                    <Box p={3} bg="bg.subtle" borderRadius="md">
                      <Text fontSize="sm" color="fg.muted">
                        {selectedTypeInfo.description}
                      </Text>
                    </Box>
                  )}

                  {selectedTypeInfo?.requires_definition && (
                    <Field
                      required
                      invalid={!!errors.monitoring_definition}
                      errorText={errors.monitoring_definition?.message}
                      label="What do you want to detect?"
                    >
                      <Controller
                        name="monitoring_definition"
                        control={control}
                        rules={{
                          required: selectedTypeInfo?.requires_definition
                            ? "Please describe what you want to detect"
                            : false,
                          minLength: selectedTypeInfo?.requires_definition
                            ? {
                                value: MIN_DEFINITION_LENGTH,
                                message: `Description must be at least ${MIN_DEFINITION_LENGTH} characters`,
                              }
                            : undefined,
                        }}
                        render={({ field }) => (
                          <Textarea
                            {...field}
                            onChange={(e) => {
                              field.onChange(e)
                              trigger("monitoring_definition")
                            }}
                            placeholder="Describe in natural language what changes or events you want to be alerted about..."
                            rows={4}
                          />
                        )}
                      />
                    </Field>
                  )}
                </VStack>
              )}

              {currentStep === 3 && (
                <VStack gap={4} align="stretch">
                  <Text fontSize="sm" color="fg.muted" mb={2}>
                    Review your monitoring configuration before creating.
                  </Text>

                  <Box p={4} bg="bg.subtle" borderRadius="md">
                    <VStack gap={3} align="stretch">
                      <Box>
                        <Text
                          fontSize="xs"
                          color="fg.subtle"
                          fontWeight="semibold"
                        >
                          NAME
                        </Text>
                        <Text>{formValues.name}</Text>
                      </Box>

                      {formValues.description && (
                        <Box>
                          <Text
                            fontSize="xs"
                            color="fg.subtle"
                            fontWeight="semibold"
                          >
                            DESCRIPTION
                          </Text>
                          <Text>{formValues.description}</Text>
                        </Box>
                      )}

                      {formValues.max_cloud_cover != null && (
                        <Box>
                          <Text
                            fontSize="xs"
                            color="fg.subtle"
                            fontWeight="semibold"
                          >
                            MAX CLOUD COVER
                          </Text>
                          <Text>{formValues.max_cloud_cover}%</Text>
                        </Box>
                      )}

                      {formValues.monitoring_start_time && (
                        <Box>
                          <Text
                            fontSize="xs"
                            color="fg.subtle"
                            fontWeight="semibold"
                          >
                            START TIME
                          </Text>
                          <Text>
                            {(() => {
                              const [y, m, d] = (
                                formValues.monitoring_start_time || ""
                              )
                                .split("-")
                                .map(Number)
                              return new Date(y, m - 1, d).toLocaleDateString()
                            })()}
                          </Text>
                        </Box>
                      )}

                      <Box>
                        <Text
                          fontSize="xs"
                          color="fg.subtle"
                          fontWeight="semibold"
                        >
                          MONITORING TYPE
                        </Text>
                        <Text>
                          {selectedTypeInfo?.name || formValues.monitoring_type}
                        </Text>
                      </Box>

                      {selectedTypeInfo?.requires_definition &&
                        formValues.monitoring_definition && (
                          <Box>
                            <Text
                              fontSize="xs"
                              color="fg.subtle"
                              fontWeight="semibold"
                            >
                              DETECTION CRITERIA
                            </Text>
                            <Text>{formValues.monitoring_definition}</Text>
                          </Box>
                        )}

                      <Box>
                        <Text
                          fontSize="xs"
                          color="fg.subtle"
                          fontWeight="semibold"
                        >
                          AREA OF INTEREST
                        </Text>
                        <Text fontWeight="medium">
                          {formValues.aoi_name || formValues.name}
                        </Text>
                        <Text>{calculatedArea}</Text>
                      </Box>

                      {currentUser?.email_notifications_enabled !== false && (
                        <>
                          <Box>
                            <Text
                              fontSize="xs"
                              color="fg.subtle"
                              fontWeight="semibold"
                            >
                              EMAIL NOTIFICATIONS
                            </Text>
                            <Text>
                              {formValues.email_notifications_enabled === null
                                ? `Use global setting (${currentUser?.email_notifications_enabled ? "Enabled" : "Disabled"})`
                                : formValues.email_notifications_enabled ===
                                    false
                                  ? "Disabled for this monitoring"
                                  : "Enabled"}
                            </Text>
                          </Box>

                          {formValues.email_notifications_enabled !== false && (
                            <Box>
                              <Text
                                fontSize="xs"
                                color="fg.subtle"
                                fontWeight="semibold"
                              >
                                NOTIFICATION FREQUENCY
                              </Text>
                              <Text>
                                {formValues.notification_frequency === null
                                  ? `Use global setting (${currentUser?.notification_frequency === "IMMEDIATE" ? "Immediate" : currentUser?.notification_frequency === "DAILY_DIGEST" ? "Daily Digest" : "Weekly Digest"})`
                                  : formValues.notification_frequency ===
                                      "IMMEDIATE"
                                    ? "Immediate"
                                    : formValues.notification_frequency ===
                                        "DAILY_DIGEST"
                                      ? "Daily Digest"
                                      : "Weekly Digest"}
                              </Text>
                            </Box>
                          )}
                        </>
                      )}
                    </VStack>
                  </Box>
                </VStack>
              )}
            </VStack>
          </DialogBody>

          <DialogFooter>
            <HStack gap={2} justify="space-between" w="full">
              <Button
                variant="ghost"
                onClick={handleBack}
                disabled={currentStep === 0}
              >
                <FaChevronLeft />
                Back
              </Button>

              {currentStep < STEPS.length - 1 ? (
                <Button
                  colorPalette="blue"
                  onClick={handleNext}
                  disabled={!canProceed()}
                >
                  Next
                  <FaChevronRight />
                </Button>
              ) : (
                <Button
                  variant={"accent" as any}
                  onClick={handleSubmit(onSubmit)}
                  loading={createMonitoringMutation.isPending}
                  disabled={!canProceed()}
                >
                  Create Monitoring
                </Button>
              )}
            </HStack>
          </DialogFooter>

          <DialogCloseTrigger />
        </DialogContent>
      </DialogRoot>

      {isOpen && isDrawingStep && (
        <DrawingModeCard
          drawnGeometry={drawnGeometry}
          drawingFeature={drawingFeature}
          calculatedArea={calculatedArea}
          areaError={areaError}
          onBack={handleBack}
          onClose={handleClose}
          onContinue={handleNext}
          canContinue={canProceed()}
          register={register}
          errors={errors}
          monitoringName={watch("name")}
        />
      )}
    </>
  )
}

interface DrawingModeCardProps {
  drawnGeometry: Feature<Polygon> | null
  drawingFeature: Feature<Polygon> | null
  calculatedArea: string | null
  areaError: string | null
  onBack: () => void
  onClose: () => void
  onContinue: () => void
  canContinue: boolean
  register: ReturnType<typeof useForm<WizardFormData>>["register"]
  errors: ReturnType<typeof useForm<WizardFormData>>["formState"]["errors"]
  monitoringName: string
}

const DrawingModeCard = ({
  drawnGeometry,
  drawingFeature,
  calculatedArea,
  areaError,
  onBack,
  onClose,
  onContinue,
  canContinue,
  register,
  errors,
  monitoringName,
}: DrawingModeCardProps) => {
  const [isExpanded, setIsExpanded] = useState(true)

  if (!isExpanded) {
    return (
      <Box
        position="fixed"
        bottom={{ base: "16px", md: "24px" }}
        left="50%"
        transform="translateX(-50%)"
        zIndex="1000"
        bg="bg"
        borderRadius="full"
        boxShadow="xl"
        px={4}
        py={2}
      >
        <HStack gap={3}>
          <Button size="sm" variant="ghost" onClick={onBack}>
            <FaChevronLeft />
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
            colorPalette="blue"
            onClick={onContinue}
            disabled={!canContinue}
          >
            Next
            <FaChevronRight />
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
      bg="bg"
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

        <DrawingInstructions />

        <Field
          invalid={!!errors.aoi_name}
          errorText={errors.aoi_name?.message}
          label="AOI Name"
          helperText="Leave empty to use monitoring name"
        >
          <Input
            size="sm"
            {...register("aoi_name", {
              maxLength: {
                value: 100,
                message: "AOI name must not exceed 100 characters",
              },
            })}
            placeholder={monitoringName || "e.g., Northern Forest Area"}
          />
        </Field>

        {(drawingFeature || drawnGeometry) && (
          <AOIAreaDisplay
            calculatedArea={calculatedArea}
            areaError={areaError}
          />
        )}

        <HStack gap={2} justify="space-between">
          <Button size="sm" variant="ghost" onClick={onBack}>
            <FaChevronLeft />
            Back
          </Button>
          <Button
            size="sm"
            colorPalette="blue"
            onClick={onContinue}
            disabled={!canContinue}
          >
            Next
            <FaChevronRight />
          </Button>
        </HStack>
      </VStack>
    </Box>
  )
}

export default CreateMonitoringWizard
