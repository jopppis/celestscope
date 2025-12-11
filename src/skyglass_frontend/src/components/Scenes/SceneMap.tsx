import type { ScenePublic, ScenePublicWithRelations } from "@/client"
import MapView from "@/components/Map/MapView"
import { calculateBoundsFromGeometries } from "@/utils/mapUtils"
import { Box, Card, Heading } from "@chakra-ui/react"
import { useMemo } from "react"

interface SceneMapProps {
  scene: ScenePublic | ScenePublicWithRelations
}

const SceneMap = ({ scene }: SceneMapProps) => {
  const isSceneWithRelations = (
    s: ScenePublic | ScenePublicWithRelations
  ): s is ScenePublicWithRelations => {
    return "monitoring_aoi" in s
  }

  const sceneWithRelations = isSceneWithRelations(scene) ? scene : null

  const aois = useMemo(() => {
    if (!sceneWithRelations?.monitoring_aoi) return []

    return [
      {
        id: sceneWithRelations.monitoring_aoi.id,
        monitoringId: sceneWithRelations.monitoring_aoi.monitoring_id,
        monitoringName: "Monitoring",
        monitoringType: "change_detection" as const,
        active: true,
        geometry: sceneWithRelations.monitoring_aoi.geometry,
        createdAt: sceneWithRelations.monitoring_aoi.created_at,
        name: sceneWithRelations.monitoring_aoi.name,
      },
    ]
  }, [sceneWithRelations])

  const scenes = useMemo(() => {
    if (!scene.geometry) return []

    return [
      {
        ...scene,
        interpretation: sceneWithRelations?.interpretation || null,
        image: sceneWithRelations?.image || null,
        monitoring_aoi: sceneWithRelations?.monitoring_aoi || null,
      } as ScenePublicWithRelations,
    ]
  }, [scene, sceneWithRelations])

  const initialBounds = useMemo(() => {
    const geometries: string[] = []
    if (sceneWithRelations?.monitoring_aoi?.geometry) {
      geometries.push(sceneWithRelations.monitoring_aoi.geometry)
    }
    if (scene.geometry) {
      geometries.push(scene.geometry)
    }
    return calculateBoundsFromGeometries(
      geometries.map((g) => ({ geometry: g }))
    )
  }, [scene.geometry, sceneWithRelations?.monitoring_aoi?.geometry])

  if (!scene.geometry && !sceneWithRelations?.monitoring_aoi) {
    return null
  }

  return (
    <Box>
      <Heading size="md" mb={4}>
        Map View
      </Heading>
      <Card.Root>
        <Card.Body>
          <MapView
            height="500px"
            aois={aois}
            scenes={scenes}
            initialBounds={initialBounds || undefined}
            showScenesLayer={true}
          />
        </Card.Body>
      </Card.Root>
    </Box>
  )
}

export default SceneMap
