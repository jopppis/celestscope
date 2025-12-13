import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { FiArrowRight, FiRadio } from "react-icons/fi"

import { Button } from "@/components/ui/button"

import { stats } from "./content"

export default function Hero() {
  return (
    <Container
      maxW="7xl"
      py={{ base: 16, md: 24 }}
      position="relative"
      zIndex="1"
    >
      <Flex direction="column" align="center" textAlign="center" gap={8}>
        <Box
          px={4}
          py={2}
          bg="emerald.500/10"
          borderRadius="full"
          borderWidth="1px"
          borderColor="emerald.500/20"
          color="emerald.300"
          fontSize="sm"
          fontWeight="500"
          letterSpacing="wide"
        >
          <Flex align="center" gap={2} justify="center">
            <FiRadio size={16} />
            <Text>SATELLITE-POWERED MONITORING</Text>
          </Flex>
        </Box>

        <Heading
          fontSize={{ base: "4xl", md: "6xl", lg: "7xl" }}
          fontWeight="800"
          lineHeight="1.1"
          maxW="4xl"
          css={{
            background: "linear-gradient(135deg, #ffffff 0%, #34D399 100%)",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            backgroundClip: "text",
          }}
        >
          Monitor Earth's Changes From Space
        </Heading>

        <Text
          fontSize={{ base: "lg", md: "xl" }}
          color="whiteAlpha.700"
          maxW="2xl"
          lineHeight="1.7"
        >
          Define your areas of interest and receive intelligent alerts when
          significant events occur. Powered by Sentinel-2 imagery and advanced
          AI interpretation.
        </Text>

        <Flex gap={4} flexWrap="wrap" justify="center">
          <RouterLink to="/signup">
            <Button
              size="xl"
              bg="emerald.400"
              color="gray.950"
              _hover={{ bg: "emerald.300", transform: "translateY(-2px)" }}
              fontWeight="600"
              px={8}
              py={7}
              fontSize="lg"
              transition="all 0.2s"
              css={{
                boxShadow: "0 0 40px rgba(52, 211, 153, 0.3)",
              }}
            >
              Start Monitoring Free
              <FiArrowRight style={{ marginLeft: "8px" }} />
            </Button>
          </RouterLink>
        </Flex>

        <Grid
          templateColumns={{ base: "repeat(2, 1fr)", md: "repeat(4, 1fr)" }}
          gap={8}
          mt={8}
          w="full"
          maxW="3xl"
        >
          {stats.map((stat) => (
            <Box key={stat.label} textAlign="center">
              <Text fontSize="2xl" fontWeight="700" color="emerald.300">
                {stat.value}
              </Text>
              <Text fontSize="sm" color="whiteAlpha.600" mt={1}>
                {stat.label}
              </Text>
            </Box>
          ))}
        </Grid>
      </Flex>
    </Container>
  )
}
