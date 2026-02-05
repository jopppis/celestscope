import { Box, Flex, Image, Text } from "@chakra-ui/react"
import { Link } from "@tanstack/react-router"

import Logo from "/assets/images/logo-64.webp"
import SidebarItems from "./SidebarItems"
import UserMenu from "./UserMenu"

interface SidebarProps {
  id?: string
}

const Sidebar = ({ id }: SidebarProps) => {
  return (
    <Flex
      id={id}
      as="nav"
      display={{ base: "none", md: "flex" }}
      flexDirection="column"
      position="sticky"
      bg="ui.surface"
      top={0}
      minW="xs"
      h="100vh"
      py={5}
      px={4}
      aria-label="Main navigation"
      borderRightWidth="1px"
      borderColor="border"
      css={{
        backdropFilter: "blur(10px)",
      }}
    >
      <Link to="/">
        <Flex align="center" gap={3}>
          <Image src={Logo} alt="CelestScope Logo" height="64px" />
          <Text
            fontSize="3xl"
            fontWeight="700"
            fontFamily="heading"
            color="white"
          >
            CelestScope
          </Text>
        </Flex>
      </Link>

      <Box flex="1" mt={8}>
        <SidebarItems />
      </Box>

      <Box mt="auto" pt={4} borderTopWidth="1px" borderColor="accent/20">
        <UserMenu />
      </Box>
    </Flex>
  )
}

export default Sidebar
