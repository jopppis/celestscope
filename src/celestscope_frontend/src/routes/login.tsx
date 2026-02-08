import { Box, Container, Flex, Image, Input, Text } from "@chakra-ui/react"
import {
  createFileRoute,
  Link as RouterLink,
  redirect,
} from "@tanstack/react-router"
import { useEffect, useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import { FiLock, FiMail } from "react-icons/fi"

import type { Body_login_login as AccessToken } from "@/client"
import { Button } from "@/components/ui/button"
import { Field } from "@/components/ui/field"
import { InputGroup } from "@/components/ui/input-group"
import { PasswordInput } from "@/components/ui/password-input"
import { toaster } from "@/components/ui/toaster"
import useAuth, { isLoggedIn } from "@/hooks/useAuth"
import Logo from "/assets/images/logo-64.webp"
import { emailPattern, passwordRules } from "../utils"

export const Route = createFileRoute("/login")({
  component: Login,
  beforeLoad: async () => {
    if (isLoggedIn()) {
      throw redirect({
        to: "/dashboard",
      })
    }
  },
})

function Login() {
  const { loginMutation, error, resetError } = useAuth()
  const [logoutError, setLogoutError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<AccessToken>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      username: "",
      password: "",
    },
  })

  useEffect(() => {
    const logoutReason = localStorage.getItem("logout_reason")
    if (logoutReason) {
      toaster.create({
        title: "Session Expired",
        description: logoutReason,
        type: "error",
      })
      setLogoutError(logoutReason)
      localStorage.removeItem("logout_reason")
    }
  }, [])

  const onSubmit: SubmitHandler<AccessToken> = async (data) => {
    if (isSubmitting) return

    resetError()
    setLogoutError(null)

    try {
      await loginMutation.mutateAsync(data)
    } catch {
      // error is handled by useAuth hook
    }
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
        <Field
          invalid={!!errors.username || !!error || !!logoutError}
          errorText={errors.username?.message || error || logoutError}
        >
          <InputGroup w="100%" startElement={<FiMail />}>
            <Input
              id="username"
              {...register("username", {
                required: "Username is required",
                pattern: emailPattern,
              })}
              placeholder="Email"
              type="email"
            />
          </InputGroup>
        </Field>
        <PasswordInput
          type="password"
          startElement={<FiLock />}
          {...register("password", passwordRules())}
          placeholder="Password"
          errors={errors}
        />
        <RouterLink to="/recover-password" className="main-link">
          Forgot Password?
        </RouterLink>
        <Text fontSize="xs" color="gray.500" textAlign="center" mt={2}>
          By logging in, you agree to our{" "}
          <RouterLink
            to="/terms-of-service"
            style={{ textDecoration: "underline" }}
          >
            Terms of Service
          </RouterLink>{" "}
          and{" "}
          <RouterLink
            to="/privacy-policy"
            style={{ textDecoration: "underline" }}
          >
            Privacy Policy
          </RouterLink>
          .
        </Text>
        <Button
          variant={"accent" as any}
          type="submit"
          loading={isSubmitting}
          size="md"
        >
          Log In
        </Button>
        <Text>
          Don't have an account?{" "}
          <RouterLink to="/signup" className="main-link">
            Sign Up
          </RouterLink>
        </Text>
      </Container>
    </Box>
  )
}
