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
self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") {
    self.skipWaiting()
  }
})
clientsClaim()

// SPA navigation fallback - only in production (dev mode doesn't have precached index.html)
if (import.meta.env.PROD) {
  const navigationHandler = createHandlerBoundToURL("/index.html")
  const navigationRoute = new NavigationRoute(navigationHandler)
  registerRoute(navigationRoute)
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
    const title = data.title || "CelestScope Alert"
    const options: any = {
      body: data.body || "New update available",
      icon: data.icon || "/pwa-192x192.png",
      image: data.image,
      badge: "/pwa-192x192.png",
      data: data.data || {},
    }

    if (data.data?.notification_id) {
      if (!options.actions) options.actions = []
      options.actions.push({
        action: "mark_read",
        title: "Mark as Read",
      })
    }

    event.waitUntil(self.registration.showNotification(title, options))
  } catch (err) {
    console.error("Error processing push event:", err)
  }
})

// Notification Click Event
self.addEventListener("notificationclick", (event) => {
  event.notification.close()

  if (event.action === "mark_read") {
    const notificationId = event.notification.data?.notification_id
    if (notificationId) {
      // Mark as read in backend
      event.waitUntil(
        fetch(`/api/v1/notifications/${notificationId}/read`, {
          method: "PATCH",
        }).catch((err) => {
          console.error("Failed to mark notification as read:", err)
        })
      )
    }
    return
  }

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
