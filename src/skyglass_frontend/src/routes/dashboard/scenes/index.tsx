import {
  Badge,
  Box,
  Container,
  EmptyState,
  Flex,
  Heading,
  HStack,
  Image,
  Input,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute, getRouteApi } from "@tanstack/react-router"
import { useEffect, useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp, FiImage, FiSearch } from "react-icons/fi"
import { z } from "zod"

import type { ScenePublicWithRelations_Output } from "@/client"
import { MonitoringsService, ScenesService } from "@/client"
import { SceneActionsMenu } from "@/components/Scenes/SceneActionsMenu"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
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
import { useDebounce } from "@/hooks/useDebounce"
import { pushToNavStack } from "@/utils"

const scenesSearchSchema = z.object({
  page: z.number().optional().catch(1),
  search: z.string().optional(),
  status: z
    .enum(["all", "processed", "unprocessed", "skipped", "alert"])
    .optional()
    .catch("processed"),
  satellite: z.string().optional(),
  monitoring: z.string().optional(),
  sortBy: z
    .enum([
      "acquisition_time",
      "cloud_cover",
      "data_coverage",
      "monitoring_name",
    ])
    .optional()
    .catch("acquisition_time"),
  sortOrder: z.enum(["asc", "desc"]).optional().catch("desc"),
})

const PER_PAGE = 20

export const Route = createFileRoute("/dashboard/scenes/")({
  component: Scenes,
  validateSearch: (search) => scenesSearchSchema.parse(search),
})

const routeApi = getRouteApi("/dashboard/scenes/")

