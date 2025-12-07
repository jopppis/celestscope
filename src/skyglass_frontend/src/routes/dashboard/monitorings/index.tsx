import {
  Badge,
  Button,
  Container,
  EmptyState,
  Flex,
  HStack,
  Heading,
  Table,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { FiSearch } from "react-icons/fi"
import { z } from "zod"

import { MonitoringsService } from "@/client"
import { MonitoringActionsMenu } from "@/components/Monitorings/MonitoringActionsMenu"
import PendingItems from "@/components/Pending/PendingItems"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination.tsx"

const monitoringsSearchSchema = z.object({
  page: z.number().catch(1),
})

const PER_PAGE = 10

function getMonitoringsQueryOptions({ page }: { page: number }) {
  return {
    queryFn: () =>
      MonitoringsService.readMonitorings({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
      }),
    queryKey: ["monitorings", { page }],
  }
}

export const Route = createFileRoute("/dashboard/monitorings/")({
  component: Monitorings,
  validateSearch: (search) => monitoringsSearchSchema.parse(search),
})

function MonitoringsTable() {
  const navigate = useNavigate({ from: Route.fullPath })
  const { page } = Route.useSearch()

  const { data, isLoading, isPlaceholderData } = useQuery({
    ...getMonitoringsQueryOptions({ page }),
    placeholderData: (prevData) => prevData,
  })

  const setPage = (page: number) =>
    navigate({
      search: (prev) => ({ ...prev, page }),
    })

  const monitorings = data?.data ?? []
  const count = data?.count ?? 0

  if (isLoading) {
    return <PendingItems />
  }

  if (monitorings.length === 0) {
    return (
      <EmptyState.Root>
        <EmptyState.Content>
          <EmptyState.Indicator>
            <FiSearch />
          </EmptyState.Indicator>
          <VStack textAlign="center">
            <EmptyState.Title>
              You don't have any monitorings yet
            </EmptyState.Title>
            <EmptyState.Description>
              Create a new monitoring to get started
            </EmptyState.Description>
          </VStack>
        </EmptyState.Content>
      </EmptyState.Root>
    )
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    })
  }

  const getMonitoringTypeName = (type: string) => {
    const typeMap: Record<string, string> = {
      natural_language: "Natural Language",
      snow_detection: "Snow Detection",
      wildfire_detection: "Wildfire Detection",
      deforestation_detection: "Deforestation Detection",
      military_buildup_detection: "Military Buildup Detection",
    }
    return typeMap[type] || type
  }

  return (
    <>
      <Table.Root size={{ base: "sm", md: "md" }}>
        <Table.Header>
          <Table.Row>
            <Table.ColumnHeader>Name</Table.ColumnHeader>
            <Table.ColumnHeader>Type</Table.ColumnHeader>
            <Table.ColumnHeader>Status</Table.ColumnHeader>
            <Table.ColumnHeader>Created</Table.ColumnHeader>
            <Table.ColumnHeader>Actions</Table.ColumnHeader>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {monitorings.map((monitoring) => (
            <Table.Row
              key={monitoring.id}
              opacity={isPlaceholderData ? 0.5 : 1}
              onClick={() =>
                navigate({
                  to: "/dashboard/monitorings/$id",
                  params: { id: monitoring.id },
                })
              }
              cursor="pointer"
              _hover={{ bg: "gray.50", _dark: { bg: "gray.700" } }}
            >
              <Table.Cell truncate maxW="sm" fontWeight="medium">
                {monitoring.name}
              </Table.Cell>
              <Table.Cell truncate maxW="sm">
                {getMonitoringTypeName(monitoring.monitoring_type)}
              </Table.Cell>
              <Table.Cell>
                <Badge
                  colorPalette={monitoring.active ? "green" : "gray"}
                  variant="solid"
                  size="sm"
                >
                  {monitoring.active ? "Active" : "Inactive"}
                </Badge>
              </Table.Cell>
              <Table.Cell>{formatDate(monitoring.created_at)}</Table.Cell>
              <Table.Cell onClick={(e) => e.stopPropagation()}>
                <MonitoringActionsMenu monitoring={monitoring} />
              </Table.Cell>
            </Table.Row>
          ))}
        </Table.Body>
      </Table.Root>
      <Flex justifyContent="flex-end" mt={4}>
        <PaginationRoot
          count={count}
          pageSize={PER_PAGE}
          onPageChange={({ page }) => setPage(page)}
        >
          <Flex>
            <PaginationPrevTrigger />
            <PaginationItems />
            <PaginationNextTrigger />
          </Flex>
        </PaginationRoot>
      </Flex>
    </>
  )
}

function Monitorings() {
  const navigate = useNavigate()

  const handleCreateMonitoring = () => {
    navigate({ to: "/dashboard/map" })
  }

  return (
    <Container maxW="full">
      <Heading size="lg" pt={12}>
        Monitorings
      </Heading>
      <HStack justifyContent="space-between" mb={4}>
        <Button colorPalette="blue" onClick={handleCreateMonitoring} mt={4}>
          Create Monitoring
        </Button>
      </HStack>
      <MonitoringsTable />
    </Container>
  )
}
