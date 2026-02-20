import {
  Badge,
  Box,
  Button,
  Container,
  Flex,
  Heading,
  HStack,
  IconButton,
  Separator,
  Skeleton,
  Tabs,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery } from "@tanstack/react-query"
import {
  createLazyFileRoute,
  getRouteApi,
  useRouter,
} from "@tanstack/react-router"
import { useCallback, useEffect, useRef, useState } from "react"
import {
  FiArrowLeft,
  FiBell,
  FiBellOff,
  FiChevronLeft,
  FiChevronRight,
  FiDownload,
  FiMap,
  FiRefreshCw,
} from "react-icons/fi"

import {
  AdminService,
  AoisService,
  InterpretationsService,
  MonitoringsService,
  NotificationsService,
  ScenesService,
} from "@/client"
import DeleteMonitoring from "@/components/Monitorings/DeleteMonitoring"
import EditMonitoring from "@/components/Monitorings/EditMonitoring"
import MonitoringAOIs from "@/components/Monitorings/MonitoringAOIs"
import MonitoringInterpretations from "@/components/Monitorings/MonitoringInterpretations"
import MonitoringNotifications from "@/components/Monitorings/MonitoringNotifications"
import MonitoringOverview from "@/components/Monitorings/MonitoringOverview"
import MonitoringScenes from "@/components/Monitorings/MonitoringScenes"
import { toaster } from "@/components/ui/toaster"
import useAuth from "@/hooks/useAuth"
import { popFromNavStack, pushToNavStack } from "@/utils"
import { fetchAllPaginated } from "@/utils/fetchAllPaginated"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"
import { getMonitoringTypeName } from "@/utils/monitoring"

export const Route = createLazyFileRoute("/dashboard/monitorings/$id")({
  component: MonitoringDetail,
})

const routeApi = getRouteApi("/dashboard/monitorings/$id")
const EXPORT_FETCH_PAGE_SIZE = 100

function TriggerProcessingButton({ monitoringId }: { monitoringId: string }) {
  const triggerMutation = useMutation({
    mutationFn: () =>
      AdminService.triggerMonitoringProcessing({ monitoringId }),
    onSuccess: () => {
      toaster.success({
        title: "Processing triggered",
        description: "The monitoring will be processed shortly.",
      })
    },
    onError: () => {
      toaster.error({
        title: "Failed to trigger processing",
        description: "Please try again later.",
      })
    },
  })

  return (
    <Button
      bg="purple.600"
      color="white"
      _hover={{ bg: "purple.700" }}
      onClick={() => triggerMutation.mutate()}
      size="sm"
      loading={triggerMutation.isPending}
    >
      <FiRefreshCw />
      Process
    </Button>
  )
}

