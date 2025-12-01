import { Box, Container, Flex, Grid, Text } from "@chakra-ui/react"
import { FiGlobe } from "react-icons/fi"

import { footerLinks } from "./content"

export default function Footer() {
  return (
    <Box bg="blackAlpha.600" py={12} position="relative" zIndex="1">
      <Container maxW="7xl">
        <Grid
          templateColumns={{ base: "1fr", md: "repeat(4, 1fr)" }}
          gap={8}
          mb={8}
        >
          <Box>
            <Flex align="center" gap={2} mb={4}>
              <FiGlobe size={24} color="#22d3ee" />
              <Text fontSize="xl" fontWeight="700">
                Skyglass
              </Text>
            </Flex>
            <Text fontSize="sm" color="whiteAlpha.600" lineHeight="1.7">
              Democratizing access to Earth observation insights through
              satellite imagery and AI.
            </Text>
          </Box>

          <Box>
            <Text fontSize="sm" fontWeight="700" mb={4} color="cyan.300">
              Product
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.product.map((item) => (
                <Text
                  key={item}
                  fontSize="sm"
                  color="whiteAlpha.600"
                  _hover={{ color: "white" }}
                  cursor="pointer"
                >
                  {item}
                </Text>
              ))}
            </Flex>
          </Box>

          <Box>
            <Text fontSize="sm" fontWeight="700" mb={4} color="cyan.300">
              Company
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.company.map((item) => (
                <Text
                  key={item}
                  fontSize="sm"
                  color="whiteAlpha.600"
                  _hover={{ color: "white" }}
                  cursor="pointer"
                >
                  {item}
                </Text>
              ))}
            </Flex>
          </Box>

          <Box>
            <Text fontSize="sm" fontWeight="700" mb={4} color="cyan.300">
              Legal
            </Text>
            <Flex direction="column" gap={2}>
              {footerLinks.legal.map((item) => (
                <Text
                  key={item}
                  fontSize="sm"
                  color="whiteAlpha.600"
                  _hover={{ color: "white" }}
                  cursor="pointer"
                >
                  {item}
                </Text>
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
            © {new Date().getFullYear()} Skyglass. All rights reserved. Powered
            by Sentinel-2 satellite imagery.
          </Text>
        </Box>
      </Container>
    </Box>
  )
}
