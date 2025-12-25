import {
  Badge,
  Box,
  Button,
  Container,
  Flex,
  Heading,
  HStack,
  Separator,
  Skeleton,
  Tabs,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import {
  createLazyFileRoute,
  useNavigate,
  useRouter,
} from "@tanstack/react-router"
import {
  FiArrowLeft,
  FiBell,
  FiDownload,
  FiFileText,
  FiImage,
  FiInfo,
  FiMap,
  FiMapPin,
} from "react-icons/fi"

import {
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
import { popFromNavStack, pushToNavStack } from "@/utils"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"
import { getMonitoringTypeName } from "@/utils/monitoring"

export const Route = createLazyFileRoute("/dashboard/monitorings/$id")({
  component: MonitoringDetail,
})

function MonitoringDetail() {
  const { id } = Route.useParams()
  const { tab } = Route.useSearch()
  const navigate = useNavigate()
  const router = useRouter()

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

  const handleExport = async () => {
    if (!monitoring) return

    try {
      const [scenesData, interpretationsData, notificationsData] =
        await Promise.all([
          ScenesService.readScenesForMonitoring({
            monitoringId: id,
            limit: 1000,
            includeRelations: true,
            includeSignedUrl: false,
          }),
          InterpretationsService.readInterpretationsForMonitoring({
            monitoringId: id,
            limit: 1000,
          }),
          NotificationsService.readNotificationsForMonitoring({
            monitoringId: id,
            limit: 1000,
            includeRelations: true,
          }),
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
          <Flex
            direction={{ base: "column", sm: "row" }}
            gap={{ base: 1, sm: 4 }}
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
          >
            <Text>
              Created: {new Date(monitoring.created_at).toLocaleDateString()}
            </Text>
            <Text display={{ base: "none", sm: "block" }}>•</Text>
            <Text>
              Updated: {new Date(monitoring.updated_at).toLocaleDateString()}
            </Text>
            <Text display={{ base: "none", sm: "block" }}>•</Text>
            <Text>
              Max Allowed Cloud Cover:{" "}
              {monitoring.max_cloud_cover !== null &&
              monitoring.max_cloud_cover !== undefined
                ? `${Math.round(monitoring.max_cloud_cover)}%`
                : "100%"}
            </Text>
            {monitoring.monitoring_start_time && (
              <>
                <Text display={{ base: "none", sm: "block" }}>•</Text>
                <Text>
                  Monitoring Start Time:{" "}
                  {new Date(monitoring.monitoring_start_time).toLocaleString()}
                </Text>
              </>
            )}
          </Flex>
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
        </HStack>
      </Flex>

      <Separator mb={6} />

      <Tabs.Root value={tab} onValueChange={handleTabChange} variant="enclosed">
        <Tabs.List>
          <Tabs.Trigger value="overview" fontSize={{ base: "xl", lg: "md" }}>
            <FiInfo />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Overview
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="aois" fontSize={{ base: "xl", lg: "md" }}>
            <FiMapPin />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              AOIs
            </Text>
          </Tabs.Trigger>
          <Tabs.Trigger value="scenes" fontSize={{ base: "xl", lg: "md" }}>
            <FiImage />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Scenes
            </Text>
          </Tabs.Trigger>
          {monitoring.monitoring_type !== "image_only" && (
            <Tabs.Trigger
              value="interpretations"
              fontSize={{ base: "xl", lg: "md" }}
            >
              <FiFileText />
              <Text
                display={{ base: "none", lg: "inline" }}
                ml={1}
                fontSize="sm"
              >
                Interpretations
              </Text>
            </Tabs.Trigger>
          )}
          <Tabs.Trigger
            value="notifications"
            fontSize={{ base: "xl", lg: "md" }}
          >
            <FiBell />
            <Text display={{ base: "none", lg: "inline" }} ml={1} fontSize="sm">
              Notifications
            </Text>
          </Tabs.Trigger>
        </Tabs.List>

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
