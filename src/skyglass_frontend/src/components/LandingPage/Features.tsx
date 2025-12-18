import { Box, Container, Flex, Grid, Heading, Text } from "@chakra-ui/react"

import { features } from "./content"

export default function Features() {
  return (
    <Box
      bg="rgba(10, 22, 40, 0.6)"
      py={24}
      position="relative"
      zIndex="1"
      css={{
        backdropFilter: "blur(10px)",
      }}
    >
      <Container maxW="7xl">
        <Flex direction="column" align="center" gap={3} mb={20}>
          <Text
            fontSize="xs"
            fontWeight="700"
            letterSpacing="0.2em"
            color="orbital.electric.500"
            textTransform="uppercase"
            fontFamily="heading"
          >
            System Capabilities
          </Text>
          <Heading
            fontSize={{ base: "4xl", md: "6xl" }}
            fontWeight="700"
            textAlign="center"
            maxW="4xl"
          >
            Complete Orbital Monitoring Suite
          </Heading>
        </Flex>

        <Grid
          templateColumns={{
            base: "1fr",
            md: "repeat(2, 1fr)",
            lg: "repeat(3, 1fr)",
          }}
          gap={6}
        >
          {features.map((feature, index) => (
            <Box
              key={feature.title}
              p={8}
              bg="rgba(19, 31, 53, 0.4)"
              borderRadius="xl"
              borderWidth="1px"
              borderColor="rgba(0, 212, 255, 0.2)"
              transition="all 0.3s"
              position="relative"
              overflow="hidden"
              css={{
                backdropFilter: "blur(12px)",
                animation: `fadeIn 0.5s ease-out ${index * 0.1}s backwards`,
                "@keyframes fadeIn": {
                  from: { opacity: 0, transform: "translateY(20px)" },
                  to: { opacity: 1, transform: "translateY(0)" },
                },
              }}
              _hover={{
                borderColor: "orbital.electric.500",
                transform: "translateY(-4px)",
                bg: "rgba(19, 31, 53, 0.6)",
                boxShadow: "0 0 30px rgba(0, 212, 255, 0.2)",
              }}
              _before={{
                content: '""',
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                height: "2px",
                bgGradient:
                  "linear(to-r, transparent, orbital.electric.500, transparent)",
                opacity: 0,
                transition: "opacity 0.3s",
              }}
              _after={{
                content: '""',
                position: "absolute",
                inset: 0,
                borderRadius: "xl",
                padding: "1px",
                background:
                  "linear-gradient(135deg, rgba(0, 212, 255, 0.3), transparent)",
                mask: "linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)",
                maskComposite: "exclude",
                opacity: 0,
                transition: "opacity 0.3s",
              }}
            >
              <Box
                p={3}
                bg="rgba(0, 212, 255, 0.1)"
                borderRadius="lg"
                w="fit-content"
                mb={5}
                borderWidth="1px"
                borderColor="rgba(0, 212, 255, 0.3)"
              >
                <feature.icon size={26} color="#00D4FF" />
              </Box>
              <Heading
                fontSize="xl"
                fontWeight="700"
                mb={3}
                fontFamily="heading"
              >
                {feature.title}
              </Heading>
              <Text color="whiteAlpha.700" lineHeight="1.7" fontSize="sm">
                {feature.description}
              </Text>
            </Box>
          ))}
        </Grid>
      </Container>
    </Box>
  )
}
