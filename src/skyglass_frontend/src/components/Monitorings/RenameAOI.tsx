import { Button, IconButton, Input } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { FiEdit2 } from "react-icons/fi"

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
import { Field } from "@/components/ui/field"
import { toaster } from "@/components/ui/toaster"

interface RenameAOIProps {
  aoiId: string
  monitoringId: string
  currentName: string
}

const RenameAOI = ({ aoiId, monitoringId, currentName }: RenameAOIProps) => {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState(currentName)
  const [error, setError] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const mutation = useMutation({
    mutationFn: (newName: string) =>
      AoisService.updateAoi({
        aoiId: aoiId,
        requestBody: {
          name: newName,
        },
      }),
    onSuccess: () => {
      toaster.create({
        title: "AOI renamed",
        description: "The Area of Interest has been successfully renamed.",
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["aois", monitoringId] })
      queryClient.invalidateQueries({ queryKey: ["monitoring", monitoringId] })
      setOpen(false)
    },
    onError: (error: any) => {
      toaster.create({
        title: "Error renaming AOI",
        description: error.body?.detail || "An error occurred",
        type: "error",
      })
    },
  })

  const handleRename = () => {
    if (!name.trim()) {
      setError("Name cannot be empty")
      return
    }
    if (name.length > 100) {
      setError("Name must not exceed 100 characters")
      return
    }
    mutation.mutate(name)
  }

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    setName(value)
    if (value.trim() && value.length <= 100) {
      setError(null)
    }
  }

  const handleOpenChange = (details: { open: boolean }) => {
    setOpen(details.open)
    if (details.open) {
      setName(currentName)
      setError(null)
    }
  }

  return (
    <DialogRoot open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <IconButton
          variant="ghost"
          colorPalette="blue"
          aria-label="Rename AOI"
          size="sm"
        >
          <FiEdit2 />
        </IconButton>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Rename Area of Interest</DialogTitle>
        </DialogHeader>
        <DialogCloseTrigger />
        <DialogBody>
          <Field
            label="AOI Name"
            invalid={!!error}
            errorText={error || undefined}
            required
          >
            <Input
              value={name}
              onChange={handleNameChange}
              placeholder="Enter new name"
              maxLength={100}
              autoFocus
            />
          </Field>
        </DialogBody>
        <DialogFooter>
          <DialogActionTrigger asChild>
            <Button variant="outline">Cancel</Button>
          </DialogActionTrigger>
          <Button
            colorPalette="blue"
            onClick={handleRename}
            loading={mutation.isPending}
            disabled={!name.trim() || !!error}
          >
            Rename
          </Button>
        </DialogFooter>
      </DialogContent>
    </DialogRoot>
  )
}

export default RenameAOI
