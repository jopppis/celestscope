import { Flex } from "@chakra-ui/react"
import { Outlet, createFileRoute, redirect } from "@tanstack/react-router"

import Navbar from "@/components/Common/Navbar"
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
    <Flex direction="column" h="100vh">
      <SkipLink href="#main-content">Skip to main content</SkipLink>
      <SkipLink href="#navigation">Skip to navigation</SkipLink>
      <Navbar />
      <Flex flex="1" overflow="hidden">
        <Sidebar id="navigation" />
        <Flex
          id="main-content"
          as="main"
          flex="1"
          direction="column"
          p={4}
          overflowY="auto"
        >
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </Flex>
      </Flex>
      <PWAInstallPrompt />
    </Flex>
  )
}

export default Layout
