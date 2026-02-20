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
import { ScenesService, UsersService } from "@/client"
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
          page: 1,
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
    queryKey: [
      "scenes",
      "table",
      page,
      searchQuery,
      statusFilter,
      monitoringFilter,
      satelliteFilter,
      sortBy,
      sortOrder,
    ],
    queryFn: () =>
      ScenesService.readAllScenesForUser({
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
        search: searchQuery || null,
        monitoringId: monitoringFilter !== "all" ? monitoringFilter : null,
        satellitePlatform: satelliteFilter !== "all" ? satelliteFilter : null,
        processed:
          statusFilter === "processed" || statusFilter === "alert"
            ? true
            : statusFilter === "unprocessed"
              ? false
              : null,
        skipped:
          statusFilter === "skipped"
            ? true
            : statusFilter === "unprocessed"
              ? false
              : null,
        alertTriggered: statusFilter === "alert" ? true : null,
        sortBy,
        sortOrder,
        includeRelations: true,
        includeSignedUrl: true,
      }),
  })

  const { data: monitoringsData } = useQuery({
    queryKey: ["monitorings", "summary"],
    queryFn: () => UsersService.getUserMonitoringsSummary(),
  })

  const { data: satellitePlatforms } = useQuery({
    queryKey: ["users", "satellite-platforms"],
    queryFn: () => UsersService.getSatellitePlatforms(),
    staleTime: 5 * 60 * 1000,
  })

  const scenes = (scenesData?.data ?? []) as ScenePublicWithRelations_Output[]
  const count = scenesData?.count ?? 0
  const monitorings = monitoringsData?.data ?? []

  const monitoringNameMap = useMemo(() => {
    const map = new Map<string, string>()
    monitorings.forEach((monitoring) => {
      map.set(monitoring.id, monitoring.name)
    })
    return map
  }, [monitorings])

  const uniqueMonitorings = useMemo(() => {
    return monitorings
      .map((monitoring) => ({
        id: monitoring.id,
        name: monitoring.name,
      }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [monitorings])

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
      updateFilters({
        page: 1,
        sortOrder: sortOrder === "asc" ? "desc" : "asc",
      })
    } else {
      updateFilters({ page: 1, sortBy: column, sortOrder: "desc" })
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
                page: 1,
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
                page: 1,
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
                page: 1,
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
            {(satellitePlatforms ?? []).map((satellite) => (
              <option key={satellite} value={satellite}>
                {satellite}
              </option>
            ))}
          </select>
        </HStack>

        {count === 0 ? (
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
                  Try adjusting your filters to see more results.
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
