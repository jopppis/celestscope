import { Box, Card, Text } from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { Controller, type SubmitHandler, useForm } from "react-hook-form"
import { type UserPreferencesUpdate, UsersService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useAuth from "@/hooks/useAuth"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import { Checkbox } from "../ui/checkbox"
import { Field } from "../ui/field"

const Debug = () => {
  const { user: currentUser } = useAuth()
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const { control, handleSubmit } = useForm<UserPreferencesUpdate>({
    mode: "onBlur",
    defaultValues: {
      debug_mode: currentUser?.debug_mode,
    },
  })

  const mutation = useMutation({
    mutationFn: (data: UserPreferencesUpdate) =>
      UsersService.updateUserPreferences({ requestBody: data }),
    onSuccess: () => {
      showSuccessToast("Debug mode updated successfully.")
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["currentUser"] })
    },
  })

  const onSubmit: SubmitHandler<UserPreferencesUpdate> = (data) => {
    mutation.mutate(data)
  }

  if (!currentUser) {
    return null
  }

  return (
    <Card.Root>
      <Card.Header>
        <Card.Title>Debug Mode</Card.Title>
        <Card.Description>
          Configure on-screen debugging console for mobile development
        </Card.Description>
      </Card.Header>
      <Card.Body>
        <form onSubmit={handleSubmit(onSubmit)}>
          <Box>
            <Controller
              control={control}
              name="debug_mode"
              render={({ field }) => (
                <Field colorPalette="blue">
                  <Checkbox
                    checked={field.value ?? false}
                    onCheckedChange={({ checked }) => {
                      field.onChange(checked)
                      handleSubmit(onSubmit)()
                    }}
                  >
                    Enable debug console
                  </Checkbox>
                </Field>
              )}
            />
            <Text fontSize="sm" color="fg.muted" mt={2} ml={6}>
              When enabled, an on-screen console will appear at the bottom of
              the page, showing all console.log, console.error, and console.warn
              messages. This is especially useful for debugging on mobile
              devices where browser DevTools aren't available.
            </Text>
          </Box>
        </form>
      </Card.Body>
    </Card.Root>
  )
}

export default Debug
