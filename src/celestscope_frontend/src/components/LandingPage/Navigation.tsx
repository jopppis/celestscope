import { Box, Container, Flex, Image, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import { isLoggedIn } from "@/hooks/useAuth"
import Logo from "/assets/images/logo-64.webp"

export default function Navigation() {
  const loggedIn = isLoggedIn()

  return (
    <Box
      as="nav"
      position="sticky"
      top="0"
      zIndex="10"
      borderBottomWidth="1px"
      borderColor="accent/20"
      bg="rgba(0, 5, 16, 0.8)"
      css={{
        backdropFilter: "blur(16px)",
      }}
    >
      <Container maxW="7xl" py={4}>
        <Flex justify="space-between" align="center" gap={4}>
          <RouterLink to="/">
            <Flex align="center" gap={{ base: 2, md: 3 }} flexShrink={0}>
              <Image
                src={Logo}
                alt="CelestScope Logo"
                height={{ base: "40px", md: "64px" }}
              />
              <Text
                fontSize={{ base: "xl", md: "3xl" }}
                fontWeight="700"
                fontFamily="heading"
                color="white"
                display={{ base: "none", sm: "block" }}
              >
                CelestScope
              </Text>
            </Flex>
          </RouterLink>
          <Flex gap={{ base: 2, md: 3 }} align="center" flexShrink={0}>
            {loggedIn ? (
              <RouterLink to="/dashboard">
                <Button
                  size={{ base: "sm", md: "md" }}
                  bg="orbital.electric.500"
                  color="gray.950"
                  _hover={{
                    bg: "orbital.cyan.500",
                    transform: "translateY(-1px)",
                  }}
                  fontWeight="700"
                  fontFamily="heading"
                  letterSpacing="wide"
                  boxShadow="glow.accent"
                >
                  Dashboard
                </Button>
              </RouterLink>
            ) : (
              <>
                <RouterLink to="/login">
                  <Button
                    variant="ghost"
                    size={{ base: "sm", md: "md" }}
                    color="whiteAlpha.900"
                    fontWeight="600"
                    _hover={{
                      bg: "accent/10",
                      color: "orbital.electric.500",
                    }}
                  >
                    Log In
                  </Button>
                </RouterLink>
                <RouterLink to="/signup">
                  <Button
                    size={{ base: "sm", md: "md" }}
                    bg="orbital.electric.500"
                    color="gray.950"
                    _hover={{
                      bg: "orbital.cyan.500",
                      transform: "translateY(-1px)",
                    }}
                    fontWeight="700"
                    fontFamily="heading"
                    letterSpacing="wide"
                    boxShadow="glow.accent"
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
