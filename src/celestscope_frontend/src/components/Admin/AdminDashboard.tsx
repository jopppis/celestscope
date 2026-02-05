import {
  Badge,
  Box,
  Button,
  Card,
  Flex,
  Grid,
  Heading,
  HStack,
  Icon,
  SimpleGrid,
  Skeleton,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { formatDistanceToNow } from "date-fns"
import {
  FiActivity,
  FiAlertTriangle,
  FiBell,
  FiClock,
  FiImage,
  FiLayers,
  FiRefreshCw,
  FiSettings,
  FiUsers,
} from "react-icons/fi"

import {
  AdminService,
  type SchedulerJob,
  type SystemSettingsPublic,
  type SystemStats,
} from "@/client"
import { Switch } from "@/components/ui/switch"

const AdminDashboard = () => {
  const queryClient = useQueryClient()

  const {
    data: stats,
    isLoading: statsLoading,
    refetch: refetchStats,
    isRefetching: statsRefetching,
  } = useQuery<SystemStats>({
    queryKey: ["adminStats"],
    queryFn: () => AdminService.getSystemStats(),
    refetchInterval: 60 * 1000,
  })

  const {
    data: schedulerJobs,
    isLoading: jobsLoading,
    refetch: refetchJobs,
    isRefetching: jobsRefetching,
  } = useQuery({
    queryKey: ["adminSchedulerJobs"],
    queryFn: () => AdminService.listSchedulerJobs(),
    refetchInterval: 60 * 1000,
  })

  const { data: systemSettings, isLoading: settingsLoading } =
    useQuery<SystemSettingsPublic>({
      queryKey: ["adminSettings"],
      queryFn: () => AdminService.getSystemSettings(),
    })

  const updateSettingsMutation = useMutation({
    mutationFn: (data: { registration_enabled: boolean }) =>
      AdminService.updateSystemSettings({ requestBody: data }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["adminSettings"] })
    },
  })

  const handleRefresh = () => {
    refetchStats()
    refetchJobs()
  }

  const isRefreshing = statsRefetching || jobsRefetching

  return (
    <VStack align="stretch" gap={6}>
      <Flex justify="space-between" align="center">
        <Heading as="h1" size="md">
          System Overview
        </Heading>
        <Button
          size="sm"
          variant="outline"
          onClick={handleRefresh}
          disabled={isRefreshing}
          loading={isRefreshing}
        >
          <FiRefreshCw />
          Refresh
        </Button>
      </Flex>

      <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap={4}>
        <StatCard
          label="Total Users"
          value={stats?.total_users}
          icon={FiUsers}
          color="blue"
          isLoading={statsLoading}
        />
        <StatCard
          label="Total Monitorings"
          value={stats?.total_monitorings}
          subtitle={`${stats?.active_monitorings ?? 0} active`}
          icon={FiActivity}
          color="teal"
          isLoading={statsLoading}
        />
        <StatCard
          label="Scenes Processed"
          value={stats?.processed_scenes}
          subtitle={`${stats?.unprocessed_scenes ?? 0} pending`}
          icon={FiLayers}
          color="green"
          isLoading={statsLoading}
        />
        <StatCard
          label="Total Alerts"
          value={stats?.total_alerts}
          icon={FiAlertTriangle}
          color="orange"
          isLoading={statsLoading}
        />
      </SimpleGrid>

      <Grid templateColumns={{ base: "1fr", lg: "1fr 1fr" }} gap={6}>
        <Card.Root>
          <Card.Header>
            <Heading size="sm">Additional Statistics</Heading>
          </Card.Header>
          <Card.Body>
            {statsLoading ? (
              <VStack align="stretch" gap={3}>
                {[1, 2, 3, 4].map((i) => (
                  <Skeleton key={i} height="40px" />
                ))}
              </VStack>
            ) : (
              <VStack align="stretch" gap={3}>
                <StatRow
                  icon={FiImage}
                  label="Total Images"
                  value={stats?.total_images ?? 0}
                />
                <StatRow
                  icon={FiLayers}
                  label="Total Scenes"
                  value={stats?.total_scenes ?? 0}
                />
                <StatRow
                  icon={FiActivity}
                  label="Total Interpretations"
                  value={stats?.total_interpretations ?? 0}
                />
                <StatRow
                  icon={FiBell}
                  label="Total Notifications"
                  value={stats?.total_notifications ?? 0}
                />
              </VStack>
            )}
          </Card.Body>
        </Card.Root>

        <Card.Root>
          <Card.Header>
            <Heading as="h2" size="sm">
              Background Jobs
            </Heading>
          </Card.Header>
          <Card.Body>
            {jobsLoading ? (
              <VStack align="stretch" gap={3}>
                {[1, 2, 3].map((i) => (
                  <Skeleton key={i} height="60px" />
                ))}
              </VStack>
            ) : schedulerJobs?.data && schedulerJobs.data.length > 0 ? (
              <VStack align="stretch" gap={3}>
                {schedulerJobs.data.slice(0, 5).map((job: SchedulerJob) => (
                  <JobCard key={job.id} job={job} />
                ))}
              </VStack>
            ) : (
              <Text fontSize="sm" color="gray.500">
                No scheduled jobs found
              </Text>
            )}
          </Card.Body>
        </Card.Root>
      </Grid>

      <Card.Root>
        <Card.Header>
          <HStack gap={2}>
            <Icon
              as={FiSettings}
              color="gray.600"
              _dark={{ color: "gray.400" }}
            />
            <Heading as="h2" size="sm">
              System Settings
            </Heading>
          </HStack>
        </Card.Header>
        <Card.Body>
          {settingsLoading ? (
            <Skeleton height="40px" />
          ) : (
            <Flex justify="space-between" align="center">
              <Box>
                <Text fontWeight="medium">User Registration</Text>
                <Text
                  fontSize="sm"
                  color="gray.600"
                  _dark={{ color: "gray.400" }}
                >
                  Allow new users to sign up
                </Text>
              </Box>
              <Switch
                colorPalette="teal"
                checked={systemSettings?.registration_enabled ?? true}
                onCheckedChange={(e) =>
                  updateSettingsMutation.mutate({
                    registration_enabled: e.checked,
                  })
                }
                disabled={updateSettingsMutation.isPending}
                aria-label="Allow user registration"
              />
            </Flex>
          )}
        </Card.Body>
      </Card.Root>
    </VStack>
  )
}

