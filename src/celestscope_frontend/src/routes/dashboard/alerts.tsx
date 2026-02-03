import { createFileRoute, Outlet } from "@tanstack/react-router"

export const Route = createFileRoute("/dashboard/alerts")({
  component: AlertsLayout,
})

function AlertsLayout() {
  return <Outlet />
}
