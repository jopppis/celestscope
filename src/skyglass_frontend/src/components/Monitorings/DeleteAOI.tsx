import { Button, IconButton, Text } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { FiTrash2 } from "react-icons/fi"

import { AoisService } from "@/client"
import {
  DialogActionTrigger,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { toaster } from "@/components/ui/toaster"

interface DeleteAOIProps {
  aoiId: string
  monitoringId: string
}

const DeleteAOI = ({ aoiId, monitoringId }: DeleteAOIProps) => {
  const [open, setOpen] = useState(false)
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: () =>
      AoisService.deleteAoi({
        aoiId: aoiId,
      }),
    onSuccess: () => {
      toaster.create({
        title: "AOI deleted",
        description: "The Area of Interest has been successfully deleted.",
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["aois", monitoringId] })
      queryClient.invalidateQueries({ queryKey: ["monitoring", monitoringId] })
      setOpen(false)
    },
    onError: (error: any) => {
      toaster.create({
        title: "Error deleting AOI",
        description: error.body?.detail || "An error occurred",
        type: "error",
      })
    },
  })

  const handleDelete = () => {
    mutation.mutate()
  }

  return (
    <DialogRoot open={open} onOpenChange={(e) => setOpen(e.open)}>
      <DialogTrigger asChild>
        <IconButton
          variant="ghost"
          colorPalette="red"
          aria-label="Delete AOI"
          size="sm"
        >
          <FiTrash2 />
        </IconButton>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Delete Area of Interest</DialogTitle>
        </DialogHeader>
        <DialogCloseTrigger />
        <DialogBody>
          <Text>
            Are you sure you want to delete this Area of Interest? This action
            cannot be undone.
          </Text>
          <Text mt={4} color="orange.600" fontSize="sm">
            Note: All scenes and interpretations associated with this AOI will
            also be deleted.
          </Text>
        </DialogBody>
        <DialogFooter>
          <DialogActionTrigger asChild>
            <Button variant="outline">Cancel</Button>
          </DialogActionTrigger>
          <Button
            colorPalette="red"
            onClick={handleDelete}
            loading={mutation.isPending}
          >
            Delete AOI
          </Button>
        </DialogFooter>
      </DialogContent>
    </DialogRoot>
  )
}

export default DeleteAOI
