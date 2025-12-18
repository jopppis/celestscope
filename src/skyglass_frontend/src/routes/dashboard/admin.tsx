import { Box, Container, Heading, Tabs, Text } from "@chakra-ui/react"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { FiActivity, FiClock, FiEye, FiImage, FiUsers } from "react-icons/fi"
import { z } from "zod"

import AdminDashboard from "@/components/Admin/AdminDashboard"
import AdminMonitorings from "@/components/Admin/AdminMonitorings"
import AdminScenes from "@/components/Admin/AdminScenes"
import AdminScheduler from "@/components/Admin/AdminScheduler"
import AdminUsers from "@/components/Admin/AdminUsers"

const adminSearchSchema = z.object({
  page: z.number().catch(1),
  tab: z
    .enum(["dashboard", "users", "monitorings", "scenes", "scheduler"])
    .optional()
    .default("dashboard"),
})

export const Route = createFileRoute("/dashboard/admin")({
  component: Admin,
  validateSearch: (search) => adminSearchSchema.parse(search),
})

function Admin() {
  const navigate = useNavigate({ from: Route.fullPath })
  const { page, tab } = Route.useSearch()

  const setPage = (newPage: number) =>
    navigate({
      search: (prev) => ({ ...prev, page: newPage }),
    })

  const handleTabChange = (details: { value: string | null }) => {
    if (
      details.value &&
      ["dashboard", "users", "monitorings", "scenes", "scheduler"].includes(
        details.value
      )
    ) {
      navigate({
        search: (prev) => ({
          ...prev,
          tab: details.value as
            | "dashboard"
            | "users"
            | "monitorings"
            | "scenes"
            | "scheduler",
        }),
      })
    }
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={2}
      >
        Admin Panel
      </Heading>

      <Tabs.Root value={tab} onValueChange={handleTabChange} variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="dashboard" fontSize={{ base: "xl", lg: "md" }}>
            <FiActivity />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Dashboard
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="users" fontSize={{ base: "xl", lg: "md" }}>
            <FiUsers />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Users
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="monitorings" fontSize={{ base: "xl", lg: "md" }}>
            <FiEye />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Monitorings
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="scenes" fontSize={{ base: "xl", lg: "md" }}>
            <FiImage />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Scenes
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="scheduler" fontSize={{ base: "xl", lg: "md" }}>
            <FiClock />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Scheduler
            </Text>
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="dashboard">
          <Box p={4}>
            <AdminDashboard />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="users">
          <Box p={4}>
            <AdminUsers page={page} setPage={setPage} />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="monitorings">
          <Box p={4}>
            <AdminMonitorings />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scenes">
          <Box p={4}>
            <AdminScenes />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scheduler">
          <Box p={4}>
            <AdminScheduler />
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
