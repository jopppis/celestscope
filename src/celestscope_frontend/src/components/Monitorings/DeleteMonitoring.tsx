import { Button, DialogTitle, Text } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useNavigate, useRouter } from "@tanstack/react-router"
import { useState } from "react"
import { useForm } from "react-hook-form"
import { FiTrash2 } from "react-icons/fi"

import { MonitoringsService } from "@/client"
import {
  DialogActionTrigger,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "@/components/ui/dialog"
import useCustomToast from "@/hooks/useCustomToast"
import { popFromNavStack } from "@/utils"

const DeleteMonitoring = ({ id }: { id: string }) => {
  const [isOpen, setIsOpen] = useState(false)
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const router = useRouter()
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const {
    handleSubmit,
    formState: { isSubmitting },
  } = useForm()

  const deleteMonitoring = async (id: string) => {
    await MonitoringsService.deleteMonitoring({ monitoringId: id })
  }

  const mutation = useMutation({
    mutationFn: deleteMonitoring,
    onSuccess: () => {
      showSuccessToast("The monitoring was deleted successfully")
      setIsOpen(false)
      const stackUrl = popFromNavStack()
      if (stackUrl) {
        router.history.push(stackUrl)
      } else {
        navigate({ to: "/dashboard/monitorings", search: { page: 1 } })
      }
    },
    onError: () => {
      showErrorToast("An error occurred while deleting the monitoring")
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

  const onSubmit = async () => {
    mutation.mutate(id)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
      role="alertdialog"
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" colorPalette="red">
          <FiTrash2 fontSize="16px" />
          Delete Monitoring
        </Button>
      </DialogTrigger>

      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogCloseTrigger />
          <DialogHeader>
            <DialogTitle>Delete Monitoring</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>
              This monitoring and all associated data (AOIs, scenes,
              interpretations) will be permanently deleted. Are you sure? You
              will not be able to undo this action.
            </Text>
          </DialogBody>

          <DialogFooter gap={2}>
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
              variant="solid"
              colorPalette="red"
              type="submit"
              loading={isSubmitting}
            >
              Delete
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </DialogRoot>
  )
}

export default DeleteMonitoring
