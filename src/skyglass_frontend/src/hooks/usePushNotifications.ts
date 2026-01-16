import { useCallback, useEffect, useState } from "react"
import { config } from "@/config"

const VAPID_PUBLIC_KEY_URL = `${config.apiUrl}/api/v1/notifications/push/config`
const PUSH_SUBSCRIPTION_URL = `${config.apiUrl}/api/v1/notifications/push/subscribe`

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/")
  const rawData = window.atob(base64)
  const outputArray = new Uint8Array(rawData.length)
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i)
  }
  return outputArray
}

function getAuthHeader(): Record<string, string> {
  const token = localStorage.getItem("access_token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

export function usePushNotifications() {
  const [isSupported, setIsSupported] = useState(false)
  const [isSubscribed, setIsSubscribed] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [permission, setPermission] =
    useState<NotificationPermission>("default")

  const checkSubscription = useCallback(async () => {
    try {
      const registration = await navigator.serviceWorker.ready
      const subscription = await registration.pushManager.getSubscription()
      setIsSubscribed(!!subscription)
      setPermission(Notification.permission)
    } catch (err) {
      console.error("Error checking subscription", err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if ("serviceWorker" in navigator && "PushManager" in window) {
      setIsSupported(true)
      setPermission(Notification.permission)
      checkSubscription()
    } else {
      setLoading(false)
    }
  }, [checkSubscription])

  const requestPermission = useCallback(async () => {
    const result = await Notification.requestPermission()
    setPermission(result)
    return result
  }, [])

  const subscribe = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      // Check if permission was denied
      if (Notification.permission === "denied") {
        throw new Error(
          "Notification permission was denied. Please enable it in browser settings."
        )
      }

      const registration = await navigator.serviceWorker.ready

      // Get VAPID key
      const response = await fetch(VAPID_PUBLIC_KEY_URL, {
        headers: getAuthHeader(),
      })
      if (!response.ok) throw new Error("Failed to get push configuration")

      const config = await response.json()
      if (!config.publicKey) {
        throw new Error("No public key available")
      }

      const convertedVapidKey = urlBase64ToUint8Array(config.publicKey)

      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: convertedVapidKey as any,
      })

      // Send to backend
      const subJson = subscription.toJSON()
      const subResponse = await fetch(PUSH_SUBSCRIPTION_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...getAuthHeader(),
        },
        body: JSON.stringify({
          endpoint: subJson.endpoint,
          p256dh: subJson.keys?.p256dh,
          auth: subJson.keys?.auth,
          user_agent: navigator.userAgent,
        }),
      })

      if (!subResponse.ok) {
        // Cleanup: unsubscribe locally since server doesn't know about it
        await subscription.unsubscribe()
        throw new Error("Failed to register subscription on server")
      }

      setIsSubscribed(true)
      setPermission(Notification.permission)
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to subscribe"
      setError(message)
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [])

  const unsubscribe = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const registration = await navigator.serviceWorker.ready
      const subscription = await registration.pushManager.getSubscription()

      if (subscription) {
        // Unsubscribe locally first
        await subscription.unsubscribe()

        // Notify backend
        try {
          await fetch(
            `${PUSH_SUBSCRIPTION_URL}?endpoint=${encodeURIComponent(subscription.endpoint)}`,
            {
              method: "DELETE",
              headers: getAuthHeader(),
            }
          )
        } catch (e) {
          console.error("Failed to notify backend of unsubscribe", e)
        }
      }

      setIsSubscribed(false)
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to unsubscribe"
      setError(message)
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [])

  return {
    isSupported,
    isSubscribed,
    loading,
    error,
    permission,
    requestPermission,
    subscribe,
    unsubscribe,
  }
}
