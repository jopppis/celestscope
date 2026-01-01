import { Container, Heading, Tabs, Text } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"
import type { ElementType } from "react"
import {
  FiAlertTriangle,
  FiBell,
  FiDownload,
  FiInfo,
  FiLock,
  FiSun,
  FiTerminal,
  FiUser,
} from "react-icons/fi"

import About from "@/components/UserSettings/About"
import Appearance from "@/components/UserSettings/Appearance"
import ChangePassword from "@/components/UserSettings/ChangePassword"
import DataExport from "@/components/UserSettings/DataExport"
import Debug from "@/components/UserSettings/Debug"
import DeleteAccount from "@/components/UserSettings/DeleteAccount"
import Notifications from "@/components/UserSettings/Notifications"
import UserInformation from "@/components/UserSettings/UserInformation"
import useAuth from "@/hooks/useAuth"

interface TabConfig {
  value: string
  title: string
  icon: ElementType
  component: ElementType
  adminOnly?: boolean
}

const tabsConfig: TabConfig[] = [
  {
    value: "my-profile",
    title: "Profile",
    icon: FiUser,
    component: UserInformation,
  },
  {
    value: "password",
    title: "Password",
    icon: FiLock,
    component: ChangePassword,
  },
  {
    value: "notifications",
    title: "Notifications",
    icon: FiBell,
    component: Notifications,
  },
  {
    value: "appearance",
    title: "Appearance",
    icon: FiSun,
    component: Appearance,
  },
  {
    value: "data-export",
    title: "Export",
    icon: FiDownload,
    component: DataExport,
  },
  {
    value: "debug",
    title: "Debug",
    icon: FiTerminal,
    component: Debug,
    adminOnly: true,
  },
  { value: "about", title: "About", icon: FiInfo, component: About },
  {
    value: "danger-zone",
    title: "Danger",
    icon: FiAlertTriangle,
    component: DeleteAccount,
  },
]

export const Route = createFileRoute("/dashboard/settings")({
  component: UserSettings,
})

function UserSettings() {
  const { user: currentUser } = useAuth()
  const isAdmin = currentUser?.role === "ADMIN"

  const finalTabs = tabsConfig.filter((tab) => {
    if (isAdmin && tab.value === "danger-zone") return false
    if (!isAdmin && tab.adminOnly) return false
    return true
  })

  if (!currentUser) {
    return null
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={2}
      >
        Settings
      </Heading>

      <Tabs.Root defaultValue="my-profile" variant="subtle">
        <Tabs.List>
          {finalTabs.map((tab) => (
            <Tabs.Trigger
              key={tab.value}
              value={tab.value}
              fontSize={{ base: "xl", lg: "md" }}
            >
              <tab.icon />
              <Text
                display={{ base: "none", lg: "inline" }}
                ml={1}
                fontSize="sm"
              >
                {tab.title}
              </Text>
            </Tabs.Trigger>
          ))}
        </Tabs.List>
        {finalTabs.map((tab) => (
          <Tabs.Content key={tab.value} value={tab.value}>
            <tab.component />
          </Tabs.Content>
        ))}
      </Tabs.Root>
    </Container>
  )
}
