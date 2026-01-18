import { useCallback, useEffect, useState } from "react"
import { NotificationsService } from "@/client"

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
      if (Notification.permission === "denied") {
        throw new Error(
          "Notification permission was denied. Please enable it in browser settings."
        )
      }

      const registration = await navigator.serviceWorker.ready

      const config = await NotificationsService.getPushConfig()
      if (!config.publicKey) {
        throw new Error("No public key available")
      }

      const convertedVapidKey = urlBase64ToUint8Array(config.publicKey)

      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: convertedVapidKey as any,
      })

      const subJson = subscription.toJSON()
      if (!subJson.endpoint || !subJson.keys?.p256dh || !subJson.keys?.auth) {
        await subscription.unsubscribe()
        throw new Error("Invalid subscription data")
      }

      try {
        await NotificationsService.subscribePush({
          requestBody: {
            endpoint: subJson.endpoint,
            p256dh: subJson.keys.p256dh,
            auth: subJson.keys.auth,
            user_agent: navigator.userAgent,
          },
        })
      } catch {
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
        await subscription.unsubscribe()

        try {
          await NotificationsService.unsubscribePush({
            endpoint: subscription.endpoint,
          })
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
