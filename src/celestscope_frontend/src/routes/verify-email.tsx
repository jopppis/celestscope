import {
  Box,
  Container,
  Flex,
  Heading,
  Image,
  Spinner,
  Text,
} from "@chakra-ui/react"
import { useMutation } from "@tanstack/react-query"
import {
  createFileRoute,
  getRouteApi,
  Link as RouterLink,
  redirect,
  useNavigate,
} from "@tanstack/react-router"
import { useEffect, useRef, useState } from "react"
import { FiCheckCircle, FiXCircle } from "react-icons/fi"

import { type ApiError, LoginService } from "@/client"
import { Button } from "@/components/ui/button"
import { isLoggedIn } from "@/hooks/useAuth"
import { handleError } from "@/utils"
import { shouldAttemptEmailVerification } from "@/utils/emailVerification"
import Logo from "/assets/images/logo-64.webp"

export const Route = createFileRoute("/verify-email")({
  component: VerifyEmail,
  validateSearch: (search: Record<string, unknown>) => ({
    token: (search.token as string) || "",
  }),
  beforeLoad: async () => {
    if (isLoggedIn()) {
      throw redirect({
        to: "/dashboard",
      })
    }
  },
})

const routeApi = getRouteApi("/verify-email")

function VerifyEmail() {
  const { token } = routeApi.useSearch()
  const navigate = useNavigate()
  const [status, setStatus] = useState<"loading" | "success" | "error">(
    "loading"
  )
  const [message, setMessage] = useState("")
  const attemptedTokenRef = useRef<string | null>(null)

  const verifyMutation = useMutation({
    mutationFn: (token: string) => LoginService.verifyEmail({ token }),
    onSuccess: (data) => {
      setStatus("success")
      setMessage(data.message)
    },
    onError: (err: ApiError) => {
      setStatus("error")
      const errorDetail = (err.body as { detail?: string })?.detail
      setMessage(
        errorDetail || "Failed to verify email. The link may be expired."
      )
      handleError(err)
    },
  })
  const { mutate: verifyEmail } = verifyMutation

  useEffect(() => {
    if (!token) {
      setStatus("error")
      setMessage("Invalid verification link. No token provided.")
      return
    }

    if (
      !shouldAttemptEmailVerification({
        token,
        previousToken: attemptedTokenRef.current,
      })
    ) {
      return
    }

    attemptedTokenRef.current = token
    setStatus("loading")
    setMessage("")
    verifyEmail(token)
  }, [token, verifyEmail])

  const handleContinue = () => {
    navigate({ to: "/login" })
  }

  return (
    <Box
      as="main"
      h="100vh"
      display="flex"
      alignItems="center"
      justifyContent="center"
    >
      <Container
        maxW="sm"
        alignItems="stretch"
        justifyContent="center"
        gap={4}
        centerContent
      >
        <RouterLink to="/">
          <Flex align="center" gap={3} mb={4} justifyContent="center">
            <Image src={Logo} alt="CelestScope logo" height="64px" />
            <Text
              as="h1"
              fontSize="3xl"
              fontWeight="700"
              fontFamily="heading"
              color="fg"
            >
              CelestScope
            </Text>
          </Flex>
        </RouterLink>

        {status === "loading" && (
          <>
            <Spinner size="xl" color="accent" />
            <Heading as="h1" size="xl" color="fg" textAlign="center">
              Verifying Email...
            </Heading>
            <Text textAlign="center" color="fg.muted">
              Please wait while we verify your email address.
            </Text>
          </>
        )}

        {status === "success" && (
          <>
            <Box color="green.500" fontSize="6xl">
              <FiCheckCircle />
            </Box>
            <Heading as="h1" size="xl" color="fg" textAlign="center">
              Email Verified!
            </Heading>
            <Text textAlign="center" color="fg.muted">
              {message}
            </Text>
            <Button variant={"accent" as any} onClick={handleContinue} w="100%">
              Continue to Login
            </Button>
          </>
        )}

        {status === "error" && (
          <>
            <Box color="red.500" fontSize="6xl">
              <FiXCircle />
            </Box>
            <Heading as="h1" size="xl" color="fg" textAlign="center">
              Verification Failed
            </Heading>
            <Text textAlign="center" color="fg.muted">
              {message}
            </Text>
            <Button
              variant={"accent" as any}
              onClick={() =>
                navigate({ to: "/verify-email-sent", search: { email: "" } })
              }
              w="100%"
            >
              Request New Verification Email
            </Button>
            <Text textAlign="center">
              <RouterLink to="/login" className="main-link">
                Back to Login
              </RouterLink>
            </Text>
          </>
        )}
      </Container>
    </Box>
  )
}

export default VerifyEmail
