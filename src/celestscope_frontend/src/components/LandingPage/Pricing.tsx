import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"

import { config } from "@/config"
import { pricingPlans } from "./content"

export default function Pricing() {
  return (
    <Box py={20} position="relative" zIndex="1">
      <Container maxW="7xl">
        <Flex direction="column" align="center" gap={4} mb={16}>
          <Text
            fontSize="sm"
            fontWeight="600"
            letterSpacing="wider"
            color="orbital.electric.300"
            textTransform="uppercase"
          >
            Pricing
          </Text>
          <Heading
            as="h2"
            fontSize={{ base: "3xl", md: "5xl" }}
            fontWeight="800"
            textAlign="center"
          >
            Choose Your Plan
          </Heading>
          <Text
            fontSize="lg"
            color="whiteAlpha.700"
            textAlign="center"
            maxW="2xl"
          >
            Start free and scale as you grow. All plans include access to
            Sentinel-2 imagery.
          </Text>
        </Flex>

        <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap={8}>
          {pricingPlans.map((plan) => (
            <Box
              key={plan.name}
              p={8}
              bg={
                plan.highlighted
                  ? "rgba(0, 212, 255, 0.12)"
                  : "rgba(19, 31, 53, 0.3)"
              }
              borderRadius="2xl"
              borderWidth="2px"
              borderColor={
                plan.highlighted
                  ? "rgba(0, 212, 255, 0.5)"
                  : "rgba(0, 212, 255, 0.15)"
              }
              position="relative"
              transition="all 0.3s ease"
              css={{
                backdropFilter: "blur(12px)",
              }}
              _hover={{
                borderColor: plan.highlighted
                  ? "rgba(0, 212, 255, 0.7)"
                  : "rgba(0, 212, 255, 0.4)",
                transform: "translateY(-4px)",
                boxShadow: plan.highlighted
                  ? "0 12px 40px rgba(0, 212, 255, 0.25)"
                  : "0 8px 32px rgba(0, 212, 255, 0.15)",
              }}
            >
              <Text
                fontSize="sm"
                fontWeight="700"
                letterSpacing="wider"
                color="orbital.electric.300"
                mb={2}
              >
                {plan.name}
              </Text>
              {plan.comingSoon && (
                <Text
                  fontSize="xs"
                  fontWeight="700"
                  color="orbital.electric.400"
                  textTransform="uppercase"
                  letterSpacing="wider"
                  mb={2}
                >
                  Coming Soon
                </Text>
              )}
              <Flex align="baseline" gap={2} mb={2}>
                <Text fontSize="5xl" fontWeight="900">
                  {plan.price}
                </Text>
                {plan.price !== "Custom" && (
                  <Text color="whiteAlpha.600">/month</Text>
                )}
              </Flex>
              <Text color="whiteAlpha.700" mb={8} minH="48px">
                {plan.description}
              </Text>

              <Flex direction="column" gap={4} mb={8}>
                {plan.features.map((feature) => (
                  <Flex key={feature} align="center" gap={3}>
                    <Box
                      w="5px"
                      h="5px"
                      bg="orbital.electric.400"
                      borderRadius="full"
                    />
                    <Text fontSize="sm" color="whiteAlpha.800">
                      {feature}
                    </Text>
                  </Flex>
                ))}
              </Flex>

              {plan.price === "Custom" ? (
                <a
                  href={`mailto:${config.contactEmail}`}
                  style={{ width: "100%" }}
                >
                  <Button
                    w="full"
                    size="lg"
                    bg="whiteAlpha.100"
                    color="white"
                    _hover={{
                      bg: "whiteAlpha.200",
                    }}
                    fontWeight="600"
                  >
                    {plan.cta}
                  </Button>
                </a>
              ) : plan.comingSoon ? (
                <Button
                  w="full"
                  size="lg"
                  bg={
                    plan.highlighted ? "orbital.electric.400" : "whiteAlpha.100"
                  }
                  color={plan.highlighted ? "gray.950" : "white"}
                  opacity={0.6}
                  _hover={{
                    cursor: "not-allowed",
                  }}
                  fontWeight="600"
                >
                  Coming Soon
                </Button>
              ) : (
                <RouterLink to="/signup" style={{ width: "100%" }}>
                  <Button
                    w="full"
                    size="lg"
                    bg={
                      plan.highlighted
                        ? "orbital.electric.400"
                        : "whiteAlpha.100"
                    }
                    color={plan.highlighted ? "gray.950" : "white"}
                    _hover={{
                      bg: plan.highlighted
                        ? "orbital.electric.300"
                        : "whiteAlpha.200",
                    }}
                    fontWeight="600"
                  >
                    {plan.cta}
                  </Button>
                </RouterLink>
              )}
            </Box>
          ))}
        </Grid>
      </Container>
    </Box>
  )
}
