import { Box, Flex, Icon, Text } from "@chakra-ui/react"
import { useQueryClient } from "@tanstack/react-query"
import { Link as RouterLink } from "@tanstack/react-router"
import {
  FiBriefcase,
  FiGlobe,
  FiHome,
  FiMap,
  FiSettings,
  FiUsers,
} from "react-icons/fi"
import type { IconType } from "react-icons/lib"

import type { UserPublic } from "@/client"

const items = [
  { icon: FiHome, title: "Dashboard", path: "/dashboard" },
  { icon: FiMap, title: "Map", path: "/dashboard/map" },
  {
    icon: FiBriefcase,
    title: "Monitorings",
    path: "/dashboard/monitorings/",
  },
  { icon: FiSettings, title: "User Settings", path: "/dashboard/settings" },
  { icon: FiGlobe, title: "Landing Page", path: "/" },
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
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])

  const finalItems: Item[] =
    currentUser?.role === "ADMIN"
      ? [
          ...items.slice(0, items.length - 1),
          { icon: FiUsers, title: "Admin", path: "/dashboard/admin" },
          items[items.length - 1],
        ]
      : items

  const listItems = finalItems.map(({ icon, title, path }) => {
    return (
      // @ts-expect-error - TanStack Router strict types don't recognize route defaults
      <RouterLink key={title} to={path} onClick={onClose}>
        <Flex
          gap={4}
          px={4}
          py={2}
          _hover={{
            background: "gray.subtle",
          }}
          alignItems="center"
          fontSize="sm"
        >
          <Icon as={icon} alignSelf="center" />
          <Text ml={2}>{title}</Text>
        </Flex>
      </RouterLink>
    )
  })

  return (
    <>
      <Text fontSize="xs" px={4} py={2} fontWeight="bold">
        Menu
      </Text>
      <Box>{listItems}</Box>
    </>
  )
}

export default SidebarItems
