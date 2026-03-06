import { Box, Flex, Text } from "@chakra-ui/react"
import { Link } from "@tanstack/react-router"
import { FaUserAstronaut } from "react-icons/fa"
import { FiLogOut, FiSettings } from "react-icons/fi"

import useAuth from "@/hooks/useAuth"
import { DEFAULT_SETTINGS_TAB } from "@/utils/settingsTabs"
import { MenuContent, MenuItem, MenuRoot, MenuTrigger } from "../ui/menu"

const UserMenu = () => {
  const { user, logout } = useAuth()

  const handleLogout = async () => {
    logout()
  }

  return (
    <MenuRoot>
      <MenuTrigger asChild>
        <Flex
          data-testid="user-menu"
          align="center"
          gap={3}
          px={3}
          py={2.5}
          borderRadius="lg"
          cursor="pointer"
          color="white"
          bg="whiteAlpha.200"
          _hover={{ bg: "whiteAlpha.300" }}
          transition="all 0.2s"
        >
          <FaUserAstronaut fontSize="18" color="#6EE7B7" />
          <Box flex="1" minW={0}>
            <Text fontSize="sm" fontWeight="500" truncate>
              {user?.full_name || "User"}
            </Text>
            <Text fontSize="xs" color="whiteAlpha.800" truncate>
              {user?.email}
            </Text>
          </Box>
        </Flex>
      </MenuTrigger>

      <MenuContent>
        <Link to="/dashboard/settings" search={{ tab: DEFAULT_SETTINGS_TAB }}>
          <MenuItem
            closeOnSelect
            value="user-settings"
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
          onClick={handleLogout}
          style={{ cursor: "pointer" }}
        >
          <FiLogOut />
          Log Out
        </MenuItem>
      </MenuContent>
    </MenuRoot>
  )
}

export default UserMenu
