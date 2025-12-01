import { Box } from "@chakra-ui/react"
import maplibregl from "maplibre-gl"
import "maplibre-gl/dist/maplibre-gl.css"
import { useTheme } from "next-themes"
import { useEffect, useRef } from "react"

interface MapViewProps {
  /** Initial center coordinates [longitude, latitude] */
  initialCenter?: [number, number]
  /** Initial zoom level */
  initialZoom?: number
  /** Height of the map container */
  height?: string
  /** Callback when map is loaded */
  onMapLoad?: (map: maplibregl.Map) => void
  /** Additional CSS classes */
  className?: string
}

const MapView = ({
  initialCenter = [0, 20],
  initialZoom = 2,
  height = "600px",
  onMapLoad,
  className,
}: MapViewProps) => {
  const mapContainer = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const { resolvedTheme } = useTheme()

  useEffect(() => {
    if (!mapContainer.current || map.current) return

    map.current = new maplibregl.Map({
      container: mapContainer.current,
      style: getMapStyle(resolvedTheme),
      center: initialCenter,
      zoom: initialZoom,
    })

    map.current.addControl(new maplibregl.NavigationControl(), "top-right")
    map.current.addControl(new maplibregl.FullscreenControl(), "top-right")
    map.current.addControl(
      new maplibregl.GeolocateControl({
        positionOptions: {
          enableHighAccuracy: true,
        },
        trackUserLocation: true,
      }),
      "top-right"
    )

    map.current.on("load", () => {
      if (map.current && onMapLoad) {
        onMapLoad(map.current)
      }
    })

    return () => {
      map.current?.remove()
      map.current = null
    }
  }, [])

  useEffect(() => {
    if (map.current && resolvedTheme) {
      map.current.setStyle(getMapStyle(resolvedTheme))
    }
  }, [resolvedTheme])

  return (
    <Box
      ref={mapContainer}
      className={className}
      height={height}
      width="100%"
      borderRadius="md"
      overflow="hidden"
    />
  )
}

function getMapStyle(theme: string | undefined): maplibregl.StyleSpecification {
  const isDark = theme === "dark"

  return {
    version: 8,
    sources: {
      osm: {
        type: "raster",
        tiles: [
          "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png",
          "https://b.tile.openstreetmap.org/{z}/{x}/{y}.png",
          "https://c.tile.openstreetmap.org/{z}/{x}/{y}.png",
        ],
        tileSize: 256,
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      },
    },
    layers: [
      {
        id: "osm",
        type: "raster",
        source: "osm",
        paint: isDark
          ? {
              "raster-brightness-min": 0.2,
              "raster-brightness-max": 0.5,
              "raster-contrast": 0.2,
              "raster-saturation": -0.5,
            }
          : {},
      },
    ],
  }
}

export default MapView
