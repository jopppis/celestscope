import { Box, Container, Heading, Text } from "@chakra-ui/react"
import { Link as RouterLink } from "@tanstack/react-router"
import { FiArrowRight } from "react-icons/fi"

import { Button } from "@/components/ui/button"

export default function CTA() {
  return (
    <Box bg="blackAlpha.400" py={20} position="relative" zIndex="1">
      <Container maxW="4xl">
        <Box
          p={{ base: 8, md: 16 }}
          bg="gradient-to-br from-orbital.electric.500/20 to-orbital.amber.500/20"
          borderRadius="3xl"
          borderWidth="1px"
          borderColor="orbital.electric.400/30"
          textAlign="center"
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
            Join thousands of users monitoring Earth's changes with satellite
            imagery and AI.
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
