import { createFileRoute } from "@tanstack/react-router"
import { z } from "zod"

const mapSearchSchema = z.object({
  createMonitoring: z.boolean().optional(),
  zoom: z.number().optional(),
  lat: z.number().optional(),
  lng: z.number().optional(),
  layer: z.enum(["osm", "aerial", "sentinel2"]).optional(),
})

export const Route = createFileRoute("/dashboard/map")({
  validateSearch: (search) => mapSearchSchema.parse(search),
})
