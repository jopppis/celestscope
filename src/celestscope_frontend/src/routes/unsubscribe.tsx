import { Container, Heading, Text } from "@chakra-ui/react"
import { useMutation } from "@tanstack/react-query"
import {
  createFileRoute,
  getRouteApi,
  useNavigate,
} from "@tanstack/react-router"
import { useEffect } from "react"

import { type ApiError, UsersService } from "@/client"
import { Button } from "@/components/ui/button"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"

export const Route = createFileRoute("/unsubscribe")({
  component: Unsubscribe,
  validateSearch: (search: Record<string, unknown>) => {
    return {
      token: (search.token as string) || "",
    }
  },
})

const routeApi = getRouteApi("/unsubscribe")

function Unsubscribe() {
  const { token } = routeApi.useSearch()
  const { showSuccessToast } = useCustomToast()
  const navigate = useNavigate()

  const unsubscribeMutation = useMutation({
    mutationFn: async (unsubscribeToken: string) => {
      await UsersService.unsubscribeUser({ token: unsubscribeToken })
    },
    onSuccess: () => {
      showSuccessToast(
        "You have been unsubscribed from all email notifications."
      )
      setTimeout(() => {
        navigate({ to: "/dashboard" })
      }, 2000)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  useEffect(() => {
    if (
      token &&
      !unsubscribeMutation.isPending &&
      !unsubscribeMutation.isSuccess
    ) {
      unsubscribeMutation.mutate(token)
    }
  }, [
    token,
    unsubscribeMutation.isPending,
    unsubscribeMutation.isSuccess,
    unsubscribeMutation.mutate,
    unsubscribeMutation,
  ])

  return (
    <Container
      h="100vh"
      maxW="md"
      alignItems="stretch"
      justifyContent="center"
      gap={4}
      centerContent
    >
      <Heading as="h1" size="xl" color="ui.main" textAlign="center" mb={2}>
        Unsubscribe from Email Notifications
      </Heading>
      {unsubscribeMutation.isPending && (
        <Text textAlign="center">Processing your unsubscribe request...</Text>
      )}
      {unsubscribeMutation.isSuccess && (
        <>
          <Text textAlign="center" color="green.500">
            You have been successfully unsubscribed from all email
            notifications.
          </Text>
          <Text textAlign="center" fontSize="sm" color="gray.500">
            You will be redirected to the dashboard page shortly.
          </Text>
        </>
      )}
      {unsubscribeMutation.isError && (
        <>
          <Text textAlign="center" color="red.500">
            Unable to process your unsubscribe request. The link may be invalid
            or expired.
          </Text>
          <Button
            variant="solid"
            onClick={() => navigate({ to: "/dashboard" })}
          >
            Go to Dashboard
          </Button>
        </>
      )}
    </Container>
  )
}
