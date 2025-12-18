import { Box, Container, Flex, Image, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import { isLoggedIn } from "@/hooks/useAuth"
import Logo from "/assets/images/logo.png"

export default function Navigation() {
  const loggedIn = isLoggedIn()

  return (
    <Box
      as="nav"
      position="sticky"
      top="0"
      zIndex="10"
      borderBottomWidth="1px"
      borderColor="rgba(0, 212, 255, 0.2)"
      bg="rgba(0, 5, 16, 0.8)"
      css={{
        backdropFilter: "blur(16px)",
      }}
    >
      <Container maxW="7xl" py={4}>
        <Flex justify="space-between" align="center">
          <RouterLink to="/">
            <Flex align="center" gap={3}>
              <Image src={Logo} alt="Skyglass Logo" height="64px" />
              <Text
                fontSize="3xl"
                fontWeight="700"
                fontFamily="heading"
                color="white"
              >
                Skyglass
              </Text>
            </Flex>
          </RouterLink>
          <Flex gap={3} align="center">
            {loggedIn ? (
              <RouterLink to="/dashboard">
                <Button
                  size="md"
                  bg="orbital.electric.500"
                  color="gray.950"
                  _hover={{
                    bg: "orbital.cyan.500",
                    transform: "translateY(-1px)",
                  }}
                  fontWeight="700"
                  fontFamily="heading"
                  letterSpacing="wide"
                  css={{
                    boxShadow: "0 0 20px rgba(0, 212, 255, 0.3)",
                  }}
                >
                  Dashboard
                </Button>
              </RouterLink>
            ) : (
              <>
                <RouterLink to="/login">
                  <Button
                    variant="ghost"
                    size="md"
                    color="whiteAlpha.900"
                    fontWeight="600"
                    _hover={{
                      bg: "rgba(0, 212, 255, 0.1)",
                      color: "orbital.electric.500",
                    }}
                  >
                    Log In
                  </Button>
                </RouterLink>
                <RouterLink to="/signup">
                  <Button
                    size="md"
                    bg="orbital.electric.500"
                    color="gray.950"
                    _hover={{
                      bg: "orbital.cyan.500",
                      transform: "translateY(-1px)",
                    }}
                    fontWeight="700"
                    fontFamily="heading"
                    letterSpacing="wide"
                    css={{
                      boxShadow: "0 0 20px rgba(0, 212, 255, 0.3)",
                    }}
                  >
                    Get Started
                  </Button>
                </RouterLink>
              </>
            )}
          </Flex>
        </Flex>
      </Container>
    </Box>
  )
}
