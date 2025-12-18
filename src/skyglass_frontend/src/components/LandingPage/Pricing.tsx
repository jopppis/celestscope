import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"

import { Button } from "@/components/ui/button"

import { pricingPlans } from "./content"

export default function Pricing() {
  return (
    <Container maxW="7xl" py={20} position="relative" zIndex="1">
      <Flex direction="column" align="center" gap={4} mb={16}>
        <Text
          fontSize="sm"
          fontWeight="600"
          letterSpacing="wider"
          color="emerald.300"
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
            bg={plan.highlighted ? "emerald.500/10" : "whiteAlpha.50"}
            borderRadius="2xl"
            borderWidth="2px"
            borderColor={plan.highlighted ? "emerald.400" : "whiteAlpha.100"}
            position="relative"
            transition="all 0.3s"
            _hover={{
              borderColor: "emerald.400",
              transform: "translateY(-4px)",
            }}
          >
            {plan.highlighted && (
              <Box
                position="absolute"
                top="-3"
                right="8"
                px={3}
                py={1}
                bg="amber.400"
                color="gray.950"
                fontSize="xs"
                fontWeight="700"
                borderRadius="full"
              >
                POPULAR
              </Box>
            )}

            <Text
              fontSize="sm"
              fontWeight="700"
              letterSpacing="wider"
              color="emerald.300"
              mb={2}
            >
              {plan.name}
            </Text>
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
                  <Box w="5px" h="5px" bg="emerald.400" borderRadius="full" />
                  <Text fontSize="sm" color="whiteAlpha.800">
                    {feature}
                  </Text>
                </Flex>
              ))}
            </Flex>

            <Button
              w="full"
              size="lg"
              bg={plan.highlighted ? "emerald.400" : "whiteAlpha.100"}
              color={plan.highlighted ? "gray.950" : "white"}
              _hover={{
                bg: plan.highlighted ? "emerald.300" : "whiteAlpha.200",
              }}
              fontWeight="600"
            >
              {plan.cta}
            </Button>
          </Box>
        ))}
      </Grid>
    </Container>
  )
}
