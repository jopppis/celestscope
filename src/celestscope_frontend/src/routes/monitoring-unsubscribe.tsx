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

export const Route = createFileRoute("/monitoring-unsubscribe")({
  component: MonitoringUnsubscribe,
  validateSearch: (search: Record<string, unknown>) => {
    return {
      token: (search.token as string) || "",
    }
  },
})

const routeApi = getRouteApi("/monitoring-unsubscribe")

function MonitoringUnsubscribe() {
  const { token } = routeApi.useSearch()
  const { showSuccessToast } = useCustomToast()
  const navigate = useNavigate()

  const unsubscribeMutation = useMutation({
    mutationFn: async (unsubscribeToken: string) => {
      return await UsersService.unsubscribeMonitoring({
        token: unsubscribeToken,
      })
    },
    onSuccess: (data) => {
      showSuccessToast(
        data.message ||
          "You have been unsubscribed from this monitoring's email notifications."
      )
      setTimeout(() => {
        navigate({ to: "/dashboard/monitorings", search: { page: 1 } })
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
        Unsubscribe from Monitoring Emails
      </Heading>
      {unsubscribeMutation.isPending && (
        <Text textAlign="center">Processing your unsubscribe request...</Text>
      )}
      {unsubscribeMutation.isSuccess && (
        <>
          <Text textAlign="center" color="green.500">
            You have been successfully unsubscribed from this monitoring's email
            notifications.
          </Text>
          <Text textAlign="center" fontSize="sm" color="gray.500">
            You will be redirected to your monitorings page shortly.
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
            onClick={() =>
              navigate({ to: "/dashboard/monitorings", search: { page: 1 } })
            }
          >
            Go to Monitorings
          </Button>
        </>
      )}
    </Container>
  )
}
