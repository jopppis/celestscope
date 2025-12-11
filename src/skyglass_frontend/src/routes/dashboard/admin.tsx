import { Box, Container, Heading, Tabs } from "@chakra-ui/react"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { z } from "zod"

import AdminDashboard from "@/components/Admin/AdminDashboard"
import AdminScheduler from "@/components/Admin/AdminScheduler"
import AdminUsers from "@/components/Admin/AdminUsers"

const adminSearchSchema = z.object({
  page: z.number().catch(1),
})

export const Route = createFileRoute("/dashboard/admin")({
  component: Admin,
  validateSearch: (search) => adminSearchSchema.parse(search),
})

function Admin() {
  const navigate = useNavigate({ from: Route.fullPath })
  const { page } = Route.useSearch()

  const setPage = (newPage: number) =>
    navigate({
      search: (prev: { page: number }) => ({ ...prev, page: newPage }),
    })

  return (
    <Container maxW="full">
      <Heading size="lg" pt={12} pb={4}>
        Admin Panel
      </Heading>

      <Tabs.Root defaultValue="dashboard" variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="dashboard">Dashboard</Tabs.Trigger>
          <Tabs.Trigger value="users">Users Management</Tabs.Trigger>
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

        <Tabs.Content value="scheduler">
          <Box p={4}>
            <AdminScheduler />
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
