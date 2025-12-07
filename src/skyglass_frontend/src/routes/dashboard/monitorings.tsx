import { Outlet, createFileRoute } from "@tanstack/react-router"

export const Route = createFileRoute("/dashboard/monitorings")({
  component: MonitoringsLayout,
})

function MonitoringsLayout() {
  return <Outlet />
}
