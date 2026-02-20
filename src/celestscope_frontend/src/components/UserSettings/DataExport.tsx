import {
  Box,
  Button,
  Container,
  Heading,
  HStack,
  Separator,
  Stack,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery } from "@tanstack/react-query"
import { FiDownload, FiPackage } from "react-icons/fi"

import {
  type MonitoringExport,
  MonitoringsService,
  type UserDataExport,
  UsersService,
} from "@/client"
import { toaster } from "@/components/ui/toaster"
import { fetchAllPaginated } from "@/utils/fetchAllPaginated"

const EXPORT_MONITORINGS_PAGE_SIZE = 50

const DataExport = () => {
  const { data: monitorings, isLoading: monitoringsLoading } = useQuery({
    queryKey: ["monitorings"],
    queryFn: () =>
      fetchAllPaginated(
        (skip, limit) =>
          MonitoringsService.readMonitorings({
            skip,
            limit,
            sortBy: "name",
            sortOrder: "asc",
          }),
        EXPORT_MONITORINGS_PAGE_SIZE
      ),
  })

  const exportUserMutation = useMutation({
    mutationFn: () => UsersService.exportUserData(),
    onSuccess: (data: UserDataExport) => {
      downloadJsonFile(
        data,
        `celestscope-user-export-${new Date().toISOString().split("T")[0]}.json`
      )
      toaster.create({
        title: "Export successful",
        description: "Your data has been exported successfully.",
        type: "success",
      })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Export failed",
        description:
          error.message || "Failed to export data. Please try again.",
        type: "error",
      })
    },
  })

  const exportMonitoringMutation = useMutation({
    mutationFn: (monitoringId: string) =>
      MonitoringsService.exportMonitoringData({ monitoringId }),
    onSuccess: (data: MonitoringExport) => {
      const filename = `celestscope-monitoring-${data.monitoring.name.replace(/\s+/g, "-").toLowerCase()}-${new Date().toISOString().split("T")[0]}.json`
      downloadJsonFile(data, filename)
      toaster.create({
        title: "Monitoring exported",
        description: `Monitoring "${data.monitoring.name}" has been exported successfully.`,
        type: "success",
      })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Export failed",
        description:
          error.message || "Failed to export monitoring. Please try again.",
        type: "error",
      })
    },
  })

  const downloadJsonFile = (data: unknown, filename: string) => {
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  return (
    <Container maxW="full">
      <Heading as="h2" size="sm" py={4}>
        Data Export
      </Heading>

      <VStack align="stretch" gap={6}>
        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Export All User Data
          </Heading>
          <Text
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mb={3}
          >
            Download a complete copy of all your data including monitorings,
            areas of interest, scenes, interpretations, and notifications. This
            export is provided for GDPR compliance and data portability.
          </Text>
          <Box
            p={4}
            borderRadius="md"
            borderWidth="1px"
            borderColor="gray.200"
            bg="gray.50"
            _dark={{ borderColor: "gray.700", bg: "gray.900" }}
            mb={4}
          >
            <Text fontSize="sm" fontWeight="medium" mb={2}>
              The export includes:
            </Text>
            <Stack fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
              <Text>• Your user profile information</Text>
              <Text>• All monitorings and their configurations</Text>
              <Text>• All areas of interest (AOIs)</Text>
              <Text>• All processed scenes</Text>
              <Text>• All interpretations and alerts</Text>
              <Text>• All notifications</Text>
            </Stack>
          </Box>
          <Button
            variant={"accent" as any}
            onClick={() => exportUserMutation.mutate()}
            loading={exportUserMutation.isPending}
            disabled={exportUserMutation.isPending}
          >
            <FiDownload />
            Export All Data
          </Button>
        </Box>

        <Separator />

        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Export Specific Monitoring
          </Heading>
          <Text
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mb={3}
          >
            Download data for a specific monitoring including its configuration,
            areas of interest, scenes, and interpretations.
          </Text>
          {monitoringsLoading ? (
            <Text fontSize="sm" color="gray.500">
              Loading monitorings...
            </Text>
          ) : monitorings?.data && monitorings.data.length > 0 ? (
            <VStack align="stretch" gap={2}>
              {monitorings.data.map((monitoring) => (
                <Box
                  key={monitoring.id}
                  p={3}
                  borderRadius="md"
                  borderWidth="1px"
                  borderColor="gray.200"
                  bg="white"
                  _dark={{ borderColor: "gray.700", bg: "gray.800" }}
                >
                  <HStack justify="space-between">
                    <Box flex="1">
                      <Text fontWeight="medium" fontSize="sm">
                        {monitoring.name}
                      </Text>
                      {monitoring.description && (
                        <Text
                          fontSize="xs"
                          color="gray.600"
                          _dark={{ color: "gray.400" }}
                        >
                          {monitoring.description}
                        </Text>
                      )}
                    </Box>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        exportMonitoringMutation.mutate(monitoring.id)
                      }
                      loading={exportMonitoringMutation.isPending}
                      disabled={exportMonitoringMutation.isPending}
                    >
                      <FiPackage />
                      Export
                    </Button>
                  </HStack>
                </Box>
              ))}
            </VStack>
          ) : (
            <Text fontSize="sm" color="gray.500">
              No monitorings available to export.
            </Text>
          )}
        </Box>
      </VStack>
    </Container>
  )
}

export default DataExport
