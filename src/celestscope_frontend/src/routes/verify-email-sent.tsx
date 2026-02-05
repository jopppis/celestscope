import {
  Box,
  Container,
  Flex,
  Heading,
  Image,
  Input,
  Text,
} from "@chakra-ui/react"
import { useMutation } from "@tanstack/react-query"
import {
  createFileRoute,
  getRouteApi,
  Link as RouterLink,
  redirect,
} from "@tanstack/react-router"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import { FiMail } from "react-icons/fi"

import { type ApiError, LoginService } from "@/client"
import { Button } from "@/components/ui/button"
import { Field } from "@/components/ui/field"
import { InputGroup } from "@/components/ui/input-group"
import { isLoggedIn } from "@/hooks/useAuth"
import useCustomToast from "@/hooks/useCustomToast"
import { emailPattern, handleError } from "@/utils"
import Logo from "/assets/images/logo-64.webp"

interface FormData {
  email: string
}

export const Route = createFileRoute("/verify-email-sent")({
  component: VerifyEmailSent,
  validateSearch: (search: Record<string, unknown>) => ({
    email: (search.email as string) || "",
  }),
  beforeLoad: async () => {
    if (isLoggedIn()) {
      throw redirect({
        to: "/dashboard",
      })
    }
  },
})

const routeApi = getRouteApi("/verify-email-sent")

function VerifyEmailSent() {
  const { email: initialEmail } = routeApi.useSearch()
  const [resent, setResent] = useState(false)
  const { showSuccessToast } = useCustomToast()

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    defaultValues: {
      email: initialEmail,
    },
  })

  const resendMutation = useMutation({
    mutationFn: (email: string) =>
      LoginService.resendVerificationEmail({ email }),
    onSuccess: () => {
      showSuccessToast("Verification email sent successfully.")
      setResent(true)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  const onSubmit: SubmitHandler<FormData> = async (data) => {
    resendMutation.mutate(data.email)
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
        as="form"
        onSubmit={handleSubmit(onSubmit)}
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
        <Heading as="h1" size="xl" color="fg" textAlign="center" mb={2}>
          Check Your Email
        </Heading>
        <Text textAlign="center" color="fg.muted">
          We've sent a verification link to your email address. Please click the
          link to verify your account.
        </Text>
        <Text textAlign="center" color="fg.muted" fontSize="sm">
          Didn't receive the email? Check your spam folder or request a new one
          below.
        </Text>
        {initialEmail ? (
          <Flex align="center" gap={2} py={2}>
            <FiMail />
            <Text fontWeight="medium">{initialEmail}</Text>
          </Flex>
        ) : (
          <Field invalid={!!errors.email} errorText={errors.email?.message}>
            <InputGroup w="100%" startElement={<FiMail />}>
              <Input
                id="email"
                {...register("email", {
                  required: "Email is required",
                  pattern: emailPattern,
                })}
                placeholder="Email"
                type="email"
              />
            </InputGroup>
          </Field>
        )}
        <Button
          variant={"accent" as any}
          type="submit"
          loading={isSubmitting}
          disabled={resent}
        >
          {resent ? "Email Sent" : "Resend Verification Email"}
        </Button>
        <Text textAlign="center">
          <RouterLink to="/login" className="main-link">
            Back to Login
          </RouterLink>
        </Text>
      </Container>
    </Box>
  )
}

export default VerifyEmailSent
