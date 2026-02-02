import { Box, Container, Heading, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { FiArrowRight } from "react-icons/fi"

import { Button } from "@/components/ui/button"

export default function CTA() {
  return (
    <Box py={20} position="relative" zIndex="1">
      <Container maxW="4xl">
        <Box
          p={{ base: 8, md: 16 }}
          bg="rgba(0, 212, 255, 0.08)"
          borderRadius="3xl"
          borderWidth="1px"
          borderColor="rgba(0, 212, 255, 0.3)"
          textAlign="center"
          css={{
            backdropFilter: "blur(16px)",
            background:
              "linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(0, 255, 245, 0.08) 100%)",
          }}
          _hover={{
            borderColor: "rgba(0, 212, 255, 0.5)",
            boxShadow: "0 12px 48px rgba(0, 212, 255, 0.2)",
          }}
          transition="all 0.3s ease"
        >
          <Heading
            as="h2"
            fontSize={{ base: "3xl", md: "5xl" }}
            fontWeight="800"
            mb={6}
          >
            Start Monitoring Today
          </Heading>
          <Text
            fontSize="xl"
            color="whiteAlpha.700"
            mb={8}
            maxW="2xl"
            mx="auto"
          >
            Join other users monitoring Earth's changes automatically through
            satellite imagery.
          </Text>
          <RouterLink to="/signup">
            <Button
              size="xl"
              bg="orbital.electric.400"
              color="gray.950"
              _hover={{ bg: "orbital.electric.300" }}
              fontWeight="600"
              px={10}
              py={7}
              fontSize="lg"
            >
              Get Started Free
              <FiArrowRight style={{ marginLeft: "8px" }} />
            </Button>
          </RouterLink>
        </Box>
      </Container>
    </Box>
  )
}
