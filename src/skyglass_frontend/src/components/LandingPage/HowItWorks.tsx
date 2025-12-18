import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"

import { processSteps } from "./content"

export default function HowItWorks() {
  return (
    <Box bg="blackAlpha.400" py={20} position="relative" zIndex="1">
      <Container maxW="7xl">
        <Flex direction="column" align="center" gap={4} mb={16}>
          <Text
            fontSize="sm"
            fontWeight="600"
            letterSpacing="wider"
            color="orbital.electric.300"
            textTransform="uppercase"
          >
            Process
          </Text>
          <Heading
            as="h2"
            fontSize={{ base: "3xl", md: "5xl" }}
            fontWeight="800"
            textAlign="center"
          >
            How Skyglass Works
          </Heading>
        </Flex>

        <Grid templateColumns={{ base: "1fr", md: "repeat(4, 1fr)" }} gap={8}>
          {processSteps.map((item) => (
            <Box key={item.step} textAlign="center">
              <Text
                fontSize="5xl"
                fontWeight="900"
                color="orbital.electric.400/20"
                mb={4}
                lineHeight="1"
              >
                {item.step}
              </Text>
              <Heading as="h3" fontSize="xl" fontWeight="700" mb={3}>
                {item.title}
              </Heading>
              <Text color="whiteAlpha.700" lineHeight="1.7" fontSize="sm">
                {item.description}
              </Text>
            </Box>
          ))}
        </Grid>
      </Container>
    </Box>
  )
}
