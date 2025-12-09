import {
  Badge,
  Box,
  Image,
  Skeleton,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { FiImage } from "react-icons/fi"

import type { MonitoringPublic } from "@/client"
import { ScenesService } from "@/client"

interface MonitoringScenesProps {
  monitoring: MonitoringPublic
}

const MonitoringScenes = ({ monitoring }: MonitoringScenesProps) => {
  const { data: scenesData, isLoading } = useQuery({
    queryKey: ["scenes", "monitoring", monitoring.id],
    queryFn: () =>
      ScenesService.readScenesForMonitoring({
        monitoringId: monitoring.id,
        limit: 100,
      }),
  })

  const scenes = scenesData?.data ?? []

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
    hasAlert?: boolean
  ) => {
    if (!processed) {
      return (
        <Badge colorPalette="yellow" variant="solid" size="sm">
          Not Processed
        </Badge>
      )
    }
    if (hasAlert) {
      return (
        <Badge colorPalette="red" variant="solid" size="sm">
          Alert
        </Badge>
      )
    }
    return (
      <Badge colorPalette="green" variant="solid" size="sm">
        Processed
      </Badge>
    )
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

  if (scenes.length === 0) {
    return (
      <Box p={8} textAlign="center" color="gray.500">
        <FiImage size={48} style={{ margin: "0 auto" }} />
        <Text mt={2}>No scenes found for this monitoring</Text>
      </Box>
    )
  }

  return (
    <VStack align="stretch" gap={4}>
      <Text fontSize="lg" fontWeight="semibold">
        {scenes.length} {scenes.length === 1 ? "Scene" : "Scenes"}
      </Text>

      <Box overflowX="auto">
        <Table.Root variant="outline" size="sm">
          <Table.Header>
            <Table.Row>
              <Table.ColumnHeader>Preview</Table.ColumnHeader>
              <Table.ColumnHeader>Image ID</Table.ColumnHeader>
              <Table.ColumnHeader>Created</Table.ColumnHeader>
              <Table.ColumnHeader>Cloud Cover</Table.ColumnHeader>
              <Table.ColumnHeader>Status</Table.ColumnHeader>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {scenes.map((scene) => (
              <Table.Row key={scene.id}>
                <Table.Cell>
                  <Box width="60px" height="60px">
                    {scene.url ? (
                      <Image
                        src={scene.url}
                        alt={`Scene ${scene.image_id}`}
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
                  <Text fontSize="sm" fontFamily="mono">
                    {scene.image_id}
                  </Text>
                </Table.Cell>
                <Table.Cell>
                  <Text fontSize="sm">{formatDate(scene.created_at)}</Text>
                </Table.Cell>
                <Table.Cell>
                  {scene.cloud_cover !== null &&
                  scene.cloud_cover !== undefined ? (
                    <Text fontSize="sm">
                      {Math.round(scene.cloud_cover * 100)}%
                    </Text>
                  ) : (
                    <Text fontSize="sm" color="gray.500">
                      N/A
                    </Text>
                  )}
                </Table.Cell>
                <Table.Cell>
                  {getProcessingStatusBadge(scene.processed)}
                </Table.Cell>
              </Table.Row>
            ))}
          </Table.Body>
        </Table.Root>
      </Box>
    </VStack>
  )
}

export default MonitoringScenes