function MonitoringDetail() {
  const { id } = routeApi.useParams()
  const { tab } = routeApi.useSearch()
  const navigate = routeApi.useNavigate()
  const router = useRouter()
  const { user } = useAuth()
  const isAdmin = user?.role === "ADMIN"

  const { data: monitoring, isLoading } = useQuery({
    queryKey: ["monitoring", id],
    queryFn: () => MonitoringsService.readMonitoring({ monitoringId: id }),
  })

  const { data: aoisData, isLoading: isLoadingAOIs } = useQuery({
    queryKey: ["aois", id],
    queryFn: () => AoisService.readAoisForMonitoring({ monitoringId: id }),
    enabled: !!id,
  })

  const aois = aoisData?.data ?? []

  const handleBack = () => {
    const stackUrl = popFromNavStack()
    if (stackUrl) {
      router.history.push(stackUrl)
    } else {
      navigate({ to: "/dashboard/monitorings", search: { page: 1 } })
    }
  }

  const handleTabChange = (details: { value: string | null }) => {
    if (details.value) {
      navigate({
        to: "/dashboard/monitorings/$id",
        params: { id },
        search: (prev) => ({ ...prev, tab: details.value as typeof tab }),
        replace: true,
      })
    }
  }

  const scrollRef = useRef<HTMLDivElement>(null)
  const [canScrollLeft, setCanScrollLeft] = useState(false)
  const [canScrollRight, setCanScrollRight] = useState(false)

  const checkScroll = useCallback(() => {
    if (scrollRef.current) {
      const { scrollLeft, scrollWidth, clientWidth } = scrollRef.current
      setCanScrollLeft(scrollLeft > 0)
      setCanScrollRight(scrollLeft + clientWidth < scrollWidth - 1)
    }
  }, [])

  useEffect(() => {
    const el = scrollRef.current
    if (!el) return

    checkScroll()

    const handleScroll = () => checkScroll()
    el.addEventListener("scroll", handleScroll)

    const observer = new ResizeObserver(() => checkScroll())
    observer.observe(el)

    return () => {
      el.removeEventListener("scroll", handleScroll)
      observer.disconnect()
    }
  }, [checkScroll])

  const scroll = (direction: "left" | "right") => {
    if (scrollRef.current) {
      const scrollAmount = 200
      scrollRef.current.scrollBy({
        left: direction === "left" ? -scrollAmount : scrollAmount,
        behavior: "smooth",
      })
    }
  }

  const handleExport = async () => {
    if (!monitoring) return

    try {
      const [scenesData, interpretationsData, notificationsData] =
        await Promise.all([
          fetchAllPaginated(
            (skip, limit) =>
              ScenesService.readScenesForMonitoring({
                monitoringId: id,
                skip,
                limit,
                includeRelations: true,
                includeSignedUrl: false,
              }),
            EXPORT_FETCH_PAGE_SIZE
          ),
          fetchAllPaginated(
            (skip, limit) =>
              InterpretationsService.readInterpretationsForMonitoring({
                monitoringId: id,
                skip,
                limit,
              }),
            EXPORT_FETCH_PAGE_SIZE
          ),
          fetchAllPaginated(
            (skip, limit) =>
              NotificationsService.readNotificationsForMonitoring({
                monitoringId: id,
                skip,
                limit,
                includeRelations: true,
              }),
            EXPORT_FETCH_PAGE_SIZE
          ),
        ])

      const exportData = {
        monitoring,
        aois,
        scenes: scenesData.data,
        interpretations: interpretationsData.data,
        notifications: notificationsData.data,
        exportedAt: new Date().toISOString(),
      }

      const blob = new Blob([JSON.stringify(exportData, null, 2)], {
        type: "application/json",
      })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `monitoring-${monitoring.name.replace(/\s+/g, "-").toLowerCase()}-${new Date().toISOString().split("T")[0]}.json`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
    } catch (error) {
      console.error("Failed to export monitoring data:", error)
    }
  }

  const handleViewOnMap = () => {
    if (!aois || aois.length === 0) return

    const mapAOIs = aois.map((aoi) => ({
      id: aoi.id,
      geometry: aoi.geometry,
    }))

    const bounds = calculateBoundsFromGeometries(mapAOIs)

    if (bounds) {
      const [[west, south], [east, north]] = bounds
      const centerLng = (west + east) / 2
      const centerLat = (south + north) / 2

      const lngDiff = Math.abs(east - west)
      const latDiff = Math.abs(north - south)
      const maxDiff = Math.max(lngDiff, latDiff)

      let zoom = 10
      if (maxDiff > 10) zoom = 4
      else if (maxDiff > 5) zoom = 5
      else if (maxDiff > 2) zoom = 6
      else if (maxDiff > 1) zoom = 7
      else if (maxDiff > 0.5) zoom = 8
      else if (maxDiff > 0.25) zoom = 9
      else if (maxDiff > 0.1) zoom = 10
      else if (maxDiff > 0.05) zoom = 11
      else zoom = 12

      pushToNavStack()
      navigate({
        to: "/dashboard/map",
        search: {
          lat: Math.round(centerLat * 100000) / 100000,
          lng: Math.round(centerLng * 100000) / 100000,
          zoom: zoom,
        },
      })
    }
  }

  if (isLoading) {
    return (
      <Container maxW="full">
        <Heading as="h1" srOnly>
          Loading monitoring
        </Heading>
        <Skeleton height="40px" width="300px" mt={12} mb={4} />
        <Skeleton height="200px" />
      </Container>
    )
  }

  if (!monitoring) {
    return (
      <Container maxW="full">
        <Heading as="h1" size="lg" mt={12}>
          Monitoring not found
        </Heading>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Button variant="ghost" onClick={handleBack} mt={12} mb={4}>
        <FiArrowLeft />
        Back
      </Button>

      <Flex
        direction={{ base: "column", md: "row" }}
        justifyContent="space-between"
        alignItems={{ base: "stretch", md: "start" }}
        gap={4}
        mb={6}
      >
        <VStack align={{ base: "center", md: "start" }} gap={2}>
          <Flex
            direction={{ base: "column", sm: "row" }}
            align={{ base: "center", sm: "center" }}
            gap={2}
          >
            <Heading
              as="h1"
              size={{ base: "lg", md: "xl" }}
              textAlign={{ base: "center", md: "left" }}
            >
              {monitoring.name}
            </Heading>
            <Badge
              bg="orbital.electric.800"
              color="white"
              fontSize="xs"
              px={2}
              fontWeight="600"
            >
              {getMonitoringTypeName(monitoring.monitoring_type)}
            </Badge>
            <Badge
              bg={monitoring.active ? "success.bg" : "status.muted"}
              color="white"
              fontSize="xs"
              px={2}
              fontWeight="600"
            >
              {monitoring.active ? "Active" : "Inactive"}
            </Badge>

            {/* Effective Notification Settings Badges */}
            <HStack gap={1}>
              <Badge
                bg={
                  monitoring.effective_email_notifications_enabled
                    ? "blue.600"
                    : "gray.500"
                }
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
                title={`Email Notifications: ${
                  monitoring.effective_email_notifications_enabled
                    ? "Enabled"
                    : "Disabled"
                }`}
              >
                <HStack gap={1}>
                  {monitoring.effective_email_notifications_enabled ? (
                    <FiBell />
                  ) : (
                    <FiBellOff />
                  )}
                  <Text>Email</Text>
                </HStack>
              </Badge>

              <Badge
                bg={
                  monitoring.effective_push_notifications_enabled
                    ? "purple.600"
                    : "gray.500"
                }
                color="white"
                fontSize="xs"
                px={2}
                fontWeight="600"
                title={`Push Notifications: ${
                  monitoring.effective_push_notifications_enabled
                    ? "Enabled"
                    : "Disabled"
                }`}
              >
                <HStack gap={1}>
                  {monitoring.effective_push_notifications_enabled ? (
                    <FiBell />
                  ) : (
                    <FiBellOff />
                  )}
                  <Text>Push</Text>
                </HStack>
              </Badge>
            </HStack>
          </Flex>
          {monitoring.description && (
            <Text color="gray.600" _dark={{ color: "gray.400" }}>
              {monitoring.description}
            </Text>
          )}
          {monitoring.monitoring_definition && (
            <Box>
              <Text
                color="gray.600"
                _dark={{ color: "gray.400" }}
                fontStyle="italic"
              >
                {monitoring.monitoring_definition}
              </Text>
            </Box>
          )}
        </VStack>

        <HStack gap={2} flexWrap="wrap">
          <Button
            variant="outline"
            borderColor="border"
            color="fg"
            _hover={{ bg: "bg.subtle", borderColor: "fg.muted" }}
            onClick={handleViewOnMap}
            size="sm"
            disabled={!aois || aois.length === 0}
          >
            <FiMap />
            View on Map
          </Button>
          <Button
            variant="outline"
            borderColor="border"
            color="fg"
            _hover={{ bg: "bg.subtle", borderColor: "fg.muted" }}
            onClick={handleExport}
            size="sm"
          >
            <FiDownload />
            Export
          </Button>
          <EditMonitoring monitoring={monitoring} />
          <DeleteMonitoring id={monitoring.id} />
          {isAdmin && <TriggerProcessingButton monitoringId={monitoring.id} />}
        </HStack>
      </Flex>

      <Separator mb={6} />

      <Tabs.Root value={tab} onValueChange={handleTabChange} variant="enclosed">
        <Flex align="center" position="relative" mb={2}>
          <IconButton
            aria-label="Scroll Left"
            variant="ghost"
            size="sm"
            onClick={() => scroll("left")}
            display={{
              base: canScrollLeft ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronLeft />
          </IconButton>
          <Tabs.List
            ref={scrollRef}
            overflowX="auto"
            whiteSpace="nowrap"
            scrollbarWidth="none"
            flex="1"
            maxW="100%"
            css={{
              "&::-webkit-scrollbar": { display: "none" },
              msOverflowStyle: "none",
            }}
          >
            <Tabs.Trigger value="overview" fontSize="sm" flexShrink={0}>
              <Text>Overview</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="aois" fontSize="sm" flexShrink={0}>
              <Text>AOIs</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="scenes" fontSize="sm" flexShrink={0}>
              <Text>Scenes</Text>
            </Tabs.Trigger>
            {monitoring.monitoring_type !== "image_only" && (
              <Tabs.Trigger
                value="interpretations"
                fontSize="sm"
                flexShrink={0}
              >
                <Text>Interpretations</Text>
              </Tabs.Trigger>
            )}
            <Tabs.Trigger value="notifications" fontSize="sm" flexShrink={0}>
              <Text>Notifications</Text>
            </Tabs.Trigger>
          </Tabs.List>
          <IconButton
            aria-label="Scroll Right"
            variant="ghost"
            size="sm"
            onClick={() => scroll("right")}
            display={{
              base: canScrollRight ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronRight />
          </IconButton>
        </Flex>

        <Tabs.Content value="overview">
          <Box p={4}>
            <Heading as="h2" size="md" mb={4}>
              Overview
            </Heading>
            <MonitoringOverview
              monitoring={monitoring}
              aois={aois}
              isLoadingAOIs={isLoadingAOIs}
            />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="aois">
          <Box p={4}>
            <Heading as="h2" size="md" mb={4}>
              Areas of Interest
            </Heading>
            <MonitoringAOIs
              monitoring={monitoring}
              aois={aois}
              isLoading={isLoadingAOIs}
            />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scenes">
          <Box p={4}>
            <Heading as="h2" size="md" mb={4}>
              Satellite Scenes
            </Heading>
            <MonitoringScenes monitoring={monitoring} />
          </Box>
        </Tabs.Content>

        {monitoring.monitoring_type !== "image_only" && (
          <Tabs.Content value="interpretations">
            <Box p={4}>
              <Heading as="h2" size="md" mb={4}>
                AI Interpretations
              </Heading>
              <MonitoringInterpretations monitoring={monitoring} />
            </Box>
          </Tabs.Content>
        )}

        <Tabs.Content value="notifications">
          <Box p={4}>
            <Heading as="h2" size="md" mb={4}>
              Notifications
            </Heading>
            <MonitoringNotifications monitoring={monitoring} />
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
