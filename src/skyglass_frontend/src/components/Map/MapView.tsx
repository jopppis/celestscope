import { Box } from "@chakra-ui/react"
import { type StyleItem, StyleSwitcherControl } from "map-gl-style-switcher"
import "map-gl-style-switcher/dist/map-gl-style-switcher.css"
import maplibregl from "maplibre-gl"
import "maplibre-gl/dist/maplibre-gl.css"
import { useTheme } from "next-themes"
import { useEffect, useRef, useState } from "react"
import MapControls from "./MapControls"
import {
  type AOI,
  type SatelliteScene,
  updateAOILayer,
  updateScenesLayer,
} from "./MapLayers"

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
  /** Areas of Interest to display */
  aois?: AOI[]
  /** Satellite scenes to display */
  scenes?: SatelliteScene[]
}

const mapStyles: StyleItem[] = [
  {
    id: "osm",
    name: "OpenStreetMap",
    styleUrl: "osm",
    image: "https://jopppis.github.io/skyglass-pages/osm.jpg",
    description: "OpenStreetMap",
  },
  {
    id: "satellite",
    name: "Satellite",
    styleUrl: "satellite",
    image: "https://jopppis.github.io/skyglass-pages/world_imagery.jpeg",
    description: "Satellite and aerial imagery from Esri",
  },
]

const MapView = ({
  initialCenter = [0, 20],
  initialZoom = 2,
  height = "600px",
  onMapLoad,
  className,
  aois = [],
  scenes = [],
}: MapViewProps) => {
  const mapContainer = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const { resolvedTheme } = useTheme()
  const [showAOIs, setShowAOIs] = useState(true)
  const [showScenes, setShowScenes] = useState(true)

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

    const styleSwitcher = new StyleSwitcherControl({
      styles: mapStyles,
      theme: "auto",
      showLabels: true,
      showImages: true,
      activeStyleId: "street",
      onAfterStyleChange: (_from, to) => {
        if (map.current) {
          const style =
            to.id === "satellite"
              ? getSatelliteStyle()
              : getMapStyle(resolvedTheme)
          map.current.setStyle(style)
        }
      },
    })

    map.current.addControl(styleSwitcher, "top-left")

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

  useEffect(() => {
    if (!map.current) return

    const update = () => {
      updateAOILayer(map.current!, aois, showAOIs)
    }

    if (map.current.isStyleLoaded()) {
      update()
    } else {
      map.current.once("style.load", update)
    }
  }, [showAOIs, aois])

  useEffect(() => {
    if (!map.current) return

    const update = () => {
      updateScenesLayer(map.current!, scenes, showScenes)
    }

    if (map.current.isStyleLoaded()) {
      update()
    } else {
      map.current.once("style.load", update)
    }
  }, [showScenes, scenes])

  return (
    <Box position="relative" width="100%" height={height}>
      <Box
        ref={mapContainer}
        className={className}
        height="100%"
        width="100%"
        borderRadius="md"
        overflow="hidden"
      />
      <MapControls
        showAOIs={showAOIs}
        showScenes={showScenes}
        onToggleAOIs={setShowAOIs}
        onToggleScenes={setShowScenes}
      />
    </Box>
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

function getSatelliteStyle(): maplibregl.StyleSpecification {
  return {
    version: 8,
    sources: {
      satellite: {
        type: "raster",
        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],
        tileSize: 256,
        attribution:
          "Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community",
      },
    },
    layers: [
      {
        id: "satellite",
        type: "raster",
        source: "satellite",
      },
    ],
  }
}

export default MapView
