import {
  Badge,
  Box,
  Card,
  HStack,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"
import { FiBox } from "react-icons/fi"

import type { MonitoringPublic } from "@/client"
import { InterpretationsService } from "@/client"

interface MonitoringInterpretationsProps {
  monitoring: MonitoringPublic
}

const MonitoringInterpretations = ({
  monitoring,
}: MonitoringInterpretationsProps) => {
  const navigate = useNavigate()

  const { data: interpretationsData, isLoading } = useQuery({
    queryKey: ["interpretations", "monitoring", monitoring.id],
    queryFn: () =>
      InterpretationsService.readInterpretationsForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
      }),
  })

  const interpretations = interpretationsData?.data ?? []

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const handleInterpretationClick = (sceneId: string) => {
    const returnTo = window.location.pathname + window.location.search
    navigate({
      to: "/dashboard/scenes/$id",
      params: { id: sceneId },
      search: { returnTo },
    })
  }

  if (isLoading) {
    return (
      <VStack align="stretch" gap={4}>
        {[...Array(5)].map((_, i) => (
          <Skeleton key={i} height="120px" />
        ))}
      </VStack>
    )
  }

  if (interpretations.length === 0) {
    return (
      <Box p={8} textAlign="center" color="gray.500">
        <FiBox size={48} style={{ margin: "0 auto" }} />
        <Text mt={2}>No interpretations found for this monitoring</Text>
      </Box>
    )
  }

  return (
    <VStack align="stretch" gap={4}>
      <Text fontSize="lg" fontWeight="semibold">
        {interpretations.length}{" "}
        {interpretations.length === 1 ? "Interpretation" : "Interpretations"}
      </Text>

      {interpretations.map((interpretation) => (
        <Card.Root
          key={interpretation.id}
          cursor="pointer"
          _hover={{ bg: "gray.50", _dark: { bg: "gray.800" } }}
          onClick={() => handleInterpretationClick(interpretation.scene_id)}
        >
          <Card.Body>
            <VStack align="stretch" gap={3}>
              <HStack justify="space-between" flexWrap="wrap" gap={2}>
                <HStack gap={2}>
                  {interpretation.alert_triggered && (
                    <Badge colorPalette="red" variant="solid" size="sm">
                      Alert
                    </Badge>
                  )}
                  {interpretation.confidence !== null &&
                    interpretation.confidence !== undefined && (
                      <Badge
                        colorPalette={
                          interpretation.confidence >= 0.8
                            ? "green"
                            : interpretation.confidence >= 0.5
                              ? "yellow"
                              : "gray"
                        }
                        variant="outline"
                        size="sm"
                      >
                        {Math.round(interpretation.confidence * 100)}%
                        confidence
                      </Badge>
                    )}
                </HStack>
                <Text fontSize="xs" color="gray.500">
                  {formatDate(interpretation.created_at)}
                </Text>
              </HStack>

              <Text fontSize="sm" lineClamp={3}>
                {interpretation.interpretation_text}
              </Text>

              <HStack gap={4} fontSize="xs" color="gray.500">
                <Text>Model: {interpretation.model_name}</Text>
                <Text>•</Text>
                <Text>Version: {interpretation.prompt_version}</Text>
                <Text>•</Text>
                <Text>Scene: {interpretation.scene_id.slice(0, 8)}</Text>
              </HStack>
            </VStack>
          </Card.Body>
        </Card.Root>
      ))}
    </VStack>
  )
}

export default MonitoringInterpretations
