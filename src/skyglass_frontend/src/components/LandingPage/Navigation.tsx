import { Box, Container, Flex, Image } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import { isLoggedIn } from "@/hooks/useAuth"
import Logo from "/assets/images/logo-wide-small.png"

export default function Navigation() {
  const loggedIn = isLoggedIn()

  return (
    <Box
      as="nav"
      position="sticky"
      top="0"
      zIndex="10"
      borderBottomWidth="1px"
      borderColor="whiteAlpha.100"
      bg="blackAlpha.500"
      css={{
        backdropFilter: "blur(12px)",
      }}
    >
      <Container maxW="7xl" py={4}>
        <Flex justify="space-between" align="center">
          <RouterLink to="/">
            <Image src={Logo} alt="Skyglass" height="64px" />
          </RouterLink>
          <Flex gap={4} align="center">
            {loggedIn ? (
              <RouterLink to="/dashboard">
                <Button
                  size="md"
                  bg="emerald.400"
                  color="gray.950"
                  _hover={{ bg: "emerald.300" }}
                  fontWeight="600"
                >
                  Dashboard
                </Button>
              </RouterLink>
            ) : (
              <>
                <RouterLink to="/login">
                  <Button variant="ghost" size="md" color="whiteAlpha.900">
                    Log In
                  </Button>
                </RouterLink>
                <RouterLink to="/signup">
                  <Button
                    size="md"
                    bg="emerald.400"
                    color="gray.950"
                    _hover={{ bg: "emerald.300" }}
                    fontWeight="600"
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
