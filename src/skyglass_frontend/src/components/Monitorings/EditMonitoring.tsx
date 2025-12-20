import {
  Box,
  Button,
  ButtonGroup,
  DialogActionTrigger,
  HStack,
  Input,
  NativeSelectField,
  NativeSelectRoot,
  Switch,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useState } from "react"
import { Controller, type SubmitHandler, useForm } from "react-hook-form"
import { FaChevronDown, FaChevronUp, FaExchangeAlt } from "react-icons/fa"

import {
  type ApiError,
  type MonitoringPublic,
  MonitoringsService,
  type MonitoringType,
  type MonitoringTypePublic,
  MonitoringTypesService,
} from "@/client"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import { MIN_DEFINITION_LENGTH, MIN_NAME_LENGTH } from "@/utils/monitoring"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTitle,
  DialogTrigger,
} from "../ui/dialog"
import { Field } from "../ui/field"

interface EditMonitoringProps {
  monitoring: MonitoringPublic
}

interface MonitoringUpdateForm {
  name: string
  description?: string
  monitoring_type: MonitoringType
  monitoring_definition?: string
  active: boolean
  max_cloud_cover: number | null | undefined
}

const EditMonitoring = ({ monitoring }: EditMonitoringProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    control,
    watch,
    reset,
    trigger,
    formState: { errors, isSubmitting },
  } = useForm<MonitoringUpdateForm>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: monitoring.name,
      description: monitoring.description ?? undefined,
      monitoring_type: monitoring.monitoring_type,
      monitoring_definition: monitoring.monitoring_definition ?? undefined,
      active: monitoring.active ?? true,
      max_cloud_cover: monitoring.max_cloud_cover ?? 100,
    },
  })

  const { data: monitoringTypes } = useQuery({
    queryKey: ["monitoringTypes"],
    queryFn: MonitoringTypesService.listMonitoringTypes,
  })

  const selectedType = watch("monitoring_type")
  const selectedTypeInfo = monitoringTypes?.data.find(
    (t: MonitoringTypePublic) => t.type === selectedType
  )

  useEffect(() => {
    if (isOpen) {
      reset({
        name: monitoring.name,
        description: monitoring.description ?? undefined,
        monitoring_type: monitoring.monitoring_type,
        monitoring_definition: monitoring.monitoring_definition ?? undefined,
        active: monitoring.active ?? true,
        max_cloud_cover: monitoring.max_cloud_cover ?? 100,
      })
      setShowAdvanced(false)
    }
  }, [isOpen, monitoring, reset])

  const mutation = useMutation({
    mutationFn: (data: MonitoringUpdateForm) => {
      const updateData = {
        name: data.name,
        description: data.description || null,
        monitoring_type: data.monitoring_type,
        monitoring_definition: selectedTypeInfo?.requires_definition
          ? data.monitoring_definition
          : null,
        active: data.active,
        max_cloud_cover: data.max_cloud_cover ?? 100,
      }
      return MonitoringsService.updateMonitoring({
        monitoringId: monitoring.id,
        requestBody: updateData,
      })
    },
    onSuccess: (_, variables) => {
      showSuccessToast("Monitoring updated successfully.")
      // Reset form with the submitted values to prevent flashing back to old values
      reset({
        name: variables.name,
        description: variables.description ?? undefined,
        monitoring_type: variables.monitoring_type,
        monitoring_definition: variables.monitoring_definition ?? undefined,
        active: variables.active,
        max_cloud_cover: variables.max_cloud_cover ?? 100,
      })
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({
        predicate: (query) =>
          query.queryKey[0] === "monitoring" ||
          query.queryKey[0] === "monitorings" ||
          query.queryKey[0] === "monitoringsSummary",
      })
    },
  })

  const onSubmit: SubmitHandler<MonitoringUpdateForm> = async (data) => {
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button variant="ghost">
          <FaExchangeAlt fontSize="16px" />
          Edit Monitoring
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Edit Monitoring</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>Update the monitoring details below.</Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.name}
                errorText={errors.name?.message}
                label="Name"
              >
                <Input
                  id="name"
                  {...register("name", {
                    required: "Name is required",
                    minLength: {
                      value: MIN_NAME_LENGTH,
                      message: `Name must be at least ${MIN_NAME_LENGTH} characters`,
                    },
                  })}
                  placeholder="Name"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.description}
                errorText={errors.description?.message}
                label="Description"
              >
                <Textarea
                  id="description"
                  {...register("description")}
                  placeholder="Description"
                />
              </Field>

              <Field label="Status">
                <Controller
                  name="active"
                  control={control}
                  render={({ field }) => (
                    <HStack>
                      <Switch.Root
                        checked={field.value}
                        onCheckedChange={(details) =>
                          field.onChange(details.checked)
                        }
                      >
                        <Switch.HiddenInput />
                        <Switch.Control>
                          <Switch.Thumb />
                        </Switch.Control>
                        <Switch.Label>
                          {field.value ? "Active" : "Inactive"}
                        </Switch.Label>
                      </Switch.Root>
                    </HStack>
                  )}
                />
              </Field>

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
                  <Textarea
                    id="monitoring_definition"
                    {...register("monitoring_definition", {
                      required: selectedTypeInfo?.requires_definition
                        ? "Please describe what you want to detect"
                        : false,
                      minLength: selectedTypeInfo?.requires_definition
                        ? {
                            value: MIN_DEFINITION_LENGTH,
                            message: `Description must be at least ${MIN_DEFINITION_LENGTH} characters`,
                          }
                        : undefined,
                    })}
                    placeholder="Describe in natural language what changes or events you want to be alerted about..."
                    rows={4}
                  />
                </Field>
              )}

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
                      invalid={!!errors.max_cloud_cover}
                      errorText={errors.max_cloud_cover?.message}
                      label="Max Cloud Cover (%)"
                      helperText="Maximum cloud cover percentage (0-100). Images exceeding this threshold will be ignored. Defaults to 100% if not set."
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
                            id="max_cloud_cover"
                            type="number"
                            min="0"
                            max="100"
                            step="0.1"
                            value={
                              field.value === undefined || field.value === null
                                ? ""
                                : field.value
                            }
                            onChange={(e) => {
                              const value =
                                e.target.value === ""
                                  ? null
                                  : parseFloat(e.target.value)
                              field.onChange(value)
                              setTimeout(() => trigger("max_cloud_cover"), 300)
                            }}
                            onBlur={field.onBlur}
                            placeholder="e.g., 50"
                          />
                        )}
                      />
                    </Field>
                  </VStack>
                )}
              </Box>
            </VStack>
          </DialogBody>

          <DialogFooter gap={2}>
            <ButtonGroup>
              <DialogActionTrigger asChild>
                <Button
                  variant="subtle"
                  colorPalette="gray"
                  disabled={isSubmitting}
                >
                  Cancel
                </Button>
              </DialogActionTrigger>
              <Button
                variant={"accent" as any}
                type="submit"
                loading={isSubmitting}
              >
                Save
              </Button>
            </ButtonGroup>
          </DialogFooter>
        </form>
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default EditMonitoring