function Scenes() {
  const navigate = routeApi.useNavigate()
  const search = routeApi.useSearch()

  const searchQuery = search.search ?? ""
  const statusFilter = search.status ?? "processed"
  const satelliteFilter = search.satellite ?? "all"
  const monitoringFilter = search.monitoring ?? "all"
  const sortBy = search.sortBy ?? "acquisition_time"
  const sortOrder = search.sortOrder ?? "desc"
  const page = search.page ?? 1

  const [localSearchQuery, setLocalSearchQuery] = useState(searchQuery)
  const debouncedSearchQuery = useDebounce(localSearchQuery, 300)

  const [selectedImage, setSelectedImage] = useState<{
    url: string
    sceneId: string
    date: string
  } | null>(null)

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

  useEffect(() => {
    setLocalSearchQuery(searchQuery)
  }, [searchQuery])

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const setPage = (page: number) => updateFilters({ page })

  const { data: scenesData, isLoading } = useQuery({
    queryKey: ["scenes", "all", "with-relations", "with-signed-url"],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        limit: 1000,
        includeRelations: true,
        includeSignedUrl: true,
      }),
  })

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings", "all"],
    queryFn: () =>
      MonitoringsService.readMonitorings({
        skip: 0,
        limit: 1000,
      }),
  })

  const allScenes = (scenesData?.data ??
    []) as ScenePublicWithRelations_Output[]
  const monitorings = monitoringsData?.data ?? []

  const monitoringNameMap = useMemo(() => {
    const map = new Map<string, string>()
    monitorings.forEach((monitoring) => {
      map.set(monitoring.id, monitoring.name)
    })
    return map
  }, [monitorings])

  const uniqueSatellites = useMemo(() => {
    const satellites = new Set(
      allScenes
        .map((scene) => scene.satellite_platform)
        .filter((platform): platform is string => !!platform)
    )
    return Array.from(satellites).sort()
  }, [allScenes])

  const uniqueMonitorings = useMemo(() => {
    const monitoringIds = new Set(
      allScenes
        .map((scene) => scene.monitoring_aoi?.monitoring_id)
        .filter((id): id is string => !!id)
    )
    return Array.from(monitoringIds)
      .map((id) => ({
        id,
        name: monitoringNameMap.get(id) || "Unknown",
      }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [allScenes, monitoringNameMap])

  const filteredAndSortedScenes = useMemo(() => {
    let filtered = allScenes

    if (searchQuery) {
      filtered = filtered.filter((scene) => {
        const query = searchQuery.toLowerCase()
        const aoiName = scene.monitoring_aoi?.name?.toLowerCase() || ""
        const monitoringId = scene.monitoring_aoi?.monitoring_id
        const monitoringName =
          monitoringId && monitoringNameMap.get(monitoringId)
            ? monitoringNameMap.get(monitoringId)!.toLowerCase()
            : ""
        return aoiName.includes(query) || monitoringName.includes(query)
      })
    }

    if (monitoringFilter !== "all") {
      filtered = filtered.filter(
        (scene) => scene.monitoring_aoi?.monitoring_id === monitoringFilter
      )
    }

    if (statusFilter !== "all") {
      if (statusFilter === "processed") {
        filtered = filtered.filter((scene) => scene.processed)
      } else if (statusFilter === "unprocessed") {
        filtered = filtered.filter(
          (scene) => !scene.processed && !scene.skipped
        )
      } else if (statusFilter === "skipped") {
        filtered = filtered.filter((scene) => scene.skipped)
      } else if (statusFilter === "alert") {
        filtered = filtered.filter(
          (scene) =>
            scene.processed && scene.interpretation?.alert_triggered === true
        )
      }
    }

    if (satelliteFilter !== "all") {
      filtered = filtered.filter(
        (scene) => scene.satellite_platform === satelliteFilter
      )
    }

    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "acquisition_time") {
        const dateA = new Date(a.acquisition_datetime || a.created_at).getTime()
        const dateB = new Date(b.acquisition_datetime || b.created_at).getTime()
        return sortOrder === "asc" ? dateA - dateB : dateB - dateA
      }
      if (sortBy === "cloud_cover") {
        const cloudA = a.cloud_cover ?? 0
        const cloudB = b.cloud_cover ?? 0
        return sortOrder === "asc" ? cloudA - cloudB : cloudB - cloudA
      }
      if (sortBy === "data_coverage") {
        const coverageA = a.data_coverage ?? 0
        const coverageB = b.data_coverage ?? 0
        return sortOrder === "asc"
          ? coverageA - coverageB
          : coverageB - coverageA
      }
      if (sortBy === "monitoring_name") {
        const monitoringIdA = a.monitoring_aoi?.monitoring_id
        const monitoringIdB = b.monitoring_aoi?.monitoring_id
        const monitoringNameA =
          monitoringIdA && monitoringNameMap.get(monitoringIdA)
            ? monitoringNameMap.get(monitoringIdA)!
            : ""
        const monitoringNameB =
          monitoringIdB && monitoringNameMap.get(monitoringIdB)
            ? monitoringNameMap.get(monitoringIdB)!
            : ""
        return sortOrder === "asc"
          ? monitoringNameA.localeCompare(monitoringNameB)
          : monitoringNameB.localeCompare(monitoringNameA)
      }
      return 0
    })

    return sorted
  }, [
    allScenes,
    searchQuery,
    statusFilter,
    monitoringFilter,
    satelliteFilter,
    sortBy,
    sortOrder,
    monitoringNameMap,
  ])

  const paginatedScenes = useMemo(() => {
    const startIndex = (page - 1) * PER_PAGE
    return filteredAndSortedScenes.slice(startIndex, startIndex + PER_PAGE)
  }, [filteredAndSortedScenes, page])

  const scenes = paginatedScenes
  const count = filteredAndSortedScenes.length

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const getProcessingStatusBadge = (
    processed?: boolean,
    hasAlert?: boolean,
    skipped?: boolean
  ) => {
    if (skipped) {
      return (
        <Badge bg="status.muted" color="white" variant="solid" size="sm">
          Skipped
        </Badge>
      )
    }
    if (!processed) {
      return (
        <Badge bg="alert" color="gray.950" variant="solid" size="sm">
          Not Processed
        </Badge>
      )
    }
    if (hasAlert) {
      return (
        <HStack gap={1}>
          <Badge bg="success.bg" color="white" variant="solid" size="sm">
            Processed
          </Badge>
          <Badge bg="alert" color="gray.950" variant="solid" size="sm">
            Alert
          </Badge>
        </HStack>
      )
    }
    return (
      <Badge bg="success.bg" color="white" variant="solid" size="sm">
        Processed
      </Badge>
    )
  }

  const handleRowClick = (sceneId: string) => {
    pushToNavStack()
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
    })
  }

  const handleMonitoringClick = (e: React.MouseEvent, monitoringId: string) => {
    e.stopPropagation()
    pushToNavStack()
    navigate({
      to: "/dashboard/monitorings/$id",
      params: { id: monitoringId },
      search: { tab: "overview" },
    })
  }

  const handleSort = (
    column:
      | "acquisition_time"
      | "cloud_cover"
      | "data_coverage"
      | "monitoring_name"
  ) => {
    if (sortBy === column) {
      updateFilters({ sortOrder: sortOrder === "asc" ? "desc" : "asc" })
    } else {
      updateFilters({ sortBy: column, sortOrder: "desc" })
    }
  }

  const getSortIcon = (
    column:
      | "acquisition_time"
      | "cloud_cover"
      | "data_coverage"
      | "monitoring_name"
  ) => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  if (isLoading) {
    return (
      <Container maxW="full">
        <Heading
          as="h1"
          size="lg"
          textAlign={{ base: "center", md: "left" }}
          py={{ base: 1, md: 2 }}
        >
          Scenes
        </Heading>
        <VStack align="stretch" gap={4}>
          {[...Array(5)].map((_, i) => (
            <Skeleton key={i} height="100px" />
          ))}
        </VStack>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={{ base: 1, md: 2 }}
      >
        Scenes
      </Heading>

      <VStack align="stretch" gap={4}>
        <HStack gap={2} flexWrap="wrap">
          <Input
            placeholder="Search by AOI or monitoring..."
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
                status: e.target.value as typeof statusFilter,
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
            <option value="processed">Processed</option>
            <option value="unprocessed">Not Processed</option>
            <option value="skipped">Skipped</option>
            <option value="alert">Alert</option>
          </select>
          <select
            aria-label="Filter by monitoring"
            value={monitoringFilter}
            onChange={(e) =>
              updateFilters({
                monitoring:
                  e.target.value !== "all" ? e.target.value : undefined,
              })
            }
            style={{
              maxWidth: "200px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Monitorings</option>
            {uniqueMonitorings.map((monitoring) => (
              <option key={monitoring.id} value={monitoring.id}>
                {monitoring.name}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by satellite"
            value={satelliteFilter}
            onChange={(e) =>
              updateFilters({
                satellite:
                  e.target.value !== "all" ? e.target.value : undefined,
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
            <option value="all">All Satellites</option>
            {uniqueSatellites.map((satellite) => (
              <option key={satellite} value={satellite}>
                {satellite}
              </option>
            ))}
          </select>
        </HStack>

        {allScenes.length === 0 ? (
          <EmptyState.Root>
            <EmptyState.Content>
              <EmptyState.Indicator>
                <FiSearch />
              </EmptyState.Indicator>
              <VStack textAlign="center">
                <EmptyState.Title>No scenes found</EmptyState.Title>
                <EmptyState.Description>
                  You don't have any scenes yet. Scenes are created when
                  satellite imagery is captured for your monitoring areas.
                </EmptyState.Description>
              </VStack>
            </EmptyState.Content>
          </EmptyState.Root>
        ) : scenes.length === 0 ? (
          <EmptyState.Root>
            <EmptyState.Content>
              <EmptyState.Indicator>
                <FiSearch />
              </EmptyState.Indicator>
              <VStack textAlign="center">
                <EmptyState.Title>
                  No scenes match the current filters
                </EmptyState.Title>
                <EmptyState.Description>
                  Try adjusting your filters to see more results
                </EmptyState.Description>
              </VStack>
            </EmptyState.Content>
          </EmptyState.Root>
        ) : (
          <TableContainer>
            <Table.Root size="sm">
              <Table.Header>
                <Table.Row>
                  <Table.ColumnHeader>Preview</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("monitoring_name")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Monitoring</Text>
                      {getSortIcon("monitoring_name")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>AOI</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("acquisition_time")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Acquisition Time</Text>
                      {getSortIcon("acquisition_time")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Satellite</Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("cloud_cover")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Cloud Cover</Text>
                      {getSortIcon("cloud_cover")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader
                    cursor="pointer"
                    onClick={() => handleSort("data_coverage")}
                    _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
                  >
                    <HStack gap={1}>
                      <Text>Data Coverage</Text>
                      {getSortIcon("data_coverage")}
                    </HStack>
                  </Table.ColumnHeader>
                  <Table.ColumnHeader>Status</Table.ColumnHeader>
                  <Table.ColumnHeader>Actions</Table.ColumnHeader>
                </Table.Row>
              </Table.Header>
              <Table.Body>
                {scenes.map((scene) => (
                  <Table.Row
                    key={scene.id}
                    cursor="pointer"
                    _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
                    onClick={() => handleRowClick(scene.id)}
                  >
                    <Table.Cell>
                      <Box
                        width="100px"
                        height="100px"
                        cursor={scene.signed_url ? "pointer" : "default"}
                        onClick={(e) => {
                          e.stopPropagation()
                          scene.signed_url &&
                            setSelectedImage({
                              url: scene.signed_url,
                              sceneId: scene.id,
                              date:
                                scene.acquisition_datetime || scene.created_at,
                            })
                        }}
                        _hover={scene.signed_url ? { opacity: 0.8 } : {}}
                        transition="opacity 0.2s"
                      >
                        {scene.signed_thumbnail_url || scene.signed_url ? (
                          <Image
                            src={
                              (scene.signed_thumbnail_url ||
                                scene.signed_url) ??
                              undefined
                            }
                            alt={`Scene ${scene.acquisition_datetime || scene.created_at}`}
                            width="100%"
                            height="100%"
                            objectFit="cover"
                            borderRadius="md"
                            loading="lazy"
                          />
                        ) : (
                          <Box
                            width="100%"
                            height="100%"
                            bg="gray.100"
                            _dark={{ bg: "gray.700" }}
                            borderRadius="md"
                            display="flex"
                            alignItems="center"
                            justifyContent="center"
                          >
                            <FiImage size={24} />
                          </Box>
                        )}
                      </Box>
                    </Table.Cell>
                    <Table.Cell>
                      {scene.monitoring_aoi?.monitoring_id ? (
                        <Text
                          fontSize="sm"
                          fontWeight="medium"
                          color="accent.text"
                          _hover={{ textDecoration: "underline" }}
                          onClick={(e) =>
                            handleMonitoringClick(
                              e,
                              scene.monitoring_aoi!.monitoring_id
                            )
                          }
                        >
                          {monitoringNameMap.get(
                            scene.monitoring_aoi.monitoring_id
                          ) || "View Monitoring"}
                        </Text>
                      ) : (
                        <Text fontSize="sm" color="gray.500">
                          N/A
                        </Text>
                      )}
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="sm">
                        {scene.monitoring_aoi?.name || "N/A"}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="sm">
                        {scene.acquisition_datetime
                          ? formatDate(scene.acquisition_datetime)
                          : "N/A"}
                      </Text>
                    </Table.Cell>
                    <Table.Cell>
                      <Text fontSize="sm">
                        {scene.satellite_platform || "N/A"}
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
                      {scene.data_coverage !== null &&
                      scene.data_coverage !== undefined ? (
                        <Text fontSize="sm">
                          {Math.round(scene.data_coverage)}%
                        </Text>
                      ) : (
                        <Text fontSize="sm" color="gray.500">
                          N/A
                        </Text>
                      )}
                    </Table.Cell>
                    <Table.Cell>
                      {getProcessingStatusBadge(
                        scene.processed,
                        scene.interpretation?.alert_triggered,
                        scene.skipped
                      )}
                    </Table.Cell>
                    <Table.Cell onClick={(e) => e.stopPropagation()}>
                      <SceneActionsMenu sceneId={scene.id} />
                    </Table.Cell>
                  </Table.Row>
                ))}
              </Table.Body>
            </Table.Root>
          </TableContainer>
        )}

        {count > 0 && (
          <Flex
            justify="space-between"
            align="center"
            flexWrap="wrap"
            gap={2}
            mt={4}
          >
            <Text fontSize="sm" color="gray.500">
              Showing {scenes.length} of {count}{" "}
              {count === 1 ? "scene" : "scenes"}
            </Text>
            {count > PER_PAGE && (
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
            )}
          </Flex>
        )}

        <DialogRoot
          open={selectedImage !== null}
          onOpenChange={(e: { open: boolean }) =>
            !e.open && setSelectedImage(null)
          }
          size="xl"
        >
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Scene Image</DialogTitle>
            </DialogHeader>
            <DialogBody>
              {selectedImage && (
                <Image
                  src={selectedImage.url}
                  alt={`Satellite scene ${selectedImage.sceneId} captured on ${new Date(selectedImage.date).toLocaleDateString()}`}
                  width="100%"
                  height="auto"
                  maxHeight="80vh"
                  objectFit="contain"
                />
              )}
            </DialogBody>
            <DialogCloseTrigger />
          </DialogContent>
        </DialogRoot>
      </VStack>
    </Container>
  )
}
