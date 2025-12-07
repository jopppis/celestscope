import {
  Button,
  ButtonGroup,
  DialogActionTrigger,
  Input,
  Text,
  Textarea,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import { FaExchangeAlt } from "react-icons/fa"

import {
  type ApiError,
  type MonitoringPublic,
  MonitoringsService,
} from "@/client"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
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
  monitoring_definition?: string
  active: boolean
}

const EditMonitoring = ({ monitoring }: EditMonitoringProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<MonitoringUpdateForm>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: monitoring.name,
      description: monitoring.description ?? undefined,
      monitoring_definition: monitoring.monitoring_definition ?? undefined,
      active: monitoring.active ?? true,
    },
  })

  const mutation = useMutation({
    mutationFn: (data: MonitoringUpdateForm) =>
      MonitoringsService.updateMonitoring({
        monitoringId: monitoring.id,
        requestBody: data,
      }),
    onSuccess: () => {
      showSuccessToast("Monitoring updated successfully.")
      reset()
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["monitorings"] })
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

              <Field
                invalid={!!errors.monitoring_definition}
                errorText={errors.monitoring_definition?.message}
                label="Monitoring Definition"
              >
                <Textarea
                  id="monitoring_definition"
                  {...register("monitoring_definition")}
                  placeholder="What should be monitored..."
                />
              </Field>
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
              <Button variant="solid" type="submit" loading={isSubmitting}>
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
