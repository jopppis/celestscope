import {
  Container,
  Flex,
  Heading,
  IconButton,
  Tabs,
  Text,
} from "@chakra-ui/react"
import { createFileRoute, getRouteApi } from "@tanstack/react-router"
import {
  type ElementType,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react"
import { FiChevronLeft, FiChevronRight } from "react-icons/fi"
import { z } from "zod"
import About from "@/components/UserSettings/About"
import Appearance from "@/components/UserSettings/Appearance"
import ChangePassword from "@/components/UserSettings/ChangePassword"
import DataExport from "@/components/UserSettings/DataExport"
import Debug from "@/components/UserSettings/Debug"
import DeleteAccount from "@/components/UserSettings/DeleteAccount"
import Notifications from "@/components/UserSettings/Notifications"
import UserInformation from "@/components/UserSettings/UserInformation"
import useAuth from "@/hooks/useAuth"
import {
  DEFAULT_SETTINGS_TAB,
  isSettingsTab,
  resolveSettingsTab,
  type SettingsTab,
  settingsTabValues,
} from "@/utils/settingsTabs"

interface TabConfig {
  value: SettingsTab
  title: string
  component: ElementType
  adminOnly?: boolean
}

const tabsConfig: TabConfig[] = [
  {
    value: "my-profile",
    title: "Profile",
    component: UserInformation,
  },
  {
    value: "password",
    title: "Password",
    component: ChangePassword,
  },
  {
    value: "notifications",
    title: "Notifications",
    component: Notifications,
  },
  {
    value: "appearance",
    title: "Appearance",
    component: Appearance,
  },
  {
    value: "data-export",
    title: "Export",
    component: DataExport,
  },
  {
    value: "debug",
    title: "Debug",
    component: Debug,
    adminOnly: true,
  },
  { value: "about", title: "About", component: About },
  {
    value: "danger-zone",
    title: "Danger",
    component: DeleteAccount,
  },
]

const settingsSearchSchema = z.object({
  tab: z.enum(settingsTabValues).optional().default(DEFAULT_SETTINGS_TAB),
})

export const Route = createFileRoute("/dashboard/settings")({
  component: UserSettings,
  validateSearch: (search) => settingsSearchSchema.parse(search),
})

const routeApi = getRouteApi("/dashboard/settings")

function UserSettings() {
  const { tab } = routeApi.useSearch()
  const navigate = routeApi.useNavigate()
  const { user: currentUser } = useAuth()
  const isAdmin = currentUser?.role === "ADMIN"

  const finalTabs = tabsConfig.filter((tab) => {
    if (isAdmin && tab.value === "danger-zone") return false
    if (!isAdmin && tab.adminOnly) return false
    return true
  })

  const accessibleTabValues = finalTabs.map(
    (availableTab) => availableTab.value
  )
  const activeTab = resolveSettingsTab(tab, accessibleTabValues)

  const handleTabChange = (details: { value: string | null }) => {
    const selectedTab = details.value

    if (!selectedTab || !isSettingsTab(selectedTab)) {
      return
    }

    if (!accessibleTabValues.includes(selectedTab)) {
      return
    }

    navigate({
      search: (prev) => ({ ...prev, tab: selectedTab }),
      replace: true,
    })
  }

  const scrollRef = useRef<HTMLDivElement>(null)
  const [canScrollLeft, setCanScrollLeft] = useState(false)
  const [canScrollRight, setCanScrollRight] = useState(false)

  const checkScroll = useCallback(() => {
    if (scrollRef.current) {
      const { scrollLeft, scrollWidth, clientWidth } = scrollRef.current
      setCanScrollLeft(scrollLeft > 0)
      setCanScrollRight(scrollLeft + clientWidth < scrollWidth - 1)
    }
  }, [])

  useEffect(() => {
    const el = scrollRef.current
    if (!el) return

    checkScroll()

    const handleScroll = () => checkScroll()
    el.addEventListener("scroll", handleScroll)

    const observer = new ResizeObserver(() => checkScroll())
    observer.observe(el)

    return () => {
      el.removeEventListener("scroll", handleScroll)
      observer.disconnect()
    }
  }, [checkScroll])

  useEffect(() => {
    if (!currentUser || tab === activeTab) {
      return
    }

    navigate({
      search: (prev) => ({ ...prev, tab: activeTab }),
      replace: true,
    })
  }, [activeTab, currentUser, navigate, tab])

  const scroll = (direction: "left" | "right") => {
    if (scrollRef.current) {
      const scrollAmount = 200
      scrollRef.current.scrollBy({
        left: direction === "left" ? -scrollAmount : scrollAmount,
        behavior: "smooth",
      })
    }
  }

  if (!currentUser) {
    return null
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={{ base: 1, md: 2 }}
      >
        Settings
      </Heading>

      <Tabs.Root
        value={activeTab}
        onValueChange={handleTabChange}
        variant="subtle"
      >
        <Flex align="center" position="relative" mb={2}>
          <IconButton
            aria-label="Scroll Left"
            variant="ghost"
            size="sm"
            onClick={() => scroll("left")}
            display={{
              base: canScrollLeft ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronLeft />
          </IconButton>
          <Tabs.List
            ref={scrollRef}
            overflowX="auto"
            whiteSpace="nowrap"
            scrollbarWidth="none"
            flex="1"
            maxW="100%"
            css={{
              "&::-webkit-scrollbar": { display: "none" },
              msOverflowStyle: "none",
            }}
          >
            {finalTabs.map((tab) => (
              <Tabs.Trigger
                key={tab.value}
                value={tab.value}
                fontSize="sm"
                flexShrink={0}
              >
                <Text>{tab.title}</Text>
              </Tabs.Trigger>
            ))}
          </Tabs.List>
          <IconButton
            aria-label="Scroll Right"
            variant="ghost"
            size="sm"
            onClick={() => scroll("right")}
            display={{
              base: canScrollRight ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronRight />
          </IconButton>
        </Flex>
        {finalTabs.map((tab) => (
          <Tabs.Content key={tab.value} value={tab.value}>
            <tab.component />
          </Tabs.Content>
        ))}
      </Tabs.Root>
    </Container>
  )
}
