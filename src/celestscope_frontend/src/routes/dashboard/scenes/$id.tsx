import { createFileRoute } from "@tanstack/react-router"
import { z } from "zod"

const sceneDetailSearchSchema = z.object({})

export const Route = createFileRoute("/dashboard/scenes/$id")({
  validateSearch: (search) => sceneDetailSearchSchema.parse(search),
})
