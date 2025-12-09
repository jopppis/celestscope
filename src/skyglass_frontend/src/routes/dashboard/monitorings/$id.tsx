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
import { FiArrowLeft } from "react-icons/fi"

import { AoisService, MonitoringsService } from "@/client"
import DeleteMonitoring from "@/components/Monitorings/DeleteMonitoring"
import EditMonitoring from "@/components/Monitorings/EditMonitoring"
import MonitoringAOIs from "@/components/Monitorings/MonitoringAOIs"
import MonitoringOverview from "@/components/Monitorings/MonitoringOverview"
import MonitoringScenes from "@/components/Monitorings/MonitoringScenes"
import MonitoringInterpretations from "@/components/Monitorings/MonitoringInterpretations"
import MonitoringNotifications from "@/components/Monitorings/MonitoringNotifications"

export const Route = createFileRoute("/dashboard/monitorings/$id")({
  component: MonitoringDetail,
})

function MonitoringDetail() {
  const { id } = Route.useParams()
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
          <EditMonitoring monitoring={monitoring} />
          <DeleteMonitoring id={monitoring.id} />
        </HStack>
      </Flex>

      <Separator mb={6} />

      <Tabs.Root defaultValue="overview" variant="enclosed">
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
