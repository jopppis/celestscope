import {
  Box,
  Container,
  Heading,
  Link,
  List,
  Text,
  VStack,
} from "@chakra-ui/react"
import { createFileRoute, Link as RouterLink } from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"

import BackgroundEffects from "@/components/LandingPage/BackgroundEffects"
import Footer from "@/components/LandingPage/Footer"
import Navigation from "@/components/LandingPage/Navigation"
import { privacyPolicyContent } from "@/components/Legal/content"
import { Button } from "@/components/ui/button"
import { config } from "@/config"

export const Route = createFileRoute("/privacy-policy")({
  component: PrivacyPolicy,
})

function PrivacyPolicy() {
  const { lastUpdated, sections } = privacyPolicyContent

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
              Privacy Policy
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

                  {section.list && (
                    <List.Root gap={3} pl={4} as="ul" listStyleType="disc">
                      {section.list.map((item, lIndex) => (
                        <List.Item key={lIndex} lineHeight="tall">
                          {typeof item !== "string" &&
                            "label" in item &&
                            item.label && (
                              <Text as="span" fontWeight="bold">
                                {item.label}{" "}
                              </Text>
                            )}
                          {typeof item === "string" ? item : item.text}
                        </List.Item>
                      ))}
                    </List.Root>
                  )}

                  {/* Add contact link specifically for the Contact Us section */}
                  {section.title.includes("Contact Us") && (
                    <Link
                      href={`mailto:${config.contactEmail}`}
                      color="orbital.electric.400"
                      fontWeight="semibold"
                      _hover={{ textDecoration: "underline" }}
                    >
                      {config.contactEmail || "Contact Support"}
                    </Link>
                  )}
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
