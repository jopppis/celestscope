import {
  Badge,
  Button,
  Flex,
  HStack,
  Input,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"
import { useMemo, useState } from "react"
import {
  FiChevronDown,
  FiChevronUp,
  FiRefreshCw,
  FiRotateCw,
} from "react-icons/fi"

import { AdminService, type ScenePublic } from "@/client"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination"
import { TableContainer } from "@/components/ui/table-container"
import { toaster } from "@/components/ui/toaster"
import { pushToNavStack } from "@/utils"

const PER_PAGE = 50

const AdminScenes = () => {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [searchQuery, setSearchQuery] = useState("")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [sortBy, setSortBy] = useState<"created">("created")
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc")
  const [reprocessingSceneId, setReprocessingSceneId] = useState<string | null>(
    null
  )

  const {
    data: scenes,
    isLoading,
    refetch,
    isRefetching,
    isPlaceholderData,
  } = useQuery({
    queryKey: ["adminScenes", { page, statusFilter }],
    queryFn: () =>
      AdminService.listAllScenes({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
        processed:
          statusFilter === "all" ? undefined : statusFilter === "processed",
      }),
    placeholderData: (prevData) => prevData,
  })

  const filteredAndSortedScenes = useMemo(() => {
    let filtered = scenes?.data ?? []

    // Filter by search query (Scene ID, AOI ID, or Datatake ID)
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      filtered = filtered.filter(
        (scene) =>
          scene.id.toLowerCase().includes(query) ||
          scene.monitoring_aoi_id.toLowerCase().includes(query) ||
          scene.datatake_id.toLowerCase().includes(query)
      )
    }

    // Client-side filter for skipped status
    if (statusFilter === "skipped") {
      filtered = filtered.filter((scene) => scene.skipped)
    } else if (statusFilter === "unprocessed") {
      // Exclude skipped scenes from "Not Processed" filter
      filtered = filtered.filter((scene) => !scene.skipped)
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "created") {
        const dateA = new Date(a.created_at).getTime()
        const dateB = new Date(b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      return 0
    })

    return sorted
  }, [scenes?.data, searchQuery, statusFilter, sortBy, sortOrder])

  const handleSort = (column: "created") => {
    if (sortBy === column) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc")
    } else {
      setSortBy(column)
      setSortOrder("desc")
    }
  }

  const getSortIcon = (column: "created") => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  const reprocessSceneMutation = useMutation({
    mutationFn: (sceneId: string) => AdminService.reprocessScene({ sceneId }),
    onSuccess: () => {
      toaster.create({
        title: "Scene reprocessing",
        description: "Scene has been queued for reprocessing.",
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["adminScenes"] })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Reprocess failed",
        description: error.message || "Failed to reprocess scene.",
        type: "error",
      })
    },
    onSettled: () => {
      setReprocessingSceneId(null)
    },
  })

  const batchReprocessMutation = useMutation({
    mutationFn: async (sceneIds: string[]) => {
      const promises = sceneIds.map((id) =>
        AdminService.reprocessScene({ sceneId: id })
      )
      return Promise.all(promises)
    },
    onSuccess: (_, sceneIds) => {
      toaster.create({
        title: "Batch reprocessing",
        description: `${sceneIds.length} scenes queued for reprocessing.`,
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["adminScenes"] })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Batch reprocess failed",
        description: error.message || "Failed to reprocess scenes.",
        type: "error",
      })
    },
  })

  const handleReprocess = (sceneId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    setReprocessingSceneId(sceneId)
    reprocessSceneMutation.mutate(sceneId)
  }

  const handleBatchReprocess = () => {
    const unprocessedScenes = filteredAndSortedScenes.filter(
      (s) => !s.processed && !s.skipped
    )
    if (unprocessedScenes.length === 0) {
      toaster.create({
        title: "No scenes to reprocess",
        description: "All scenes are already processed or skipped.",
        type: "info",
      })
      return
    }
    batchReprocessMutation.mutate(unprocessedScenes.map((s) => s.id))
  }

  const handleRowClick = (sceneId: string) => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
    })
  }

  const count = scenes?.count ?? 0
  const unprocessedCount = filteredAndSortedScenes.filter(
    (s) => !s.processed && !s.skipped
  ).length

  return (
    <VStack align="stretch" gap={4}>
      <Flex justify="space-between" align="center" flexWrap="wrap" gap={2}>
        <Text fontSize="md" fontWeight="semibold">
          Scene Management
        </Text>
        <HStack gap={2}>
          {unprocessedCount > 0 && (
            <Button
              size="sm"
              colorPalette="orange"
              onClick={handleBatchReprocess}
              loading={batchReprocessMutation.isPending}
              disabled={batchReprocessMutation.isPending}
            >
              <FiRotateCw />
              Reprocess Unprocessed ({unprocessedCount})
            </Button>
          )}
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
        </HStack>
      </Flex>

      <HStack gap={2} flexWrap="wrap">
        <Input
          placeholder="Search by Scene, AOI, or Datatake ID..."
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
          <option value="processed">Processed</option>
          <option value="unprocessed">Not Processed</option>
          <option value="skipped">Skipped</option>
        </select>
      </HStack>

      {isLoading ? (
        <VStack align="stretch" gap={2}>
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} height="60px" />
          ))}
        </VStack>
      ) : filteredAndSortedScenes && filteredAndSortedScenes.length > 0 ? (
        <TableContainer>
          <Table.Root size="sm">
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeader>Scene ID</Table.ColumnHeader>
                <Table.ColumnHeader>AOI ID</Table.ColumnHeader>
                <Table.ColumnHeader>Datatake ID</Table.ColumnHeader>
                <Table.ColumnHeader>Cloud Cover</Table.ColumnHeader>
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
              {filteredAndSortedScenes.map((scene: ScenePublic) => (
                <Table.Row
                  key={scene.id}
                  opacity={isPlaceholderData ? 0.5 : 1}
                  cursor="pointer"
                  _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
                  onClick={() => handleRowClick(scene.id)}
                >
                  <Table.Cell>
                    <Text fontSize="xs" fontFamily="mono">
                      {scene.id.slice(0, 8)}...
                    </Text>
                  </Table.Cell>
                  <Table.Cell>
                    <Text fontSize="xs" fontFamily="mono">
                      {scene.monitoring_aoi_id.slice(0, 8)}...
                    </Text>
                  </Table.Cell>
                  <Table.Cell>
                    <Text fontSize="xs" fontFamily="mono">
                      {scene.datatake_id.slice(0, 8)}...
                    </Text>
                  </Table.Cell>
                  <Table.Cell>
                    {scene.cloud_cover !== null &&
                    scene.cloud_cover !== undefined ? (
                      <Text fontSize="sm">
                        {Math.round(scene.cloud_cover)}%
                      </Text>
                    ) : (
                      <Text fontSize="sm" color="gray.500">
                        N/A
                      </Text>
                    )}
                  </Table.Cell>
                  <Table.Cell>
                    {scene.skipped ? (
                      <Badge bg="status.muted" color="white" size="sm">
                        Skipped
                      </Badge>
                    ) : (
                      <Badge
                        bg={scene.processed ? "success.bg" : "alert"}
                        color={scene.processed ? "white" : "gray.950"}
                        size="sm"
                      >
                        {scene.processed ? "Processed" : "Not Processed"}
                      </Badge>
                    )}
                  </Table.Cell>
                  <Table.Cell>
                    <Text fontSize="xs">
                      {new Date(scene.created_at).toLocaleDateString()}
                    </Text>
                  </Table.Cell>
                  <Table.Cell onClick={(e) => e.stopPropagation()}>
                    <Button
                      size="xs"
                      variant="outline"
                      colorPalette="orange"
                      onClick={(e) => handleReprocess(scene.id, e)}
                      loading={reprocessingSceneId === scene.id}
                      disabled={reprocessingSceneId === scene.id}
                    >
                      <FiRotateCw />
                      Reprocess
                    </Button>
                  </Table.Cell>
                </Table.Row>
              ))}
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
          No scenes found
        </Text>
      )}

      <Flex justify="space-between" align="center" flexWrap="wrap" gap={2}>
        <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
          Showing {filteredAndSortedScenes?.length ?? 0} of {count}{" "}
          {count === 1 ? "scene" : "scenes"}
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
    </VStack>
  )
}

export default AdminScenes
