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
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { FiArrowLeft } from "react-icons/fi"

import { MonitoringsService } from "@/client"
import DeleteMonitoring from "@/components/Monitorings/DeleteMonitoring"
import EditMonitoring from "@/components/Monitorings/EditMonitoring"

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

  const handleBack = () => {
    navigate({ to: "/dashboard/monitorings" })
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

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const getMonitoringTypeName = (type: string) => {
    const typeMap: Record<string, string> = {
      natural_language: "Natural Language",
      snow_detection: "Snow Detection",
      wildfire_detection: "Wildfire Detection",
      deforestation_detection: "Deforestation Detection",
      military_buildup_detection: "Military Buildup Detection",
    }
    return typeMap[type] || type
  }

  return (
    <Container maxW="full">
      <Button
        variant="ghost"
        onClick={handleBack}
        mt={12}
        mb={4}
        leftIcon={<FiArrowLeft />}
      >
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
            <VStack align="start" gap={4}>
              <Box>
                <Text fontWeight="bold" mb={2}>
                  Monitoring Type
                </Text>
                <Text>{getMonitoringTypeName(monitoring.monitoring_type)}</Text>
              </Box>

              {monitoring.monitoring_definition && (
                <Box>
                  <Text fontWeight="bold" mb={2}>
                    Monitoring Definition
                  </Text>
                  <Text whiteSpace="pre-wrap">
                    {monitoring.monitoring_definition}
                  </Text>
                </Box>
              )}

              <Box>
                <Text fontWeight="bold" mb={2}>
                  Created
                </Text>
                <Text>{formatDate(monitoring.created_at)}</Text>
              </Box>

              <Box>
                <Text fontWeight="bold" mb={2}>
                  Last Updated
                </Text>
                <Text>{formatDate(monitoring.updated_at)}</Text>
              </Box>

              {"aois" in monitoring && monitoring.aois && (
                <Box>
                  <Text fontWeight="bold" mb={2}>
                    Number of AOIs
                  </Text>
                  <Text>{monitoring.aois.length}</Text>
                </Box>
              )}
            </VStack>
          </Box>
        </Tabs.Content>

        <Tabs.Content value="aois">
          <Box p={4}>
            <Text color="gray.600">
              AOI management will be implemented in a future update.
            </Text>
            {"aois" in monitoring && monitoring.aois && (
              <Text mt={2}>Total AOIs: {monitoring.aois.length}</Text>
            )}
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scenes">
          <Box p={4}>
            <Text color="gray.600">
              Scene listing will be implemented in a future update.
            </Text>
          </Box>
        </Tabs.Content>

        <Tabs.Content value="interpretations">
          <Box p={4}>
            <Text color="gray.600">
              Interpretation listing will be implemented in a future update.
            </Text>
          </Box>
        </Tabs.Content>

        <Tabs.Content value="notifications">
          <Box p={4}>
            <Text color="gray.600">
              Notification listing will be implemented in a future update.
            </Text>
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
