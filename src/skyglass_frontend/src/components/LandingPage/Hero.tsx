import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { FiArrowRight, FiRadio } from "react-icons/fi"

import { Button } from "@/components/ui/button"

import { stats } from "./content"

export default function Hero() {
  return (
    <Container
      maxW="7xl"
      py={{ base: 20, md: 32 }}
      position="relative"
      zIndex="1"
    >
      <Flex direction="column" align="center" textAlign="center" gap={10}>
        <Box
          px={5}
          py={2.5}
          bg="rgba(0, 212, 255, 0.08)"
          borderRadius="full"
          borderWidth="1px"
          borderColor="rgba(0, 212, 255, 0.3)"
          color="orbital.electric.500"
          fontSize="xs"
          fontWeight="600"
          letterSpacing="0.15em"
          textTransform="uppercase"
          fontFamily="heading"
          css={{
            backdropFilter: "blur(8px)",
            boxShadow: "0 0 20px rgba(0, 212, 255, 0.2)",
          }}
        >
          <Flex align="center" gap={2} justify="center">
            <FiRadio size={14} />
            <Text>Orbital Intelligence Platform</Text>
          </Flex>
        </Box>

        <Heading
          fontSize={{ base: "5xl", md: "7xl", lg: "8xl" }}
          fontWeight="700"
          lineHeight="1"
          maxW="5xl"
          letterSpacing="tight"
          css={{
            background:
              "linear-gradient(135deg, #FFFFFF 0%, #00D4FF 50%, #00FFF5 100%)",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
            backgroundClip: "text",
            textShadow: "0 0 80px rgba(0, 212, 255, 0.3)",
          }}
        >
          Your Eyes in Orbit
        </Heading>

        <Text
          fontSize={{ base: "xl", md: "2xl" }}
          color="whiteAlpha.800"
          maxW="3xl"
          lineHeight="1.6"
          fontWeight="400"
        >
          Real-time satellite monitoring powered by Sentinel-2 imagery. Define
          areas of interest, receive intelligent alerts, and track Earth's
          changes from space.
        </Text>

        <Flex gap={4} flexWrap="wrap" justify="center" mt={4}>
          <RouterLink to="/signup">
            <Button
              size="xl"
              bg="orbital.electric.500"
              color="gray.950"
              _hover={{
                bg: "orbital.cyan.500",
                transform: "translateY(-2px)",
              }}
              fontWeight="700"
              px={10}
              py={8}
              fontSize="lg"
              transition="all 0.3s"
              fontFamily="heading"
              letterSpacing="wide"
              css={{
                boxShadow:
                  "0 0 60px rgba(0, 212, 255, 0.4), 0 10px 30px rgba(0, 0, 0, 0.3)",
              }}
            >
              Initialize Monitoring
              <FiArrowRight style={{ marginLeft: "10px" }} size={20} />
            </Button>
          </RouterLink>
        </Flex>

        <Grid
          templateColumns={{ base: "repeat(2, 1fr)", md: "repeat(4, 1fr)" }}
          gap={10}
          mt={12}
          w="full"
          maxW="4xl"
        >
          {stats.map((stat, index) => (
            <Box
              key={stat.label}
              textAlign="center"
              p={4}
              borderRadius="lg"
              borderWidth="1px"
              borderColor="whiteAlpha.100"
              bg="whiteAlpha.20"
              css={{
                backdropFilter: "blur(8px)",
                animation: `fadeInUp 0.6s ease-out ${index * 0.1}s backwards`,
                "@keyframes fadeInUp": {
                  from: {
                    opacity: 0,
                    transform: "translateY(20px)",
                  },
                  to: {
                    opacity: 1,
                    transform: "translateY(0)",
                  },
                },
              }}
            >
              <Text
                fontSize="3xl"
                fontWeight="700"
                color="orbital.electric.500"
                fontFamily="heading"
                css={{
                  textShadow: "0 0 20px rgba(0, 212, 255, 0.5)",
                }}
              >
                {stat.value}
              </Text>
              <Text
                fontSize="xs"
                color="whiteAlpha.700"
                mt={2}
                textTransform="uppercase"
                letterSpacing="wider"
                fontWeight="600"
              >
                {stat.label}
              </Text>
            </Box>
          ))}
        </Grid>
      </Flex>
    </Container>
  )
}
