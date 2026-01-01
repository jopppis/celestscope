import { Box, Flex, Icon, Text } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { Link as RouterLink, useRouterState } from "@tanstack/react-router"
import {
  FiBell,
  FiBriefcase,
  FiHome,
  FiImage,
  FiMap,
  FiSettings,
  FiUsers,
} from "react-icons/fi"
import type { IconType } from "react-icons/lib"

import type { UserPublic } from "@/client"
import { UsersService } from "@/client"
import { isLoggedIn } from "@/hooks/useAuth"
import { clearNavStack } from "@/utils"

const items = [
  { icon: FiHome, title: "Dashboard", path: "/dashboard" },
  { icon: FiMap, title: "Map", path: "/dashboard/map" },
  {
    icon: FiBriefcase,
    title: "Monitorings",
    path: "/dashboard/monitorings/",
  },
  { icon: FiImage, title: "Scenes", path: "/dashboard/scenes/" },
  { icon: FiBell, title: "Alerts", path: "/dashboard/alerts/" },
  { icon: FiSettings, title: "Settings", path: "/dashboard/settings" },
]

interface SidebarItemsProps {
  onClose?: () => void
}

interface Item {
  icon: IconType
  title: string
  path: string
}

const SidebarItems = ({ onClose }: SidebarItemsProps) => {
  const { data: currentUser } = useQuery<UserPublic | null, Error>({
    queryKey: ["currentUser"],
    queryFn: UsersService.readUserMe,
    enabled: isLoggedIn(),
  })
  const routerState = useRouterState()
  const currentPath = routerState.location.pathname

  const finalItems: Item[] =
    currentUser?.role === "ADMIN"
      ? [...items, { icon: FiUsers, title: "Admin", path: "/dashboard/admin" }]
      : items

  const listItems = finalItems.map(({ icon, title, path }) => {
    const isActive =
      path === "/"
        ? currentPath === "/"
        : path === "/dashboard"
          ? currentPath === "/dashboard"
          : currentPath.startsWith(path)

    const handleClick = () => {
      clearNavStack()
      onClose?.()
    }

    return (
      // @ts-expect-error - TanStack Router strict types don't recognize route defaults
      <RouterLink key={title} to={path} onClick={handleClick}>
        <Flex
          gap={3}
          px={4}
          py={2.5}
          mb={1}
          borderRadius="lg"
          alignItems="center"
          fontSize="sm"
          fontWeight={isActive ? "600" : "500"}
          bg={isActive ? "whiteAlpha.300" : "transparent"}
          color="white"
          _hover={{
            bg: isActive ? "whiteAlpha.400" : "whiteAlpha.200",
          }}
          transition="all 0.2s"
        >
          <Icon
            as={icon}
            boxSize={5}
            color={isActive ? "#6EE7B7" : "whiteAlpha.900"}
          />
          <Text>{title}</Text>
        </Flex>
      </RouterLink>
    )
  })

  return (
    <Flex direction="column" gap={1}>
      <Text
        fontSize="xs"
        px={4}
        py={2}
        fontWeight="600"
        textTransform="uppercase"
        letterSpacing="wider"
        color="whiteAlpha.600"
      >
        Menu
      </Text>
      <Box>{listItems}</Box>
    </Flex>
  )
}

export default SidebarItems
