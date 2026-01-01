import { Box, Flex } from "@chakra-ui/react"
import { createFileRoute, Outlet, redirect } from "@tanstack/react-router"
import { useState } from "react"
import DebugConsole from "@/components/Common/DebugConsole"
import { MobileNavBar, MobileNavDrawer } from "@/components/Common/MobileNav"
import { PWAInstallPrompt } from "@/components/Common/PWAInstallPrompt"
import Sidebar from "@/components/Common/Sidebar"
import { SkipLink } from "@/components/Common/SkipLink"
import { ErrorBoundary } from "@/components/ui/error-boundary"
import useAuth, { isLoggedIn } from "@/hooks/useAuth"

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
  const { user } = useAuth()

  return (
    <Flex h="100vh" bg={{ _light: "bg", _dark: "bg" }}>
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
        bg={{ _light: "bg", _dark: "bg" }}
        position="relative"
        _before={{
          content: '""',
          position: "fixed",
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          bg: {
            _light: "bg",
            _dark: `radial-gradient(ellipse 80% 50% at 50% -20%, rgba(0, 212, 255, 0.05), transparent),
                    radial-gradient(ellipse 60% 40% at 80% 60%, rgba(0, 163, 204, 0.03), transparent)`,
          },
          zIndex: -1,
          pointerEvents: "none",
        }}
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
      {user?.debug_mode && <DebugConsole />}
    </Flex>
  )
}

export default Layout
