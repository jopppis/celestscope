import { createFileRoute, Outlet } from "@tanstack/react-router"

export const Route = createFileRoute("/dashboard/scenes")({
  component: ScenesLayout,
})

function ScenesLayout() {
  return <Outlet />
}
