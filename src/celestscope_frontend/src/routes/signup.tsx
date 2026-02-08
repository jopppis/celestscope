import {
  Box,
  Container,
  Flex,
  Image,
  Input,
  Skeleton,
  Text,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import {
  createFileRoute,
  Link as RouterLink,
  redirect,
} from "@tanstack/react-router"
import { useState } from "react"
import { type SubmitHandler, useForm } from "react-hook-form"
import { FiLock, FiUser } from "react-icons/fi"

import type { UserRegister } from "@/client"
import { UsersService } from "@/client"
import { Captcha } from "@/components/Common/Captcha"
import { Button } from "@/components/ui/button"
import { Field } from "@/components/ui/field"
import { InputGroup } from "@/components/ui/input-group"
import { PasswordInput } from "@/components/ui/password-input"
import useAuth, { isLoggedIn } from "@/hooks/useAuth"
import { confirmPasswordRules, emailPattern, passwordRules } from "@/utils"
import Logo from "/assets/images/logo-64.webp"

export const Route = createFileRoute("/signup")({
  component: SignUp,
  beforeLoad: async () => {
    if (isLoggedIn()) {
      throw redirect({
        to: "/dashboard",
      })
    }
  },
})

interface UserRegisterForm extends UserRegister {
  confirm_password: string
}

function SignUp() {
  const { signUpMutation } = useAuth()
  const [captchaPayload, setCaptchaPayload] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<UserRegisterForm>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      email: "",
      full_name: "",
      password: "",
      confirm_password: "",
    },
  })

  const { data: registrationStatus, isLoading: statusLoading } = useQuery({
    queryKey: ["registrationStatus"],
    queryFn: () => UsersService.getRegistrationStatus(),
  })

  const onSubmit: SubmitHandler<UserRegisterForm> = (data) => {
    signUpMutation.mutate({
      ...data,
      altcha_payload: captchaPayload || undefined,
    })
  }

  const registrationEnabled = registrationStatus?.registration_enabled ?? true

  return (
    <Box as="main" h="100vh">
      <Flex flexDir={{ base: "column", md: "row" }} justify="center" h="100%">
        <Container
          h="100vh"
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

          {statusLoading ? (
            <>
              <Skeleton height="40px" />
              <Skeleton height="40px" />
              <Skeleton height="40px" />
              <Skeleton height="40px" />
            </>
          ) : !registrationEnabled ? (
            <Box textAlign="center">
              <Text fontSize="lg" fontWeight="medium" mb={2}>
                Registration is currently closed
              </Text>
              <Text color="gray.600" _dark={{ color: "gray.400" }} mb={4}>
                We are not accepting new registrations at this time. Please
                check back later.
              </Text>
              <RouterLink to="/login" className="main-link">
                Already have an account? Log In
              </RouterLink>
            </Box>
          ) : (
            <Box
              as="form"
              onSubmit={handleSubmit(onSubmit)}
              display="flex"
              flexDirection="column"
              gap={4}
              w="100%"
            >
              <Field
                invalid={!!errors.full_name}
                errorText={errors.full_name?.message}
              >
                <InputGroup w="100%" startElement={<FiUser />}>
                  <Input
                    id="full_name"
                    minLength={3}
                    {...register("full_name", {
                      required: "Full Name is required",
                    })}
                    placeholder="Full Name"
                    type="text"
                  />
                </InputGroup>
              </Field>

              <Field invalid={!!errors.email} errorText={errors.email?.message}>
                <InputGroup w="100%" startElement={<FiUser />}>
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
              <PasswordInput
                type="password"
                startElement={<FiLock />}
                {...register("password", passwordRules())}
                placeholder="Password"
                errors={errors}
              />
              <PasswordInput
                type="confirm_password"
                startElement={<FiLock />}
                {...register(
                  "confirm_password",
                  confirmPasswordRules(getValues)
                )}
                placeholder="Confirm Password"
                errors={errors}
              />
              <Captcha
                onVerified={setCaptchaPayload}
                onExpire={() => setCaptchaPayload(null)}
              />
              <Text fontSize="xs" color="gray.500" textAlign="center" mt={2}>
                By signing up, you agree to our{" "}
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
                disabled={!captchaPayload}
              >
                Sign Up
              </Button>
              <Text>
                Already have an account?{" "}
                <RouterLink to="/login" className="main-link">
                  Log In
                </RouterLink>
              </Text>
            </Box>
          )}
        </Container>
      </Flex>
    </Box>
  )
}

export default SignUp
