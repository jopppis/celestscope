import { Box, Card, Heading } from "@chakra-ui/react"
import { useNavigate } from "@tanstack/react-router"
import { useCallback, useMemo, useState } from "react"
import type { ScenePublic, ScenePublicWithRelations_Output } from "@/client"
import InfoPanel from "@/components/Map/InfoPanel"
import type { SelectedFeatures } from "@/components/Map/MapLayers"
import MapView from "@/components/Map/MapView"
import { useMap } from "@/hooks/useMap"
import { pushToNavStack } from "@/utils"
import {
  calculateBoundsFromGeometries,
  calculateBoundsFromWKT,
} from "@/utils/mapUtils"

interface SceneMapProps {
  scene: ScenePublic | ScenePublicWithRelations_Output
}

const SceneMap = ({ scene }: SceneMapProps) => {
  const navigate = useNavigate()
  const { setMapInstance, fitBounds } = useMap()
  const [selectedFeatures, setSelectedFeatures] = useState<SelectedFeatures>({
    aois: [],
    scenes: [],
  })

  const isSceneWithRelations = (
    s: ScenePublic | ScenePublicWithRelations_Output
  ): s is ScenePublicWithRelations_Output => {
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
        images: sceneWithRelations?.images || [],
        monitoring_aoi: sceneWithRelations?.monitoring_aoi || null,
      } as ScenePublicWithRelations_Output,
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

  const handleFeaturesSelected = useCallback((features: SelectedFeatures) => {
    setSelectedFeatures(features)
  }, [])

  const handleCloseInfoPanel = useCallback(() => {
    setSelectedFeatures({ aois: [], scenes: [] })
  }, [])

  const handleAOIClick = useCallback(
    (monitoringId: string) => {
      pushToNavStack()
      navigate({
        to: "/dashboard/monitorings/$id",
        params: { id: monitoringId },
        search: { tab: "overview" },
      })
    },
    [navigate]
  )

  const handleZoomToAOI = useCallback(
    (geometry: string) => {
      const bounds = calculateBoundsFromWKT(geometry)
      if (bounds) {
        fitBounds(bounds, { padding: 100 })
      }
    },
    [fitBounds]
  )

  if (!scene.geometry && !sceneWithRelations?.monitoring_aoi) {
    return null
  }

  return (
    <Box>
      <Heading as="h2" size="md" mb={4}>
        Map View
      </Heading>
      <Card.Root>
        <Card.Body p={0} overflow="hidden">
          <Box position="relative" height="500px">
            <MapView
              height="500px"
              aois={aois}
              scenes={scenes}
              initialBounds={initialBounds || undefined}
              showScenesLayer={true}
              onMapLoad={setMapInstance}
              onFeaturesSelected={handleFeaturesSelected}
              satelliteImagerySceneId={scene.id}
            />
            <InfoPanel
              aois={selectedFeatures.aois}
              scenes={selectedFeatures.scenes}
              onAOIClick={handleAOIClick}
              onZoomToAOI={handleZoomToAOI}
              onClose={handleCloseInfoPanel}
            />
          </Box>
        </Card.Body>
      </Card.Root>
    </Box>
  )
}

export default SceneMap
