import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"

import { features } from "./content"

export default function Features() {
  return (
    <Box bg="blackAlpha.400" py={20} position="relative" zIndex="1">
      <Container maxW="7xl">
        <Flex direction="column" align="center" gap={4} mb={16}>
          <Text
            fontSize="sm"
            fontWeight="600"
            letterSpacing="wider"
            color="emerald.300"
            textTransform="uppercase"
          >
            Capabilities
          </Text>
          <Heading
            fontSize={{ base: "3xl", md: "5xl" }}
            fontWeight="800"
            textAlign="center"
          >
            Everything You Need to Monitor Earth
          </Heading>
        </Flex>

        <Grid
          templateColumns={{
            base: "1fr",
            md: "repeat(2, 1fr)",
            lg: "repeat(3, 1fr)",
          }}
          gap={8}
        >
          {features.map((feature) => (
            <Box
              key={feature.title}
              p={8}
              bg="whiteAlpha.50"
              borderRadius="xl"
              borderWidth="1px"
              borderColor="whiteAlpha.100"
              transition="all 0.3s"
              _hover={{
                bg: "whiteAlpha.100",
                borderColor: "emerald.400/30",
                transform: "translateY(-4px)",
              }}
            >
              <Box
                p={3}
                bg="emerald.500/10"
                borderRadius="lg"
                w="fit-content"
                mb={4}
              >
                <feature.icon size={24} color="#34D399" />
              </Box>
              <Heading fontSize="xl" fontWeight="700" mb={3}>
                {feature.title}
              </Heading>
              <Text color="whiteAlpha.700" lineHeight="1.7">
                {feature.description}
              </Text>
            </Box>
          ))}
        </Grid>
      </Container>
    </Box>
  )
}
