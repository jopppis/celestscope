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

import type {
  EmailNotificationFrequency,
  UserPreferencesUpdate,
} from "@/client"
import { UsersService } from "@/client"
import { Radio, RadioGroup } from "@/components/ui/radio"
import { toaster } from "@/components/ui/toaster"
import useAuth from "@/hooks/useAuth"
import { usePushNotifications } from "@/hooks/usePushNotifications"

// Detect iOS devices
const isIOS = () => {
  return (
    /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)
  )
}

const Notifications = () => {
  const { user: currentUser } = useAuth()
  const queryClient = useQueryClient()

  const [emailNotificationsEnabled, setEmailNotificationsEnabled] = useState(
    currentUser?.email_notifications_enabled ?? true
  )
  const [emailNotificationFrequency, setEmailNotificationFrequency] =
    useState<EmailNotificationFrequency>(
      currentUser?.email_notification_frequency ?? "IMMEDIATE"
    )
  const [pushNotificationsEnabled, setPushNotificationsEnabled] = useState(
    currentUser?.push_notifications_enabled ?? true
  )

  const {
    isSupported,
    isSubscribed,
    subscribe,
    unsubscribe,
    loading: pushLoading,
    error: pushError,
  } = usePushNotifications()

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
      email_notification_frequency: emailNotificationFrequency,
      push_notifications_enabled: pushNotificationsEnabled,
    })
  }

  const hasChanges =
    emailNotificationsEnabled !== currentUser?.email_notifications_enabled ||
    emailNotificationFrequency !== currentUser?.email_notification_frequency ||
    pushNotificationsEnabled !== currentUser?.push_notifications_enabled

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
            Push Notifications
          </Heading>
          <Text
            fontSize="sm"
            color="gray.600"
            _dark={{ color: "gray.400" }}
            mb={3}
          >
            Receive instant push notifications on your devices
          </Text>
          <Switch.Root
            checked={pushNotificationsEnabled}
            onCheckedChange={(details) =>
              setPushNotificationsEnabled(details.checked)
            }
            colorPalette="teal"
            mb={4}
          >
            <Switch.HiddenInput />
            <Switch.Control>
              <Switch.Thumb />
            </Switch.Control>
            <Switch.Label>Enable push notifications (Global)</Switch.Label>
          </Switch.Root>

          {isSupported ? (
            <Box
              pl={6}
              borderLeftWidth={2}
              borderColor="gray.100"
              _dark={{ borderColor: "gray.700" }}
            >
              <Text fontSize="sm" fontWeight="medium" mb={2}>
                This Browser/Device
              </Text>
              <VStack align="start" gap={2}>
                <Text fontSize="xs" color="gray.500">
                  Status: {isSubscribed ? "Subscribed ✅" : "Not Subscribed ❌"}
                </Text>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={isSubscribed ? unsubscribe : subscribe}
                  loading={pushLoading}
                >
                  {isSubscribed
                    ? "Unsubscribe this device"
                    : "Subscribe this device"}
                </Button>
                {pushError && (
                  <Text fontSize="xs" color="red.500">
                    {pushError}
                  </Text>
                )}
              </VStack>
            </Box>
          ) : (
            <Box>
              <Text fontSize="sm" color="orange.500">
                Push notifications are not supported directly in this browser
                context (or Service Worker missing).
              </Text>
              {isIOS() && (
                <Text fontSize="sm" color="gray.500" mt={2}>
                  <strong>iOS users:</strong> Push notifications require adding
                  this app to your home screen. In Safari, tap the Share button
                  and select "Add to Home Screen".
                </Text>
              )}
            </Box>
          )}
        </Box>

        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Email Notification Frequency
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
            value={emailNotificationFrequency}
            onValueChange={(e) =>
              e.value &&
              setEmailNotificationFrequency(
                e.value as EmailNotificationFrequency
              )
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
