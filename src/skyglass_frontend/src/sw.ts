/// <reference lib="webworker" />
import { clientsClaim } from "workbox-core"
import { ExpirationPlugin } from "workbox-expiration"
import {
  cleanupOutdatedCaches,
  createHandlerBoundToURL,
  precacheAndRoute,
} from "workbox-precaching"
import { NavigationRoute, registerRoute } from "workbox-routing"
import { CacheFirst, NetworkFirst } from "workbox-strategies"

declare const self: ServiceWorkerGlobalScope & {
  __WB_MANIFEST: any[]
}

cleanupOutdatedCaches()
precacheAndRoute(self.__WB_MANIFEST)
self.skipWaiting()
clientsClaim()

// SPA navigation fallback - only in production (dev mode doesn't have precached index.html)
if (import.meta.env.PROD) {
  const navigationHandler = createHandlerBoundToURL("/index.html")
  const navigationRoute = new NavigationRoute(navigationHandler)
  registerRoute(navigationRoute)
}

// Get API base URL based on environment
function getApiBaseUrl(): string {
  const hostname = self.location.hostname

  // Local development
  if (hostname === "localhost" || hostname === "127.0.0.1") {
    return "/api/v1"
  }

  // Production/staging: app is at [env.]example.com, API is at api.[env.]example.com
  return `https://api.${hostname}`
}

// Cache API requests
// Matches: localhost/api/v1/*, api.example.com/*, api.staging.example.com/*
registerRoute(
  ({ url }) => {
    // Local development
    if (url.pathname.startsWith("/api/v1")) return true
    // Production/staging subdomains (api.example.com, api.staging.example.com, etc.)
    if (url.hostname.match(/^api\./)) return true
    return false
  },
  new NetworkFirst({
    cacheName: "api-cache",
    plugins: [
      new ExpirationPlugin({
        maxEntries: 100,
        maxAgeSeconds: 60 * 60,
      }),
    ],
  })
)

// Cache Images
registerRoute(
  /\.(?:png|jpg|jpeg|svg|gif|webp)$/,
  new CacheFirst({
    cacheName: "images-cache",
    plugins: [
      new ExpirationPlugin({
        maxEntries: 100,
        maxAgeSeconds: 60 * 60 * 24 * 30, // 30 Days
      }),
    ],
  })
)

// Push Notification Event
self.addEventListener("push", (event) => {
  if (!event.data) return

  try {
    const data = event.data.json()
    const title = data.title || "Skyglass Alert"
    const options: NotificationOptions & { image?: string } = {
      body: data.body || "New update available",
      icon: data.icon || "/pwa-192x192.png",
      image: data.image,
      badge: "/pwa-192x192.png",
      data: data.data || {},
    }

    event.waitUntil(self.registration.showNotification(title, options))
  } catch (err) {
    console.error("Error processing push event:", err)
  }
})

// Notification Click Event
self.addEventListener("notificationclick", (event) => {
  event.notification.close()

  const url = event.notification.data?.url

  event.waitUntil(
    self.clients.matchAll({ type: "window" }).then((windowClients) => {
      if (url) {
        // Check if there is already a window/tab open with the same origin
        for (const client of windowClients) {
          if (
            new URL(client.url).origin ===
              new URL(url, self.location.origin).origin &&
            "focus" in client
          ) {
            return client.focus().then((c) => c.navigate(url))
          }
        }
        // If not, open a new window
        if (self.clients.openWindow) {
          return self.clients.openWindow(url)
        }
      } else {
        // No URL provided, focus existing window or open root
        for (const client of windowClients) {
          if ("focus" in client) {
            return client.focus()
          }
        }
        if (self.clients.openWindow) {
          return self.clients.openWindow("/")
        }
      }
    })
  )
})

// Handle subscription changes (expiration, rotation, etc.)
self.addEventListener("pushsubscriptionchange", (event: Event) => {
  const pushEvent = event as PushSubscriptionChangeEvent

  pushEvent.waitUntil(
    self.registration.pushManager
      .subscribe(pushEvent.oldSubscription?.options)
      .then((newSubscription) => {
        return fetch(`${getApiBaseUrl()}/push/update-subscription`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            oldEndpoint: pushEvent.oldSubscription?.endpoint,
            newSubscription: newSubscription.toJSON(),
          }),
        })
      })
      .catch((err) => {
        console.error("Failed to resubscribe after subscription change:", err)
      })
  )
})
