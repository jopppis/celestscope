import {
  Badge,
  Button,
  Container,
  EmptyState,
  Flex,
  Heading,
  HStack,
  Input,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import {
  createFileRoute,
  getRouteApi,
  useNavigate,
} from "@tanstack/react-router"
import { useEffect, useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp, FiSearch } from "react-icons/fi"
import { z } from "zod"

import { MonitoringsService } from "@/client"
import { MonitoringActionsMenu } from "@/components/Monitorings/MonitoringActionsMenu"
import PendingMonitorings from "@/components/Pending/PendingMonitorings"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination.tsx"
import { TableContainer } from "@/components/ui/table-container"
import { useDebounce } from "@/hooks/useDebounce"
import { pushToNavStack } from "@/utils"
import { getMonitoringTypeName } from "@/utils/monitoring"

const monitoringsSearchSchema = z.object({
  page: z.number().catch(1),
  search: z.string().optional(),
  status: z.string().optional(),
  type: z.string().optional(),
  sortBy: z.enum(["name", "created"]).optional(),
  sortOrder: z.enum(["asc", "desc"]).optional(),
})

const PER_PAGE = 10

function getMonitoringsQueryOptions() {
  return {
    queryFn: () =>
      MonitoringsService.readMonitorings({
        skip: 0,
        limit: 1000,
      }),
    queryKey: ["monitorings", "all"],
  }
}

export const Route = createFileRoute("/dashboard/monitorings/")({
  component: Monitorings,
  validateSearch: (search) => monitoringsSearchSchema.parse(search),
})

const routeApi = getRouteApi("/dashboard/monitorings/")

function MonitoringsTable() {
  const navigate = routeApi.useNavigate()
  const search = routeApi.useSearch()

  const searchQuery = search.search ?? ""
  const statusFilter = search.status ?? "all"
  const typeFilter = search.type ?? "all"
  const sortBy = search.sortBy ?? "created"
  const sortOrder = search.sortOrder ?? "desc"
  const page = search.page

  // Local state for immediate input updates
  const [localSearchQuery, setLocalSearchQuery] = useState(searchQuery)
  const debouncedSearchQuery = useDebounce(localSearchQuery, 300)

  // Sync debounced value to URL params
  useEffect(() => {
    if (debouncedSearchQuery !== searchQuery) {
      navigate({
        search: (prev) => ({
          ...prev,
          search: debouncedSearchQuery || undefined,
        }),
      })
    }
  }, [debouncedSearchQuery, searchQuery, navigate])

  // Sync URL changes back to local state (e.g., browser back button)
  useEffect(() => {
    setLocalSearchQuery(searchQuery)
  }, [searchQuery])

  const { data, isLoading } = useQuery({
    ...getMonitoringsQueryOptions(),
  })

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const setPage = (page: number) => updateFilters({ page })

  const allMonitorings = data?.data ?? []

  // Get unique monitoring types for filter dropdown
  const uniqueTypes = useMemo(() => {
    const types = new Set(allMonitorings.map((m) => m.monitoring_type))
    return Array.from(types).sort()
  }, [allMonitorings])

  // Filter and sort monitorings
  const filteredAndSortedMonitorings = useMemo(() => {
    let filtered = allMonitorings

    // Filter by search query (name)
    if (searchQuery) {
      filtered = filtered.filter((monitoring) =>
        monitoring.name.toLowerCase().includes(searchQuery.toLowerCase())
      )
    }

    // Filter by status
    if (statusFilter !== "all") {
      if (statusFilter === "active") {
        filtered = filtered.filter((monitoring) => monitoring.active)
      } else if (statusFilter === "inactive") {
        filtered = filtered.filter((monitoring) => !monitoring.active)
      }
    }

    // Filter by type
    if (typeFilter !== "all") {
      filtered = filtered.filter(
        (monitoring) => monitoring.monitoring_type === typeFilter
      )
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "name") {
        return sortOrder === "asc"
          ? a.name.localeCompare(b.name)
          : b.name.localeCompare(a.name)
      }
      if (sortBy === "created") {
        const dateA = new Date(a.created_at).getTime()
        const dateB = new Date(b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      return 0
    })

    return sorted
  }, [allMonitorings, searchQuery, statusFilter, typeFilter, sortBy, sortOrder])

  // Paginate filtered results
  const paginatedMonitorings = useMemo(() => {
    const startIndex = (page - 1) * PER_PAGE
    return filteredAndSortedMonitorings.slice(startIndex, startIndex + PER_PAGE)
  }, [filteredAndSortedMonitorings, page])

  const monitorings = paginatedMonitorings
  const count = filteredAndSortedMonitorings.length

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    })
  }

  const handleSort = (column: "name" | "created") => {
    if (sortBy === column) {
      updateFilters({ sortOrder: sortOrder === "asc" ? "desc" : "asc" })
    } else {
      updateFilters({ sortBy: column, sortOrder: "desc" })
    }
  }

  const getSortIcon = (column: "name" | "created") => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  if (isLoading) {
    return <PendingMonitorings />
  }

  return (
    <>
      <VStack align="stretch" gap={4} mb={4}>
        <HStack gap={2} flexWrap="wrap">
          <Input
            placeholder="Search by name..."
            value={localSearchQuery}
            onChange={(e) => setLocalSearchQuery(e.target.value)}
            maxW="250px"
            size="sm"
          />
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) =>
              updateFilters({
                status: e.target.value !== "all" ? e.target.value : undefined,
              })
            }
            style={{
              maxWidth: "150px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
          <select
            aria-label="Filter by type"
            value={typeFilter}
            onChange={(e) =>
              updateFilters({
                type: e.target.value !== "all" ? e.target.value : undefined,
              })
            }
            style={{
              maxWidth: "180px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Types</option>
            {uniqueTypes.map((type) => (
              <option key={type} value={type}>
                {getMonitoringTypeName(type)}
              </option>
            ))}
          </select>
        </HStack>
      </VStack>

      {allMonitorings.length === 0 ? (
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
      ) : monitorings.length === 0 ? (
        <EmptyState.Root>
          <EmptyState.Content>
            <EmptyState.Indicator>
              <FiSearch />
            </EmptyState.Indicator>
            <VStack textAlign="center">
              <EmptyState.Title>
                No monitorings match the current filters
              </EmptyState.Title>
              <EmptyState.Description>
                Try adjusting your filters to see more results
              </EmptyState.Description>
            </VStack>
          </EmptyState.Content>
        </EmptyState.Root>
      ) : (
        <>
          <TableContainer>
            <Table.Root size={{ base: "sm", md: "md" }}>
              <Table.Header>
                <Table.Row>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("name")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Name</Text>
                      {getSortIcon("name")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Type</Table.ColumnHeader>
                  <Table.ColumnHeader>Status</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("created")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Created</Text>
                      {getSortIcon("created")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Actions</Table.ColumnHeader>
                </Table.Row>
              </Table.Header>
              <Table.Body>
                {monitorings.map((monitoring) => (
                  <Table.Row
                    key={monitoring.id}
                    onClick={() => {
                      pushToNavStack()
                      navigate({
                        to: "/dashboard/monitorings/$id",
                        params: { id: monitoring.id },
                        search: { tab: "overview" },
                      })
                    }}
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
                        bg={monitoring.active ? "success.bg" : "status.muted"}
                        color="white"
                        fontSize="xs"
                        px={2}
                        fontWeight="600"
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
          </TableContainer>
          <Flex
            justify="space-between"
            align="center"
            flexWrap="wrap"
            gap={2}
            mt={4}
          >
            <Text fontSize="sm" color="gray.500">
              Showing {monitorings.length} of {count}{" "}
              {count === 1 ? "monitoring" : "monitorings"}
            </Text>
            <PaginationRoot
              count={count}
              pageSize={PER_PAGE}
              page={page}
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
      )}
    </>
  )
}

function Monitorings() {
  const navigate = useNavigate()

  const handleCreateMonitoring = () => {
    navigate({ to: "/dashboard/map", search: { createMonitoring: true } })
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={{ base: 1, md: 2 }}
      >
        Monitorings
      </Heading>
      <HStack justifyContent="space-between" mb={4}>
        <Button
          variant={"accent" as any}
          onClick={handleCreateMonitoring}
          mt={4}
        >
          Create Monitoring
        </Button>
      </HStack>
      <MonitoringsTable />
    </Container>
  )
}
