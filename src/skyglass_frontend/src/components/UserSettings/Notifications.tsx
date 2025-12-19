import {
  Box,
  Button,
  Container,
  Heading,
  Stack,
  Switch,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { FiSave } from "react-icons/fi"

import type { NotificationFrequency, UserPreferencesUpdate } from "@/client"
import { UsersService } from "@/client"
import { Radio, RadioGroup } from "@/components/ui/radio"
import { toaster } from "@/components/ui/toaster"
import useAuth from "@/hooks/useAuth"

const Notifications = () => {
  const { user: currentUser } = useAuth()
  const queryClient = useQueryClient()

  const [emailNotificationsEnabled, setEmailNotificationsEnabled] = useState(
    currentUser?.email_notifications_enabled ?? true
  )
  const [notificationFrequency, setNotificationFrequency] =
    useState<NotificationFrequency>(
      currentUser?.notification_frequency ?? "IMMEDIATE"
    )

  const mutation = useMutation({
    mutationFn: (data: UserPreferencesUpdate) =>
      UsersService.updateUserPreferences({ requestBody: data }),
    onSuccess: () => {
      toaster.create({
        title: "Preferences updated",
        description: "Your notification preferences have been saved.",
        type: "success",
      })
      queryClient.invalidateQueries({ queryKey: ["currentUser"] })
    },
    onError: (error: Error) => {
      toaster.create({
        title: "Error updating preferences",
        description: error.message || "An error occurred. Please try again.",
        type: "error",
      })
    },
  })

  const handleSave = () => {
    mutation.mutate({
      email_notifications_enabled: emailNotificationsEnabled,
      notification_frequency: notificationFrequency,
    })
  }

  const hasChanges =
    emailNotificationsEnabled !== currentUser?.email_notifications_enabled ||
    notificationFrequency !== currentUser?.notification_frequency

  return (
    <Container maxW="full">
      <Heading as="h2" size="sm" py={4}>
        Notification Preferences
      </Heading>

      <VStack align="stretch" gap={6}>
        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Email Notifications
          </Heading>
          <Text
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mb={3}
          >
            Receive email notifications when alerts are triggered for your
            monitorings
          </Text>
          <Switch.Root
            checked={emailNotificationsEnabled}
            onCheckedChange={(details) =>
              setEmailNotificationsEnabled(details.checked)
            }
            colorPalette="teal"
          >
            <Switch.HiddenInput />
            <Switch.Control>
              <Switch.Thumb />
            </Switch.Control>
            <Switch.Label>Enable email notifications</Switch.Label>
          </Switch.Root>
        </Box>

        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Notification Frequency
          </Heading>
          <Text
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mb={3}
          >
            Choose how often you want to receive email notifications
          </Text>
          <RadioGroup
            value={notificationFrequency}
            onValueChange={(e) =>
              e.value &&
              setNotificationFrequency(e.value as NotificationFrequency)
            }
            colorPalette="teal"
            disabled={!emailNotificationsEnabled}
          >
            <Stack gap={3}>
              <Radio value="IMMEDIATE">
                <Box>
                  <Text fontWeight="medium">Immediate</Text>
                  <Text fontSize="sm" color="gray.500">
                    Receive an email as soon as an alert is triggered
                  </Text>
                </Box>
              </Radio>
              <Radio value="DAILY_DIGEST">
                <Box>
                  <Text fontWeight="medium">Daily Digest</Text>
                  <Text fontSize="sm" color="gray.500">
                    Receive a daily summary of all alerts
                  </Text>
                </Box>
              </Radio>
              <Radio value="WEEKLY_DIGEST">
                <Box>
                  <Text fontWeight="medium">Weekly Digest</Text>
                  <Text fontSize="sm" color="gray.500">
                    Receive a weekly summary of all alerts
                  </Text>
                </Box>
              </Radio>
            </Stack>
          </RadioGroup>
        </Box>

        <Box>
          <Button
            variant={"accent" as any}
            onClick={handleSave}
            disabled={!hasChanges || mutation.isPending}
            loading={mutation.isPending}
          >
            <FiSave />
            Save Preferences
          </Button>
        </Box>
      </VStack>
    </Container>
  )
}

export default Notifications
