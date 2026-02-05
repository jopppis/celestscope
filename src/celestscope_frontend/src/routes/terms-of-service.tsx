import { Box, Container, Heading, Text, VStack } from "@chakra-ui/react"
import { createFileRoute, Link as RouterLink } from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"

import BackgroundEffects from "@/components/LandingPage/BackgroundEffects"
import Footer from "@/components/LandingPage/Footer"
import Navigation from "@/components/LandingPage/Navigation"
import { termsOfServiceContent } from "@/components/Legal/content"
import { Button } from "@/components/ui/button"

export const Route = createFileRoute("/terms-of-service")({
  component: TermsOfService,
})

function TermsOfService() {
  const { lastUpdated, sections } = termsOfServiceContent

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

      <Container maxW="4xl" pt={32} pb={20} position="relative" zIndex="1">
        <Box mb={8}>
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
        <VStack gap={8} alignItems="start">
          <Box>
            <Heading as="h1" size="2xl" mb={4}>
              Terms of Service
            </Heading>
            <Text fontSize="lg" color="whiteAlpha.700">
              Last updated: {lastUpdated}
            </Text>
          </Box>

          <VStack gap={8} alignItems="start" width="100%">
            {sections.map((section, index) => (
              <Box key={index} width="100%">
                <Heading as="h2" size="xl" mb={4}>
                  {section.title}
                </Heading>

                <VStack gap={4} alignItems="start">
                  {section.content.map((paragraph, pIndex) => (
                    <Text key={pIndex} lineHeight="tall">
                      {paragraph}
                    </Text>
                  ))}
                </VStack>
              </Box>
            ))}
          </VStack>
        </VStack>
      </Container>

      <Footer />
    </Box>
  )
}
