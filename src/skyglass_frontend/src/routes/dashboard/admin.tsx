import { Box, Container, Heading, Tabs } from "@chakra-ui/react"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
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
      <Heading size="lg" pt={12} pb={4}>
        Admin Panel
      </Heading>

      <Tabs.Root value={tab} onValueChange={handleTabChange} variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="dashboard">Dashboard</Tabs.Trigger>
          <Tabs.Trigger value="users">Users Management</Tabs.Trigger>
          <Tabs.Trigger value="monitorings">Monitoring Management</Tabs.Trigger>
          <Tabs.Trigger value="scenes">Scene Management</Tabs.Trigger>
          <Tabs.Trigger value="scheduler">Scheduler Management</Tabs.Trigger>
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
