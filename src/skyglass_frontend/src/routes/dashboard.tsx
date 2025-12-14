import { Box, Flex } from "@chakra-ui/react"
import { createFileRoute, Outlet, redirect } from "@tanstack/react-router"
import { useState } from "react"
import { MobileNavBar, MobileNavDrawer } from "@/components/Common/MobileNav"
import { PWAInstallPrompt } from "@/components/Common/PWAInstallPrompt"
import Sidebar from "@/components/Common/Sidebar"
import { SkipLink } from "@/components/Common/SkipLink"
import { ErrorBoundary } from "@/components/ui/error-boundary"
import { isLoggedIn } from "@/hooks/useAuth"

export const Route = createFileRoute("/dashboard")({
  component: Layout,
  beforeLoad: async () => {
    if (!isLoggedIn()) {
      throw redirect({
        to: "/login",
      })
    }
  },
})

function Layout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

  return (
    <Flex h="100vh">
      <SkipLink href="#main-content">Skip to main content</SkipLink>
      <SkipLink href="#navigation">Skip to navigation</SkipLink>
      <Sidebar id="navigation" />
      <Flex
        id="main-content"
        as="main"
        flex="1"
        direction="column"
        p={{ base: 0, md: 6 }}
        overflowY="auto"
        bg={{ _light: "white", _dark: "#141414" }}
      >
        <MobileNavBar onOpenMenu={() => setMobileNavOpen(true)} />
        <MobileNavDrawer
          open={mobileNavOpen}
          onOpenChange={(next) => setMobileNavOpen(next)}
        />
        <Box px={{ base: 4, md: 0 }} py={{ base: 4, md: 0 }}>
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </Box>
      </Flex>
      <PWAInstallPrompt />
    </Flex>
  )
}

export default Layout
