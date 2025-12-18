import { Box, Flex, Image, Text } from "@chakra-ui/react"
import { Link } from "@tanstack/react-router"

import Logo from "/assets/images/logo.png"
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
      bg={{ _light: "ui.surface", _dark: "ui.surface" }}
      top={0}
      minW="xs"
      h="100vh"
      py={5}
      px={4}
      aria-label="Main navigation"
      borderRightWidth="1px"
      borderColor={{ _light: "border", _dark: "rgba(0, 212, 255, 0.15)" }}
      css={{
        backdropFilter: "blur(10px)",
      }}
    >
      <Link to="/">
        <Flex align="center" gap={3}>
          <Image src={Logo} alt="Skyglass Logo" height="64px" />
          <Text
            fontSize="3xl"
            fontWeight="700"
            fontFamily="heading"
            color={{ _light: "gray.900", _dark: "white" }}
          >
            Skyglass
          </Text>
        </Flex>
      </Link>

      <Box flex="1" mt={8}>
        <SidebarItems />
      </Box>

      <Box
        mt="auto"
        pt={4}
        borderTopWidth="1px"
        borderColor="rgba(0, 212, 255, 0.2)"
      >
        <UserMenu />
      </Box>
    </Flex>
  )
}

export default Sidebar
