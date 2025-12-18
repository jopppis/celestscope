import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"

import { useCases } from "./content"

export default function UseCases() {
  return (
    <Container maxW="7xl" py={20} position="relative" zIndex="1">
      <Flex direction="column" align="center" gap={4} mb={16}>
        <Text
          fontSize="sm"
          fontWeight="600"
          letterSpacing="wider"
          color="orbital.electric.300"
          textTransform="uppercase"
        >
          Use Cases
        </Text>
        <Heading
          as="h2"
          fontSize={{ base: "3xl", md: "5xl" }}
          fontWeight="800"
          textAlign="center"
        >
          Trusted By Industries Worldwide
        </Heading>
      </Flex>

      <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)" }} gap={8}>
        {useCases.map((useCase) => (
          <Box
            key={useCase.title}
            p={8}
            bg="gradient-to-br from-whiteAlpha.50 to-transparent"
            borderRadius="2xl"
            borderWidth="1px"
            borderColor="whiteAlpha.100"
          >
            <Heading as="h3" fontSize="2xl" fontWeight="700" mb={4}>
              {useCase.title}
            </Heading>
            <Text color="whiteAlpha.700" lineHeight="1.7" mb={6}>
              {useCase.description}
            </Text>
            <Flex gap={2} flexWrap="wrap">
              {useCase.tags.map((tag) => (
                <Box
                  key={tag}
                  px={3}
                  py={1}
                  bg="orbital.electric.500/10"
                  borderRadius="md"
                  fontSize="xs"
                  fontWeight="500"
                  color="orbital.electric.300"
                >
                  {tag}
                </Box>
              ))}
            </Flex>
          </Box>
        ))}
      </Grid>
    </Container>
  )
}
