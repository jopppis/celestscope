import {
  MutationCache,
  QueryCache,
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query"
import { createRouter, RouterProvider } from "@tanstack/react-router"
import React, { StrictMode } from "react"
import ReactDOM from "react-dom/client"
import { ApiError, OpenAPI } from "./client"
import { CustomProvider } from "./components/ui/provider"
import { routeTree } from "./routeTree.gen"

// Defer service worker registration to after page load (not critical for first paint)
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    import("./registerSW")
  })
}

if (import.meta.env.DEV) {
  import("@axe-core/react").then((axe) => {
    axe.default(React, ReactDOM, 1000)
  })
}

import { jwtDecode } from "jwt-decode"

// Singleton promise to prevent multiple refresh requests
let refreshPromise: Promise<string> | null = null

OpenAPI.BASE = import.meta.env.VITE_API_URL || "http://localhost:8000"
OpenAPI.TOKEN = async () => {
  const accessToken = localStorage.getItem("access_token")
  const refreshToken = localStorage.getItem("refresh_token")

  if (!accessToken) return ""

  try {
    const decoded = jwtDecode<{ exp: number }>(accessToken)
    const now = Date.now() / 1000
    // Refresh 5 minutes before expiration
    if (decoded.exp - now < 300 && refreshToken) {
      if (refreshPromise) {
        return await refreshPromise
      }

      refreshPromise = (async () => {
        try {
          // Use native fetch to avoid infinite loop with OpenAPI client
          const response = await fetch(
            `${OpenAPI.BASE}/api/v1/login/refresh-token`,
            {
              method: "POST",
              headers: {
                "Content-Type": "application/json",
              },
              body: JSON.stringify({ refresh_token: refreshToken }),
            }
          )

          if (response.ok) {
            const data = await response.json()
            localStorage.setItem("access_token", data.access_token)
            if (data.refresh_token) {
              localStorage.setItem("refresh_token", data.refresh_token)
            }
            return data.access_token
          } else {
            // Refresh failed (expired/revoked), clear everything
            localStorage.removeItem("access_token")
            localStorage.removeItem("refresh_token")
            window.location.href = "/login"
            return ""
          }
        } catch {
          return ""
        } finally {
          refreshPromise = null
        }
      })()

      return await refreshPromise
    }
  } catch {
    // Token invalid
    return ""
  }

  return accessToken
}

const handleApiError = (error: Error) => {
  if (error instanceof ApiError && [401, 403].includes(error.status)) {
    const detail = (error.body as { detail?: string })?.detail
    if (detail === "Email not verified") {
      return
    }
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    window.location.href = "/login"
  }
}
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60,
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: false,
    },
  },
  queryCache: new QueryCache({
    onError: handleApiError,
  }),
  mutationCache: new MutationCache({
    onError: handleApiError,
  }),
})

const router = createRouter({ routeTree })
declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router
  }
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <CustomProvider>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </CustomProvider>
  </StrictMode>
)
