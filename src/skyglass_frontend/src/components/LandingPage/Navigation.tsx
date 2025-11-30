import { Box, Container, Flex, Text } from "@chakra-ui/react"
import { FiGlobe } from "react-icons/fi"

import { Button } from "@/components/ui/button"
import { getDashboardUrl } from "@/config"

export default function Navigation() {
  return (
    <Box
      as="nav"
      position="sticky"
      top="0"
      zIndex="10"
      borderBottomWidth="1px"
      borderColor="whiteAlpha.100"
      bg="blackAlpha.500"
      css={{
        backdropFilter: "blur(12px)",
      }}
    >
      <Container maxW="7xl" py={4}>
        <Flex justify="space-between" align="center">
          <Flex align="center" gap={2}>
            <FiGlobe size={28} color="#22d3ee" />
            <Text fontSize="2xl" fontWeight="700" letterSpacing="tight">
              Skyglass
            </Text>
          </Flex>
          <Flex gap={4} align="center">
            <a href={getDashboardUrl("/login")}>
              <Button variant="ghost" size="md" color="whiteAlpha.900">
                Log In
              </Button>
            </a>
            <a href={getDashboardUrl("/signup")}>
              <Button
                size="md"
                bg="cyan.400"
                color="gray.950"
                _hover={{ bg: "cyan.300" }}
                fontWeight="600"
              >
                Get Started
              </Button>
            </a>
          </Flex>
        </Flex>
      </Container>
    </Box>
  )
}
