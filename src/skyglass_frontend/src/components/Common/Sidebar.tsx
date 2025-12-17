import { Box, Flex, Image } from "@chakra-ui/react"
import { Link } from "@tanstack/react-router"

import Logo from "/assets/images/logo-wide-small.png"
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
      bg={{ _light: "#064E3B", _dark: "#022c22" }}
      top={0}
      minW="xs"
      h="100vh"
      py={5}
      px={4}
      aria-label="Main navigation"
    >
      <Link to="/">
        <Image src={Logo} alt="Logo" />
      </Link>

      <Box flex="1" mt={8}>
        <SidebarItems />
      </Box>

      <Box mt="auto" pt={4} borderTopWidth="1px" borderColor="whiteAlpha.300">
        <UserMenu />
      </Box>
    </Flex>
  )
}

export default Sidebar
