import { Badge, Box, Button, Flex, Table, Text } from "@chakra-ui/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { FiPause, FiPlay, FiPlayCircle } from "react-icons/fi"

import { AdminService, type SchedulerJob } from "@/client"
import PendingSchedulerJobs from "@/components/Pending/PendingSchedulerJobs"
import { TableContainer } from "@/components/ui/table-container"
import { toaster } from "@/components/ui/toaster"

function getSchedulerJobsQueryOptions() {
  return {
    queryFn: () => AdminService.listSchedulerJobs(),
    queryKey: ["scheduler-jobs"],
  }
}

interface JobActionButtonsProps {
  job: SchedulerJob
}

function JobActionButtons({ job }: JobActionButtonsProps) {
  const queryClient = useQueryClient()

  const runJobMutation = useMutation({
    mutationFn: (jobId: string) => AdminService.runSchedulerJob({ jobId }),
    onSuccess: () => {
      toaster.create({
        title: "Job Triggered",
        description: `Job "${job.name}" has been triggered to run now.`,
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["scheduler-jobs"] })
    },
    onError: () => {
      toaster.create({
        title: "Failed to Run Job",
        description: "An error occurred while triggering the job.",
        type: "error",
      })
    },
  })

  const pauseJobMutation = useMutation({
    mutationFn: (jobId: string) => AdminService.pauseSchedulerJob({ jobId }),
    onSuccess: () => {
      toaster.create({
        title: "Job Paused",
        description: `Job "${job.name}" has been paused.`,
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["scheduler-jobs"] })
    },
    onError: () => {
      toaster.create({
        title: "Failed to Pause Job",
        description: "An error occurred while pausing the job.",
        type: "error",
      })
    },
  })

  const resumeJobMutation = useMutation({
    mutationFn: (jobId: string) => AdminService.resumeSchedulerJob({ jobId }),
    onSuccess: () => {
      toaster.create({
        title: "Job Resumed",
        description: `Job "${job.name}" has been resumed.`,
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["scheduler-jobs"] })
    },
    onError: () => {
      toaster.create({
        title: "Failed to Resume Job",
        description: "An error occurred while resuming the job.",
        type: "error",
      })
    },
  })

  const isPaused = job.next_run_time === null

  return (
    <Flex gap={2}>
      <Button
        size="sm"
        variant="outline"
        onClick={() => runJobMutation.mutate(job.id)}
        loading={runJobMutation.isPending}
      >
        <FiPlay />
        Run Now
      </Button>
      {isPaused ? (
        <Button
          size="sm"
          colorPalette="green"
          onClick={() => resumeJobMutation.mutate(job.id)}
          loading={resumeJobMutation.isPending}
        >
          <FiPlayCircle />
          Resume
        </Button>
      ) : (
        <Button
          size="sm"
          colorPalette="orange"
          onClick={() => pauseJobMutation.mutate(job.id)}
          loading={pauseJobMutation.isPending}
        >
          <FiPause />
          Pause
        </Button>
      )}
    </Flex>
  )
}

function SchedulerJobsTable() {
  const { data, isLoading } = useQuery(getSchedulerJobsQueryOptions())

  if (isLoading) {
    return <PendingSchedulerJobs />
  }

  const jobs = data?.data ?? []

  if (jobs.length === 0) {
    return (
      <Box py={8} textAlign="center">
        <Text color="gray.600" _dark={{ color: "gray.400" }}>
          No scheduled jobs found.
        </Text>
      </Box>
    )
  }

  return (
    <TableContainer>
      <Table.Root size={{ base: "sm", md: "md" }}>
        <Table.Header>
          <Table.Row>
            <Table.ColumnHeader>Job Name</Table.ColumnHeader>
            <Table.ColumnHeader>Status</Table.ColumnHeader>
            <Table.ColumnHeader>Trigger</Table.ColumnHeader>
            <Table.ColumnHeader>Next Run Time</Table.ColumnHeader>
            <Table.ColumnHeader>Actions</Table.ColumnHeader>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {jobs.map((job) => (
            <Table.Row key={job.id}>
              <Table.Cell fontWeight="medium">{job.name}</Table.Cell>
              <Table.Cell>
                {job.next_run_time === null ? (
                  <Badge bg="alert" color="gray.950">
                    Paused
                  </Badge>
                ) : (
                  <Badge bg="success.bg" color="white">
                    Active
                  </Badge>
                )}
              </Table.Cell>
              <Table.Cell>
                <Text fontSize="sm" color="gray.600">
                  {job.trigger}
                </Text>
              </Table.Cell>
              <Table.Cell>
                {job.next_run_time ? (
                  <Text fontSize="sm">
                    {new Date(job.next_run_time).toLocaleString()}
                  </Text>
                ) : (
                  <Text fontSize="sm" color="gray.500">
                    -
                  </Text>
                )}
              </Table.Cell>
              <Table.Cell>
                <JobActionButtons job={job} />
              </Table.Cell>
            </Table.Row>
          ))}
        </Table.Body>
      </Table.Root>
    </TableContainer>
  )
}

export default function AdminScheduler() {
  return (
    <>
      <Text color="gray.600" mb={6}>
        Manage background jobs and scheduled tasks. You can manually trigger
        jobs, pause, or resume them as needed.
      </Text>
      <SchedulerJobsTable />
    </>
  )
}
