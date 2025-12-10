import {
  Badge,
  Box,
  Button,
  Container,
  Flex,
  HStack,
  Heading,
  Separator,
  Skeleton,
  Tabs,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { FiArrowLeft, FiDownload } from "react-icons/fi"
import { z } from "zod"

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

const monitoringDetailSearchSchema = z.object({
  tab: z
    .enum(["overview", "aois", "scenes", "interpretations", "notifications"])
    .optional()
    .default("overview"),
  // Scenes tab filters
  scenesSearch: z.string().optional(),
  scenesStatus: z.string().optional(),
  scenesSatellite: z.string().optional(),
  scenesSortBy: z.enum(["acquisition_time", "cloud_cover"]).optional(),
  scenesSortOrder: z.enum(["asc", "desc"]).optional(),
  // Notifications tab filters
  notificationsStatus: z.string().optional(),
  notificationsSortBy: z.enum(["date", "sent"]).optional(),
  notificationsSortOrder: z.enum(["asc", "desc"]).optional(),
})

export const Route = createFileRoute("/dashboard/monitorings/$id")({
  component: MonitoringDetail,
  validateSearch: (search) => monitoringDetailSearchSchema.parse(search),
})

function MonitoringDetail() {
  const { id } = Route.useParams()
  const { tab } = Route.useSearch()
  const navigate = useNavigate()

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
    navigate({ to: "/dashboard/monitorings", search: { page: 1 } })
  }

  const handleTabChange = (details: { value: string | null }) => {
    if (details.value) {
      navigate({
        to: "/dashboard/monitorings/$id",
        params: { id },
        search: { tab: details.value as typeof tab },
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

  if (isLoading) {
    return (
      <Container maxW="full">
        <Skeleton height="40px" width="300px" mt={12} mb={4} />
        <Skeleton height="200px" />
      </Container>
    )
  }

  if (!monitoring) {
    return (
      <Container maxW="full">
        <Text mt={12}>Monitoring not found</Text>
      </Container>
    )
  }

  return (
    <Container maxW="full">
      <Button variant="ghost" onClick={handleBack} mt={12} mb={4}>
        <FiArrowLeft />
        Back to Monitorings
      </Button>

      <Flex justifyContent="space-between" alignItems="start" mb={6}>
        <VStack align="start" gap={2}>
          <HStack>
            <Heading size="xl">{monitoring.name}</Heading>
            <Badge
              colorPalette={monitoring.active ? "green" : "gray"}
              variant="solid"
            >
              {monitoring.active ? "Active" : "Inactive"}
            </Badge>
          </HStack>
          {monitoring.description && (
            <Text color="gray.600">{monitoring.description}</Text>
          )}
          <HStack gap={4} fontSize="sm" color="gray.500">
            <Text>
              Created: {new Date(monitoring.created_at).toLocaleDateString()}
            </Text>
            <Text>•</Text>
            <Text>
              Updated: {new Date(monitoring.updated_at).toLocaleDateString()}
            </Text>
          </HStack>
        </VStack>

        <HStack gap={2}>
          <Button
            variant="outline"
            colorPalette="blue"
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
          <Tabs.Trigger value="overview">Overview</Tabs.Trigger>
          <Tabs.Trigger value="aois">AOIs</Tabs.Trigger>
          <Tabs.Trigger value="scenes">Scenes</Tabs.Trigger>
          <Tabs.Trigger value="interpretations">Interpretations</Tabs.Trigger>
          <Tabs.Trigger value="notifications">Notifications</Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="overview">
          <Box p={4}>
            <MonitoringOverview
              monitoring={monitoring}
              aois={aois}
              isLoadingAOIs={isLoadingAOIs}
            />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="aois">
          <Box p={4}>
            <MonitoringAOIs
              monitoring={monitoring}
              aois={aois}
              isLoading={isLoadingAOIs}
            />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scenes">
          <Box p={4}>
            <MonitoringScenes monitoring={monitoring} />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="interpretations">
          <Box p={4}>
            <MonitoringInterpretations monitoring={monitoring} />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="notifications">
          <Box p={4}>
            <MonitoringNotifications monitoring={monitoring} />
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
