import { Box, Container, Flex, Heading, Link, Text } from "@chakra-ui/react"
import { createFileRoute, Link as RouterLink } from "@tanstack/react-router"
import { FiArrowLeft, FiGithub, FiLinkedin } from "react-icons/fi"

import BackgroundEffects from "@/components/LandingPage/BackgroundEffects"
import Footer from "@/components/LandingPage/Footer"
import Navigation from "@/components/LandingPage/Navigation"
import { Button } from "@/components/ui/button"

export const Route = createFileRoute("/about")({
  component: About,
})

function About() {
  return (
    <Box
      minH="100vh"
      bg="landing.bg"
      color="white"
      position="relative"
      overflow="hidden"
    >
      <BackgroundEffects />
      <Navigation />

      <Container maxW="2xl" pt={32} pb={20} position="relative" zIndex="1">
        <Box mb={8} display="flex" justifyContent="center">
          <RouterLink to="/">
            <Button
              variant="ghost"
              color="whiteAlpha.800"
              _hover={{ color: "white", bg: "whiteAlpha.200" }}
              gap={2}
            >
              <FiArrowLeft /> Back to Home
            </Button>
          </RouterLink>
        </Box>
        <Flex direction="column" align="center" textAlign="center" gap={8}>
          <Heading
            as="h1"
            fontSize={{ base: "4xl", md: "5xl" }}
            fontWeight="700"
            mb={4}
          >
            About CelestScope
          </Heading>

          <Text fontSize="xl" color="whiteAlpha.800" lineHeight="1.8">
            CelestScope aims to make it easy and cheap to gather information
            about the world using satellite imagery without compromising users
            privacy.
          </Text>

          <Text fontSize="xl" color="whiteAlpha.800" lineHeight="1.8">
            CelestScope is built by <strong>Ville Joensuu</strong>.
          </Text>

          <Flex gap={6} mt={4}>
            <Link
              href="https://www.linkedin.com/in/ville-joensuu-dev/"
              target="_blank"
              rel="noopener noreferrer"
              _hover={{
                transform: "translateY(-2px)",
                color: "orbital.electric.400",
              }}
              transition="all 0.2s"
              color="white"
            >
              <Flex direction="column" align="center" gap={2}>
                <Box p={3} bg="whiteAlpha.200" borderRadius="full">
                  <FiLinkedin size={24} />
                </Box>
                <Text fontSize="sm">LinkedIn</Text>
              </Flex>
            </Link>

            <Link
              href="https://github.com/jopppis"
              target="_blank"
              rel="noopener noreferrer"
              _hover={{
                transform: "translateY(-2px)",
                color: "orbital.electric.400",
              }}
              transition="all 0.2s"
              color="white"
            >
              <Flex direction="column" align="center" gap={2}>
                <Box p={3} bg="whiteAlpha.200" borderRadius="full">
                  <FiGithub size={24} />
                </Box>
                <Text fontSize="sm">GitHub</Text>
              </Flex>
            </Link>
          </Flex>
        </Flex>
      </Container>

      <Footer />
    </Box>
  )
}