interface StatCardProps {
  label: string
  value?: number
  subtitle?: string
  icon: React.ElementType
  color: string
  isLoading: boolean
}

function StatCard({
  label,
  value,
  subtitle,
  icon: IconComponent,
  color,
  isLoading,
}: StatCardProps) {
  return (
    <Card.Root>
      <Card.Body p={4}>
        <Flex justify="space-between" align="flex-start" mb={2}>
          <Box
            p={2}
            borderRadius="md"
            bg={`${color}.50`}
            _dark={{ bg: `${color}.900` }}
          >
            <Icon as={IconComponent} fontSize="xl" color={`${color}.500`} />
          </Box>
        </Flex>
        {isLoading ? (
          <Skeleton height="32px" width="60%" mb={1} />
        ) : (
          <Text fontSize="2xl" fontWeight="bold" fontFamily="mono" mb={0.5}>
            {value ?? 0}
          </Text>
        )}
        <Text
          fontSize="xs"
          color="gray.600"
          _dark={{ color: "gray.300" }}
          fontWeight="500"
        >
          {label}
        </Text>
        {subtitle && (
          <Text
            fontSize="xs"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mt={1}
          >
            {subtitle}
          </Text>
        )}
      </Card.Body>
    </Card.Root>
  )
}

interface StatRowProps {
  icon: React.ElementType
  label: string
  value: number
}

function StatRow({ icon: IconComponent, label, value }: StatRowProps) {
  return (
    <Flex justify="space-between" align="center">
      <HStack gap={2}>
        <Icon
          as={IconComponent}
          color="gray.600"
          _dark={{ color: "gray.400" }}
        />
        <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
          {label}
        </Text>
      </HStack>
      <Text fontSize="sm" fontWeight="medium" fontFamily="mono">
        {value}
      </Text>
    </Flex>
  )
}

interface JobCardProps {
  job: SchedulerJob
}

function JobCard({ job }: JobCardProps) {
  const nextRun = job.next_run_time
    ? formatDistanceToNow(new Date(job.next_run_time), { addSuffix: true })
    : "Not scheduled"

  return (
    <Box
      p={3}
      borderRadius="md"
      borderWidth="1px"
      borderColor="gray.200"
      bg="gray.50"
      _dark={{ borderColor: "gray.700", bg: "gray.900" }}
    >
      <Flex justify="space-between" align="flex-start" mb={1}>
        <Text fontWeight="medium" fontSize="sm">
          {job.name}
        </Text>
        <Badge
          bg={job.next_run_time ? "success.bg" : "status.muted"}
          color="white"
          fontSize="xs"
          px={2}
          fontWeight="600"
        >
          {job.next_run_time ? "Active" : "Inactive"}
        </Badge>
      </Flex>
      <HStack
        fontSize="xs"
        color="gray.600"
        _dark={{ color: "gray.400" }}
        gap={3}
      >
        <HStack gap={1}>
          <Icon as={FiClock} />
          <Text>{nextRun}</Text>
        </HStack>
        {job.trigger && (
          <Text>
            Trigger:{" "}
            {job.trigger.charAt(0).toUpperCase() + job.trigger.slice(1)}
          </Text>
        )}
      </HStack>
    </Box>
  )
}

export default AdminDashboard
