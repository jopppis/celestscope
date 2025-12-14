import { Box, Flex, IconButton, Image, Text } from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import { Link } from "@tanstack/react-router"
import { useState } from "react"
import { FaBars } from "react-icons/fa"
import { FiLogOut } from "react-icons/fi"

import type { UserPublic } from "@/client"
import useAuth from "@/hooks/useAuth"
import Logo from "/assets/images/logo-wide-small.png"
import {
  DrawerBackdrop,
  DrawerBody,
  DrawerCloseTrigger,
  DrawerContent,
  DrawerRoot,
  DrawerTrigger,
} from "../ui/drawer"
import SidebarItems from "./SidebarItems"
import UserMenu from "./UserMenu"

interface SidebarProps {
  id?: string
}

const Sidebar = ({ id }: SidebarProps) => {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])
  const { logout } = useAuth()
  const [open, setOpen] = useState(false)

  return (
    <>
      {/* Mobile */}
      <DrawerRoot
        placement="start"
        open={open}
        onOpenChange={(e) => setOpen(e.open)}
      >
        <DrawerBackdrop />
        <DrawerTrigger asChild>
          <IconButton
            variant="ghost"
            color="inherit"
            display={{ base: "flex", md: "none" }}
            aria-label="Open Menu"
            position="absolute"
            zIndex="100"
            m={4}
          >
            <FaBars />
          </IconButton>
        </DrawerTrigger>
        <DrawerContent maxW="xs" bg={{ _light: "#064E3B", _dark: "#022c22" }}>
          <DrawerCloseTrigger />
          <DrawerBody>
            <Flex flexDir="column" justify="space-between" h="full">
              <Box>
                <Link to="/">
                  <Image src={Logo} alt="Logo" />
                </Link>
                <SidebarItems onClose={() => setOpen(false)} />
              </Box>
              <Box>
                <Flex
                  as="button"
                  onClick={() => {
                    logout()
                  }}
                  alignItems="center"
                  gap={3}
                  px={4}
                  py={2.5}
                  w="full"
                  borderRadius="lg"
                  fontSize="sm"
                  color="white"
                  _hover={{ bg: "whiteAlpha.200" }}
                  transition="all 0.15s ease"
                >
                  <FiLogOut style={{ color: "white", opacity: 0.9 }} />
                  <Text>Log Out</Text>
                </Flex>
                {currentUser?.email && (
                  <Text
                    fontSize="sm"
                    p={2}
                    truncate
                    maxW="sm"
                    color="whiteAlpha.600"
                  >
                    {currentUser.email}
                  </Text>
                )}
              </Box>
            </Flex>
          </DrawerBody>
          <DrawerCloseTrigger />
        </DrawerContent>
      </DrawerRoot>

      {/* Desktop */}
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

        <Box flex="1">
          <SidebarItems />
        </Box>

        <Box mt="auto" pt={4} borderTopWidth="1px" borderColor="whiteAlpha.300">
          <UserMenu />
        </Box>
      </Flex>
    </>
  )
}

export default Sidebar
