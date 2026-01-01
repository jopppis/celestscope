import {
  Badge,
  Button,
  Flex,
  Heading,
  HStack,
  Input,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useMemo, useState } from "react"
import {
  FiChevronDown,
  FiChevronUp,
  FiEdit,
  FiRefreshCw,
  FiTrash2,
} from "react-icons/fi"

import {
  AdminService,
  type MonitoringPublic,
  MonitoringsService,
  type MonitoringUpdate,
} from "@/client"
import {
  DialogActionTrigger,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination"
import { TableContainer } from "@/components/ui/table-container"
import { toaster } from "@/components/ui/toaster"

const PER_PAGE = 50

const AdminMonitorings = () => {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [searchQuery, setSearchQuery] = useState("")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [sortBy, setSortBy] = useState<"name" | "created" | "user_id">(
    "created"
  )
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc")
  const [selectedMonitoring, setSelectedMonitoring] =
    useState<MonitoringPublic | null>(null)
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)

  const {
    data: monitorings,
    isLoading,
    refetch,
    isRefetching,
    isPlaceholderData,
  } = useQuery({
    queryKey: ["adminMonitorings", { page, statusFilter }],
    queryFn: () =>
      AdminService.listAllMonitorings({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
        active: statusFilter === "all" ? null : statusFilter === "active",
      }),
    placeholderData: (prevData) => prevData,
  })

  const updateMonitoringMutation = useMutation({
    mutationFn: ({
      monitoringId,
      data,
    }: {
      monitoringId: string
      data: MonitoringUpdate
    }) =>
      MonitoringsService.updateMonitoring({
        monitoringId,
        requestBody: data,
      }),
    onSuccess: () => {
      toaster.create({
        title: "Monitoring updated",
        description: "Monitoring status has been updated successfully.",
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["adminMonitorings"] })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Update failed",
        description: error.message || "Failed to update monitoring.",
        type: "error",
      })
    },
  })

  const deleteMonitoringMutation = useMutation({
    mutationFn: (monitoringId: string) =>
      MonitoringsService.deleteMonitoring({ monitoringId }),
    onSuccess: () => {
      toaster.create({
        title: "Monitoring deleted",
        description: "Monitoring has been deleted successfully.",
        type: "success",
      })
      setDeleteDialogOpen(false)
      setSelectedMonitoring(null)
      queryClient.invalidateQueries({ queryKey: ["adminMonitorings"] })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Delete failed",
        description: error.message || "Failed to delete monitoring.",
        type: "error",
      })
    },
  })

  const handleToggleActive = (monitoring: MonitoringPublic) => {
    updateMonitoringMutation.mutate({
      monitoringId: monitoring.id,
      data: {
        name: monitoring.name,
        description: monitoring.description,
        monitoring_type: monitoring.monitoring_type,
        monitoring_definition: monitoring.monitoring_definition,
        active: !monitoring.active,
      },
    })
  }

  const handleDeleteClick = (monitoring: MonitoringPublic) => {
    setSelectedMonitoring(monitoring)
    setDeleteDialogOpen(true)
  }

  const handleDeleteConfirm = () => {
    if (selectedMonitoring) {
      deleteMonitoringMutation.mutate(selectedMonitoring.id)
    }
  }

  const filteredAndSortedMonitorings = useMemo(() => {
    let filtered = monitorings?.data ?? []

    // Filter by search query
    if (searchQuery) {
      filtered = filtered.filter((monitoring) => {
        const matchesName = monitoring.name
          .toLowerCase()
          .includes(searchQuery.toLowerCase())
        const matchesUserId = monitoring.user_id
          .toLowerCase()
          .includes(searchQuery.toLowerCase())
        return matchesName || matchesUserId
      })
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
      if (sortBy === "user_id") {
        return sortOrder === "asc"
          ? a.user_id.localeCompare(b.user_id)
          : b.user_id.localeCompare(a.user_id)
      }
      return 0
    })

    return sorted
  }, [monitorings?.data, searchQuery, sortBy, sortOrder])

  const handleSort = (column: "name" | "created" | "user_id") => {
    if (sortBy === column) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc")
    } else {
      setSortBy(column)
      setSortOrder("desc")
    }
  }

  const getSortIcon = (column: "name" | "created" | "user_id") => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  const count = monitorings?.count ?? 0

  return (
    <VStack align="stretch" gap={4}>
      <Flex justify="space-between" align="center">
        <Heading as="h2" size="md">
          Monitoring Management
        </Heading>
        <Button
          size="sm"
          variant="outline"
          onClick={() => refetch()}
          disabled={isLoading}
          loading={isRefetching}
        >
          <FiRefreshCw />
          Refresh
        </Button>
      </Flex>

      <HStack gap={2} flexWrap="wrap">
        <Input
          placeholder="Search by name or user ID..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          maxW="300px"
          size="sm"
        />
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value)
            setPage(1)
          }}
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
      </HStack>

      {isLoading ? (
        <VStack align="stretch" gap={2}>
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} height="60px" />
          ))}
        </VStack>
      ) : filteredAndSortedMonitorings &&
        filteredAndSortedMonitorings.length > 0 ? (
        <TableContainer>
          <Table.Root size="sm">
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
                <Table.ColumnHeader
                  cursor="pointer"
                  onClick={() => handleSort("user_id")}
                  _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                >
                  <HStack gap={1}>
                    <Text>User ID</Text>
                    {getSortIcon("user_id")}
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
              {filteredAndSortedMonitorings.map(
                (monitoring: MonitoringPublic) => (
                  <Table.Row
                    key={monitoring.id}
                    opacity={isPlaceholderData ? 0.5 : 1}
                  >
                    <Table.Cell>
                      <Text fontWeight="medium" fontSize="sm">
                        {monitoring.name}
                      </Text>
                      {monitoring.description && (
                        <Text
                          fontSize="xs"
                          color="gray.600"
                          _dark={{ color: "gray.400" }}
                        >
                          {monitoring.description}
                        </Text>
                      )}
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="xs" fontFamily="mono">
                        {monitoring.user_id.slice(0, 8)}...
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <Badge bg="orbital.electric.800" color="white" size="sm">
                        {monitoring.monitoring_type}
                      </Badge>
                    </Table.Cell>
                    <Table.Cell>
                      <Badge
                        bg={monitoring.active ? "success.bg" : "status.muted"}
                        color="white"
                        size="sm"
                      >
                        {monitoring.active ? "Active" : "Inactive"}
                      </Badge>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="xs">
                        {new Date(monitoring.created_at).toLocaleDateString()}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <HStack gap={1}>
                        <Button
                          size="xs"
                          variant="outline"
                          colorPalette={monitoring.active ? "gray" : "green"}
                          onClick={() => handleToggleActive(monitoring)}
                          disabled={updateMonitoringMutation.isPending}
                        >
                          <FiEdit />
                          {monitoring.active ? "Deactivate" : "Activate"}
                        </Button>
                        <Button
                          size="xs"
                          variant="outline"
                          colorPalette="red"
                          onClick={() => handleDeleteClick(monitoring)}
                        >
                          <FiTrash2 />
                          Delete
                        </Button>
                      </HStack>
                    </Table.Cell>
                  </Table.Row>
                )
              )}
            </Table.Body>
          </Table.Root>
        </TableContainer>
      ) : (
        <Text
          fontSize="sm"
          color="gray.600"
          _dark={{ color: "gray.400" }}
          textAlign="center"
          py={8}
        >
          No monitorings found
        </Text>
      )}

      <Flex justify="space-between" align="center" flexWrap="wrap" gap={2}>
        <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
          Showing {filteredAndSortedMonitorings?.length ?? 0} of {count}{" "}
          monitoring
          {count !== 1 ? "s" : ""}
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

      <DialogRoot
        open={deleteDialogOpen}
        onOpenChange={(e) => setDeleteDialogOpen(e.open)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Monitoring</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text>
              Are you sure you want to delete the monitoring "
              {selectedMonitoring?.name}"? This will also delete all associated
              AOIs, scenes, and interpretations. This action cannot be undone.
            </Text>
          </DialogBody>
          <DialogFooter>
            <DialogActionTrigger asChild>
              <Button variant="outline">Cancel</Button>
            </DialogActionTrigger>
            <Button
              colorPalette="red"
              onClick={handleDeleteConfirm}
              loading={deleteMonitoringMutation.isPending}
              disabled={deleteMonitoringMutation.isPending}
            >
              Delete
            </Button>
          </DialogFooter>
          <DialogCloseTrigger />
        </DialogContent>
      </DialogRoot>
    </VStack>
  )
}

export default AdminMonitorings
