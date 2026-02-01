import { Box, Container, Flex, Grid, Text } from "@chakra-ui/react"
import { FiGlobe } from "react-icons/fi"

import { footerLinks } from "./content"

export default function Footer() {
  return (
    <Box
      py={12}
      position="relative"
      zIndex="1"
      css={{
        background:
          "linear-gradient(to top, rgba(0, 5, 16, 0.95) 0%, rgba(0, 5, 16, 0.5) 100%)",
      }}
    >
      <Container maxW="7xl">
        <Grid
          templateColumns={{ base: "1fr", md: "repeat(4, 1fr)" }}
          gap={8}
          mb={8}
        >
          <Box>
            <Flex align="center" gap={2} mb={4}>
              <FiGlobe size={24} color="#33C1FF" />
              <Text fontSize="xl" fontWeight="700">
                CelestScope
              </Text>
            </Flex>
            <Text fontSize="sm" color="whiteAlpha.800" lineHeight="1.7">
              Satellite imagery monitoring using sky as your personal spyglass.
            </Text>
          </Box>

          <Box>
            <Text
              fontSize="sm"
              fontWeight="700"
              mb={4}
              color="orbital.electric.300"
            >
              Product
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.product.map((item) => (
                <a key={item.label} href={item.href}>
                  <Text
                    fontSize="sm"
                    color="whiteAlpha.800"
                    _hover={{ color: "white" }}
                    cursor="pointer"
                  >
                    {item.label}
                  </Text>
                </a>
              ))}
            </Flex>
          </Box>

          <Box>
            <Text
              fontSize="sm"
              fontWeight="700"
              mb={4}
              color="orbital.electric.300"
            >
              Company
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.company.map((item) => (
                <a key={item.label} href={item.href}>
                  <Text
                    fontSize="sm"
                    color="whiteAlpha.800"
                    _hover={{ color: "white" }}
                    cursor="pointer"
                  >
                    {item.label}
                  </Text>
                </a>
              ))}
            </Flex>
          </Box>

          <Box>
            <Text
              fontSize="sm"
              fontWeight="700"
              mb={4}
              color="orbital.electric.300"
            >
              Legal
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.legal.map((item) => (
                <a key={item.label} href={item.href}>
                  <Text
                    fontSize="sm"
                    color="whiteAlpha.800"
                    _hover={{ color: "white" }}
                    cursor="pointer"
                  >
                    {item.label}
                  </Text>
                </a>
              ))}
            </Flex>
          </Box>
        </Grid>

        <Box
          pt={8}
          borderTopWidth="1px"
          borderColor="whiteAlpha.100"
          textAlign="center"
        >
          <Text fontSize="sm" color="whiteAlpha.600">
            © {new Date().getFullYear()} CelestScope. All rights reserved.
            Powered by Sentinel-2 satellite imagery.
          </Text>
        </Box>
      </Container>
    </Box>
  )
}
