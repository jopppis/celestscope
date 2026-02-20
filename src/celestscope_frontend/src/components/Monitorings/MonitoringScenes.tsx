import {
  Badge,
  Box,
  Flex,
  HStack,
  Image,
  Input,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { getRouteApi } from "@tanstack/react-router"
import { useEffect, useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp, FiImage } from "react-icons/fi"

import type {
  MonitoringPublic,
  ScenePublicWithRelations_Output,
} from "@/client"
import { AoisService, ScenesService, UsersService } from "@/client"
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
import { fetchAllPaginated } from "@/utils/fetchAllPaginated"

const route = getRouteApi("/dashboard/monitorings/$id")

const PER_PAGE = 20
const AOI_FETCH_PAGE_SIZE = 50

interface MonitoringScenesProps {
  monitoring: MonitoringPublic
}

const MonitoringScenes = ({ monitoring }: MonitoringScenesProps) => {
  const [selectedImage, setSelectedImage] = useState<{
    url: string
    sceneId: string
    date: string
  } | null>(null)
  const [page, setPage] = useState(1)
  const navigate = route.useNavigate()
  const search = route.useSearch()

  const searchQuery = search.scenesSearch ?? ""
  const statusFilter = search.scenesStatus ?? "processed"
  const aoiFilter = search.scenesAoi ?? "all"
  const satelliteFilter = search.scenesSatellite ?? "all"
  const sortBy = search.scenesSortBy ?? "acquisition_time"
  const sortOrder = search.scenesSortOrder ?? "desc"

  // Local state for immediate input updates
  const [localSearchQuery, setLocalSearchQuery] = useState(searchQuery)
  const debouncedSearchQuery = useDebounce(localSearchQuery, 300)

  // Sync debounced value to URL params
  useEffect(() => {
    if (debouncedSearchQuery !== searchQuery) {
      setPage(1)
      navigate({
        search: (prev) => ({
          ...prev,
          scenesSearch: debouncedSearchQuery || undefined,
        }),
      })
    }
  }, [debouncedSearchQuery, searchQuery, navigate])

  // Sync URL changes back to local state (e.g., browser back button)
  useEffect(() => {
    setLocalSearchQuery(searchQuery)
  }, [searchQuery])

  // Initialize default filter in URL if not present
  useEffect(() => {
    if (search.scenesStatus === undefined) {
      navigate({
        search: (prev) => ({
          ...prev,
          scenesStatus: "processed",
        }),
        replace: true,
      })
    }
  }, [search.scenesStatus, navigate])

  const updateFilters = (updates: Partial<typeof search>) => {
    navigate({
      search: (prev) => ({ ...prev, ...updates }),
    })
  }

  const { data: scenesData, isLoading } = useQuery({
    queryKey: [
      "scenes",
      "monitoring",
      "with-relations",
      "with-signed-url",
      monitoring.id,
      page,
      searchQuery,
      statusFilter,
      aoiFilter,
      satelliteFilter,
      sortBy,
      sortOrder,
    ],
    queryFn: () =>
      ScenesService.readScenesForMonitoring({
        monitoringId: monitoring.id,
        skip: (page - 1) * PER_PAGE,
        limit: PER_PAGE,
        search: searchQuery || null,
        monitoringAoiId: aoiFilter !== "all" ? aoiFilter : null,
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

  const { data: aoisData } = useQuery({
    queryKey: ["aois", "monitoring", monitoring.id],
    queryFn: () =>
      fetchAllPaginated(
        (skip, limit) =>
          AoisService.readAoisForMonitoring({
            monitoringId: monitoring.id,
            skip,
            limit,
          }),
        AOI_FETCH_PAGE_SIZE
      ),
  })

  const { data: satellitePlatforms } = useQuery({
    queryKey: ["users", "satellite-platforms"],
    queryFn: () => UsersService.getSatellitePlatforms(),
    staleTime: 5 * 60 * 1000,
  })

  const scenes = (scenesData?.data ?? []) as ScenePublicWithRelations_Output[]
  const count = scenesData?.count ?? 0

  // Get unique AOIs for filter dropdown
  const uniqueAois = useMemo(() => {
    return (aoisData?.data ?? [])
      .map((aoi) => ({ id: aoi.id, name: aoi.name }))
      .sort((a, b) => a.name.localeCompare(b.name))
  }, [aoisData?.data])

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

  const handleSort = (
    column: "acquisition_time" | "cloud_cover" | "data_coverage"
  ) => {
    if (sortBy === column) {
      setPage(1)
      updateFilters({ scenesSortOrder: sortOrder === "asc" ? "desc" : "asc" })
    } else {
      setPage(1)
      updateFilters({
        scenesSortBy: column,
        scenesSortOrder: "desc",
      } as Partial<typeof search>)
    }
  }

  const getSortIcon = (
    column: "acquisition_time" | "cloud_cover" | "data_coverage"
  ) => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  if (isLoading) {
    return (
      <VStack align="stretch" gap={4}>
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} height="100px" />
        ))}
      </VStack>
    )
  }

  return (
    <VStack align="stretch" gap={4}>
      <HStack gap={2} flexWrap="wrap">
        <Input
          placeholder="Search by AOI..."
          value={localSearchQuery}
          onChange={(e) => setLocalSearchQuery(e.target.value)}
          maxW="250px"
          size="sm"
        />
        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => {
            setPage(1)
            updateFilters({
              scenesStatus: e.target.value,
            })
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
          <option value="alert">Alert</option>
        </select>
        <select
          aria-label="Filter by AOI"
          value={aoiFilter}
          onChange={(e) => {
            setPage(1)
            updateFilters({
              scenesAoi: e.target.value !== "all" ? e.target.value : undefined,
            })
          }}
          style={{
            maxWidth: "200px",
            padding: "0.5rem",
            borderRadius: "0.375rem",
            borderWidth: "1px",
            fontSize: "0.875rem",
          }}
        >
          <option value="all">All AOIs</option>
          {uniqueAois.map((aoi) => (
            <option key={aoi.id} value={aoi.id}>
              {aoi.name}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter by satellite"
          value={satelliteFilter}
          onChange={(e) => {
            setPage(1)
            updateFilters({
              scenesSatellite:
                e.target.value !== "all" ? e.target.value : undefined,
            })
          }}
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
        <Box
          p={8}
          textAlign="center"
          color="gray.600"
          _dark={{ color: "gray.400" }}
        >
          <FiImage size={48} style={{ margin: "0 auto" }} />
          <Text mt={2}>No scenes match the current filters</Text>
        </Box>
      ) : (
        <TableContainer>
          <Table.Root size="sm">
            <Table.Header>
              <Table.Row>
                <Table.ColumnHeader>Preview</Table.ColumnHeader>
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
                            (scene.signed_thumbnail_url || scene.signed_url) ??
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
                      <Text
                        fontSize="sm"
                        color="gray.600"
                        _dark={{ color: "gray.400" }}
                      >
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
                      <Text
                        fontSize="sm"
                        color="gray.600"
                        _dark={{ color: "gray.400" }}
                      >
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
          <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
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
  )
}

export default MonitoringScenes
