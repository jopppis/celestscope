import { Box, Container, Flex, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { FiGlobe } from "react-icons/fi"

import { Button } from "@/components/ui/button"
import { isLoggedIn } from "@/hooks/useAuth"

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
          <Flex align="center" gap={2}>
            <FiGlobe size={28} color="34D399" />
            <Text fontSize="2xl" fontWeight="700" letterSpacing="tight">
              Skyglass
            </Text>
          </Flex>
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
