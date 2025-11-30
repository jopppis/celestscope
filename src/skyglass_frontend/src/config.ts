/**
 * Auto-detect dashboard URL based on current hostname
 * - localhost / IP addresses → same origin (development)
 * - dash.example.com → dash.example.com (already on dashboard)
 * - example.com → dash.example.com (redirect to dashboard)
 */
const getDashboardOrigin = (): string => {
  const { hostname, protocol, port } = window.location

  // Development: localhost or IP address
  if (hostname === "localhost" || /^\d+\.\d+\.\d+\.\d+$/.test(hostname)) {
    return window.location.origin
  }

  // Already on dashboard subdomain
  if (hostname.startsWith("dash.")) {
    return window.location.origin
  }

  // Production: add dash. subdomain
  const dashboardHost = `dash.${hostname}`
  const portSuffix = port ? `:${port}` : ""
  return `${protocol}//${dashboardHost}${portSuffix}`
}

export const config = {
  apiUrl: import.meta.env.VITE_API_URL || "http://localhost:8000",
  dashboardUrl: getDashboardOrigin(),
}

export const getDashboardUrl = (path = "/") => {
  const { dashboardUrl } = config
  if (dashboardUrl === window.location.origin) {
    return path
  }
  return `${dashboardUrl}${path}`
}

export const isOnDashboard = (): boolean => {
  return config.dashboardUrl === window.location.origin
}
