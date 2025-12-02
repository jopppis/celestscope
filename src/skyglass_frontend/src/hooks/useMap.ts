import type maplibregl from "maplibre-gl"
import type { LngLatBoundsLike, LngLatLike } from "maplibre-gl"
import { useCallback, useRef, useState } from "react"

interface MapState {
  zoom: number
  center: [number, number]
  bounds: maplibregl.LngLatBounds | null
}

interface UseMapReturn {
  mapRef: React.MutableRefObject<maplibregl.Map | null>
  mapInstance: maplibregl.Map | null
  mapState: MapState
  setMapInstance: (map: maplibregl.Map) => void
  flyTo: (center: LngLatLike, zoom?: number) => void
  fitBounds: (
    bounds: LngLatBoundsLike,
    options?: maplibregl.FitBoundsOptions
  ) => void
  addLayer: (layer: maplibregl.LayerSpecification) => void
  removeLayer: (layerId: string) => void
  addSource: (sourceId: string, source: maplibregl.SourceSpecification) => void
  removeSource: (sourceId: string) => void
  hasLayer: (layerId: string) => boolean
  hasSource: (sourceId: string) => boolean
}

export const useMap = (): UseMapReturn => {
  const mapRef = useRef<maplibregl.Map | null>(null)
  const [mapInstance, setMapInstance] = useState<maplibregl.Map | null>(null)
  const [mapState, setMapState] = useState<MapState>({
    zoom: 2,
    center: [0, 20],
    bounds: null,
  })

  const handleSetMapInstance = useCallback((map: maplibregl.Map) => {
    mapRef.current = map
    setMapInstance(map)

    const updateMapState = () => {
      setMapState({
        zoom: map.getZoom(),
        center: map.getCenter().toArray() as [number, number],
        bounds: map.getBounds(),
      })
    }

    map.on("move", updateMapState)
    map.on("zoom", updateMapState)

    updateMapState()
  }, [])

  const flyTo = useCallback((center: LngLatLike, zoom?: number) => {
    if (!mapRef.current) return
    mapRef.current.flyTo({
      center,
      zoom: zoom ?? mapRef.current.getZoom(),
      essential: true,
    })
  }, [])

  const fitBounds = useCallback(
    (bounds: LngLatBoundsLike, options?: maplibregl.FitBoundsOptions) => {
      if (!mapRef.current) return
      mapRef.current.fitBounds(bounds, {
        padding: 50,
        ...options,
      })
    },
    []
  )

  const addLayer = useCallback((layer: maplibregl.LayerSpecification) => {
    if (!mapRef.current) return
    if (!mapRef.current.getLayer(layer.id)) {
      mapRef.current.addLayer(layer)
    }
  }, [])

  const removeLayer = useCallback((layerId: string) => {
    if (!mapRef.current) return
    if (mapRef.current.getLayer(layerId)) {
      mapRef.current.removeLayer(layerId)
    }
  }, [])

  const addSource = useCallback(
    (sourceId: string, source: maplibregl.SourceSpecification) => {
      if (!mapRef.current) return
      if (!mapRef.current.getSource(sourceId)) {
        mapRef.current.addSource(sourceId, source)
      }
    },
    []
  )

  const removeSource = useCallback((sourceId: string) => {
    if (!mapRef.current) return
    if (mapRef.current.getSource(sourceId)) {
      mapRef.current.removeSource(sourceId)
    }
  }, [])

  const hasLayer = useCallback((layerId: string): boolean => {
    if (!mapRef.current) return false
    return !!mapRef.current.getLayer(layerId)
  }, [])

  const hasSource = useCallback((sourceId: string): boolean => {
    if (!mapRef.current) return false
    return !!mapRef.current.getSource(sourceId)
  }, [])

  return {
    mapRef,
    mapInstance,
    mapState,
    setMapInstance: handleSetMapInstance,
    flyTo,
    fitBounds,
    addLayer,
    removeLayer,
    addSource,
    removeSource,
    hasLayer,
    hasSource,
  }
}
