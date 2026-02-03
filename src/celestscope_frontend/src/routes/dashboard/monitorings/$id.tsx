import { createFileRoute } from "@tanstack/react-router"
import { z } from "zod"

const monitoringDetailSearchSchema = z.object({
  tab: z
    .enum(["overview", "aois", "scenes", "interpretations", "notifications"])
    .optional()
    .default("overview"),
  scenesSearch: z.string().optional(),
  scenesStatus: z.string().optional(),
  scenesAoi: z.string().optional(),
  scenesSatellite: z.string().optional(),
  scenesSortBy: z
    .enum(["acquisition_time", "cloud_cover", "data_coverage"])
    .optional(),
  scenesSortOrder: z.enum(["asc", "desc"]).optional(),
  notificationsStatus: z.string().optional(),
  notificationsReadStatus: z.string().optional(),
  notificationsSortBy: z.enum(["date", "sent"]).optional(),
  notificationsSortOrder: z.enum(["asc", "desc"]).optional(),
})

export const Route = createFileRoute("/dashboard/monitorings/$id")({
  validateSearch: (search) => monitoringDetailSearchSchema.parse(search),
})
