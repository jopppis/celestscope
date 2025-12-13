import { Flex } from "@chakra-ui/react"
import { Outlet, createFileRoute, redirect } from "@tanstack/react-router"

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
        p={6}
        overflowY="auto"
        bg={{ _light: "white", _dark: "#141414" }}
      >
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </Flex>
      <PWAInstallPrompt />
    </Flex>
  )
}

export default Layout
