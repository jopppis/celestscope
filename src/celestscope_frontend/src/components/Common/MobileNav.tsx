import { Box, Flex, IconButton, Image, Text } from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import { Link } from "@tanstack/react-router"
import { FaBars } from "react-icons/fa"
import { FiLogOut, FiSettings, FiUser } from "react-icons/fi"

import type { UserPublic } from "@/client"
import {
  DrawerBackdrop,
  DrawerBody,
  DrawerCloseTrigger,
  DrawerContent,
  DrawerRoot,
} from "@/components/ui/drawer"
import {
  MenuContent,
  MenuItem,
  MenuRoot,
  MenuTrigger,
} from "@/components/ui/menu"
import useAuth from "@/hooks/useAuth"
import { DEFAULT_SETTINGS_TAB } from "@/utils/settingsTabs"
import Logo from "/assets/images/logo-64.webp"
import SidebarItems from "./SidebarItems"

interface MobileNavBarProps {
  onOpenMenu: () => void
}

export const MobileNavBar = ({ onOpenMenu }: MobileNavBarProps) => {
  return (
    <Flex
      as="nav"
      display={{ base: "flex", md: "none" }}
      align="center"
      justify="space-between"
      gap={3}
      mb={4}
      px={4}
      py={2.5}
      borderRadius={0}
      bg="ui.surface"
      color="white"
      w="100%"
      aria-label="Mobile navigation"
    >
      <IconButton
        variant="ghost"
        color="inherit"
        aria-label="Open navigation menu"
        onClick={onOpenMenu}
      >
        <FaBars />
      </IconButton>

      <Box flex="1" display="flex" justifyContent="center">
        <Flex align="center" gap={2}>
          <Image src={Logo} alt="CelestScope Logo" height="32px" />
          <Text
            fontSize="lg"
            fontWeight="700"
            fontFamily="heading"
            color="white"
          >
            CelestScope
          </Text>
        </Flex>
      </Box>

      <MobileProfileMenu />
    </Flex>
  )
}

const MobileProfileMenu = () => {
  const { logout } = useAuth()

  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <IconButton
          variant="ghost"
          color="inherit"
          aria-label="Open profile menu"
        >
          <FiUser />
        </IconButton>
      </MenuTrigger>

      <MenuContent>
        <Link to="/dashboard/settings" search={{ tab: DEFAULT_SETTINGS_TAB }}>
          <MenuItem
            closeOnSelect
            value="user-settings-mobile"
            gap={2}
            py={2}
            style={{ cursor: "pointer" }}
          >
            <FiSettings fontSize="18px" />
            <Box flex="1">Settings</Box>
          </MenuItem>
        </Link>

        <MenuItem
          value="logout"
          gap={2}
          py={2}
          onClick={logout}
          style={{ cursor: "pointer" }}
        >
          <FiLogOut />
          Log Out
        </MenuItem>
      </MenuContent>
    </MenuRoot>
  )
}

interface MobileNavDrawerProps {
  open: boolean
  onOpenChange: (next: boolean) => void
}

export const MobileNavDrawer = ({
  open,
  onOpenChange,
}: MobileNavDrawerProps) => {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])
  const { logout } = useAuth()

  return (
    <DrawerRoot
      placement="start"
      open={open}
      onOpenChange={(e) => onOpenChange(e.open)}
    >
      <DrawerBackdrop />
      <DrawerContent maxW="xs" bg="ui.surface">
        <DrawerCloseTrigger />
        <DrawerBody>
          <Flex flexDir="column" justify="space-between" h="full">
            <Box>
              <Link to="/">
                <Flex align="center" gap={3}>
                  <Image src={Logo} alt="CelestScope Logo" height="48px" />
                  <Text
                    fontSize="2xl"
                    fontWeight="700"
                    fontFamily="heading"
                    color="white"
                  >
                    CelestScope
                  </Text>
                </Flex>
              </Link>
              <SidebarItems onClose={() => onOpenChange(false)} />
            </Box>
            <Box>
              <Flex
                as="button"
                onClick={() => {
                  logout()
                  onOpenChange(false)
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
                transition="all 0.3s cubic-bezier(0.4, 0, 0.2, 1)"
              >
                <FiLogOut style={{ color: "white", opacity: 0.9 }} />
                <Text>Log Out</Text>
              </Flex>
              {currentUser?.email && (
                <Text fontSize="sm" p={2} truncate maxW="sm" color="fg.subdued">
                  {currentUser.email}
                </Text>
              )}
            </Box>
          </Flex>
        </DrawerBody>
        <DrawerCloseTrigger />
      </DrawerContent>
    </DrawerRoot>
  )
}
