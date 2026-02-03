import { Box, Input, Spinner, Text } from "@chakra-ui/react"
import { bbox, centroid } from "@turf/turf"
import type { Feature, Polygon } from "geojson"
import { useCallback, useEffect, useRef, useState } from "react"
import { FiLayers, FiMapPin, FiNavigation, FiSearch, FiX } from "react-icons/fi"
import { parse as wktToGeoJSON } from "wellknown"
import { type GeocodingResult, GeocodingService } from "@/client"
import { isLikelyCoordinate, parseCoordinates } from "@/utils/coordinateParser"
import type { AOI } from "./MapLayers"

interface SearchResult {
  id: string
  name: string
  description: string
  lat: number
  lng: number
  type: string
  bounds?: [number, number, number, number] // [minX, minY, maxX, maxY]
}

interface MapSearchProps {
  onLocationSelect: (
    lat: number,
    lng: number,
    zoom?: number,
    bounds?: [number, number, number, number]
  ) => void
  aois?: AOI[]
}

async function searchPlaces(query: string): Promise<GeocodingResult[]> {
  const response = await GeocodingService.searchPlaces({ q: query })
  return response as GeocodingResult[]
}

function formatPlaceName(result: GeocodingResult): {
  name: string
  description: string
} {
  const displayName = result.display_name ?? ""
  const parts = displayName.split(", ")
  const name = parts[0] || "Unknown"
  const description = parts.slice(1, 3).join(", ")
  return { name, description }
}

function getZoomForType(type: string): number {
  const zoomLevels: Record<string, number> = {
    country: 5,
    state: 7,
    county: 9,
    administrative: 10,
    city: 11,
    town: 12,
    village: 13,
    suburb: 14,
    neighbourhood: 15,
    road: 16,
    building: 18,
    house: 18,
    aoi: 11, // Fallback if limits are not used
  }
  return zoomLevels[type] || 14
}

const MapSearch = ({ onLocationSelect, aois = [] }: MapSearchProps) => {
  const [query, setQuery] = useState("")
  const [results, setResults] = useState<SearchResult[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [isFocused, setIsFocused] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(-1)
  const [hasSearched, setHasSearched] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)

  const executeSearch = useCallback(
    async (searchQuery: string) => {
      const trimmed = searchQuery.trim()
      if (!trimmed) {
        setResults([])
        setHasSearched(false)
        return
      }

      // Check for coordinates first (no API call needed)
      const coordResult = parseCoordinates(trimmed)
      if (coordResult) {
        setResults([
          {
            id: "coord",
            name: coordResult.formatted,
            description: "Coordinates",
            lat: coordResult.lat,
            lng: coordResult.lng,
            type: "coordinate",
          },
        ])
        setHasSearched(true)
        setIsLoading(false)
        return
      }

      // Search AOIs (local)
      const normalizedQuery = trimmed.toLowerCase()
      const aoiResults: SearchResult[] = aois
        .filter(
          (aoi) =>
            aoi.name.toLowerCase().includes(normalizedQuery) ||
            aoi.monitoringName.toLowerCase().includes(normalizedQuery)
        )
        .map((aoi) => {
          try {
            const geometry = wktToGeoJSON(aoi.geometry)
            if (!geometry) return null

            const feature = {
              type: "Feature",
              geometry,
              properties: {},
            } as Feature<Polygon>
            const center = centroid(feature)
            const aoiBounds = bbox(feature) as [number, number, number, number]

            return {
              id: aoi.id,
              name: aoi.name,
              description: aoi.monitoringName, // Show monitoring name as description
              lat: center.geometry.coordinates[1],
              lng: center.geometry.coordinates[0],
              type: "aoi",
              bounds: aoiBounds,
            } as SearchResult
          } catch (_e) {
            return null
          }
        })
        .filter((r): r is SearchResult => r !== null)
        .slice(0, 5) // Limit local results

      // Search for places (backend)
      setIsLoading(true)
      setHasSearched(true)

      // Set immediate local results while waiting for backend
      if (aoiResults.length > 0) {
        setResults(aoiResults)
      }

      try {
        const geocodingResults = await searchPlaces(trimmed)
        const placeResults: SearchResult[] = geocodingResults.map((result) => {
          const { name, description } = formatPlaceName(result)
          return {
            id: String(result.place_id ?? "unknown"),
            name,
            description,
            lat: Number.parseFloat(result.lat),
            lng: Number.parseFloat(result.lon),
            type: (result.type as any) || "place",
          }
        })

        // Combine results: Coordinates (handled above) > AOIs > Places
        setResults([...aoiResults, ...placeResults])
      } catch (error) {
        console.error("Search failed:", error)
        // Keep AOI results if any
        if (aoiResults.length === 0) {
          setResults([])
        }
      } finally {
        setIsLoading(false)
      }
    },
    [aois]
  )

  const handleSelect = useCallback(
    (result: SearchResult) => {
      const zoom =
        result.type === "coordinate" ? 14 : getZoomForType(result.type)

      // Pass bounds if we had them
      onLocationSelect(result.lat, result.lng, zoom, result.bounds)

      setQuery("")
      setResults([])
      setIsFocused(false)
      setHasSearched(false)
      inputRef.current?.blur()
    },
    [onLocationSelect]
  )

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "ArrowDown") {
        e.preventDefault()
        setSelectedIndex((prev) => Math.min(prev + 1, results.length - 1))
      } else if (e.key === "ArrowUp") {
        e.preventDefault()
        setSelectedIndex((prev) => Math.max(prev - 1, -1))
      } else if (e.key === "Enter") {
        e.preventDefault()
        if (selectedIndex >= 0 && results[selectedIndex]) {
          handleSelect(results[selectedIndex])
        } else {
          // Execute search on Enter (not auto-complete)
          executeSearch(query)
        }
      } else if (e.key === "Escape") {
        setQuery("")
        setResults([])
        setIsFocused(false)
        setHasSearched(false)
        inputRef.current?.blur()
      }
    },
    [results, selectedIndex, handleSelect, executeSearch, query]
  )

  const handleClear = useCallback(() => {
    setQuery("")
    setResults([])
    setHasSearched(false)
    inputRef.current?.focus()
  }, [])

  const handleSearchClick = useCallback(() => {
    executeSearch(query)
  }, [executeSearch, query])

  // Reset selected index when results change
  useEffect(() => {
    setSelectedIndex(-1)
  }, [])

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsFocused(false)
        if (!query) {
          setIsExpanded(false)
        }
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [query])

  // Live coordinate parsing (no API call, just local parsing)
  useEffect(() => {
    const trimmed = query.trim()
    if (!trimmed) {
      if (hasSearched) {
        setResults([])
        setHasSearched(false)
      }
      return
    }

    // Only do live parsing for coordinates (no API calls)
    const coordResult = parseCoordinates(trimmed)
    if (coordResult) {
      setResults([
        {
          id: "coord",
          name: coordResult.formatted,
          description: "Coordinates",
          lat: coordResult.lat,
          lng: coordResult.lng,
          type: "coordinate",
        },
      ])
      setHasSearched(true)
    } else if (
      !isLikelyCoordinate(trimmed) &&
      hasSearched &&
      results.length > 0 &&
      results[0].type === "coordinate"
    ) {
      // Clear coordinate result when typing a place name
      // But don't clear if we have other results (like AOIs that might have been found)
      // This logic is a bit tricky, let's just let the debounce or enter key handle it mostly.
      // But if user is backspacing and it's no longer a coordinate, we should probably clear
      // if the ONLY result was a coordinate.
      if (results.length === 1 && results[0].type === "coordinate") {
        setResults([])
        setHasSearched(false)
      }
    }
  }, [query, hasSearched, results])

  const [isExpanded, setIsExpanded] = useState(false)
  const showResults = isFocused && (results.length > 0 || isLoading)
  const showNoResults =
    isFocused &&
    hasSearched &&
    !isLoading &&
    results.length === 0 &&
    query.trim().length > 0

  // Auto-expand if there's a query or results
  useEffect(() => {
    if (query || showResults || showNoResults) {
      setIsExpanded(true)
    }
  }, [query, showResults, showNoResults])

  const getIconForType = (type: string) => {
    switch (type) {
      case "coordinate":
        return <FiNavigation size={14} />
      case "aoi":
        return <FiLayers size={14} />
      default:
        return <FiMapPin size={14} />
    }
  }

  const getColorForType = (type: string) => {
    switch (type) {
      case "coordinate":
        return "accent"
      case "aoi":
        return "accent.text"
      default:
        return "secondary"
    }
  }

  const getBgForType = (type: string) => {
    switch (type) {
      case "coordinate":
        return "accent.muted"
      case "aoi":
        return "accent.subtle"
      default:
        return "secondary.subtle"
    }
  }

  return (
    <Box
      ref={containerRef}
      position="absolute"
      top="12px"
      left="12px"
      width={
        isExpanded || isFocused
          ? { base: "calc(100% - 80px)", md: "400px" }
          : "40px"
      }
      maxW="400px"
      zIndex="1001"
      onMouseEnter={() => setIsExpanded(true)}
      onMouseLeave={() => {
        if (!isFocused && !query) {
          setIsExpanded(false)
        }
      }}
      transition="width 0.2s ease"
    >
      <Box
        bg="surface.glass"
        backdropFilter="blur(12px)"
        borderRadius="xl"
        boxShadow={isFocused ? "0 8px 32px rgba(0, 212, 255, 0.15)" : "lg"}
        border="1px solid"
        borderColor={isFocused ? "accent" : "transparent"}
        overflow="hidden"
        transition="all 0.2s ease"
        _hover={{
          boxShadow: "0 8px 32px rgba(0, 212, 255, 0.1)",
        }}
      >
        <Box position="relative" width="100%">
          <Box
            position="absolute"
            left="0"
            top="0"
            height="40px"
            width="40px"
            display="flex"
            alignItems="center"
            justifyContent="center"
            zIndex={2}
            pointerEvents={isExpanded ? "none" : "auto"}
            onClick={() => {
              if (!isExpanded) {
                setIsExpanded(true)
                setTimeout(() => inputRef.current?.focus(), 100)
              }
            }}
          >
            <Box
              as="button"
              onClick={handleSearchClick}
              color="fg.muted"
              cursor="pointer"
              pointerEvents={isExpanded ? "auto" : "none"} // Only actionable when expanded for search click
              _hover={{ color: "accent" }}
              transition="color 0.15s"
              aria-label="Search"
              display="flex"
              alignItems="center"
              justifyContent="center"
              w="full"
              h="full"
            >
              <FiSearch size={18} />
            </Box>
          </Box>

          <Input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => {
              setIsFocused(true)
              setIsExpanded(true)
            }}
            onKeyDown={handleKeyDown}
            placeholder={
              isExpanded ? "Search places, AOIs or coordinates..." : ""
            }
            bg="transparent"
            border="none"
            _focus={{ boxShadow: "none", outline: "none" }}
            _placeholder={{ color: "fg.subtle" }}
            color="fg.DEFAULT"
            fontFamily="body"
            height="40px"
            pl="40px" // Always space for the icon
            pr={query ? "40px" : "1rem"}
            width="100%"
            opacity={isExpanded ? 1 : 0}
            pointerEvents={isExpanded ? "auto" : "none"}
            transition="opacity 0.2s ease"
            // Fix iOS Safari cursor positioning bug with transformed/blurred containers
            css={{
              transform: "translate3d(0,0,0)",
              WebkitTransform: "translate3d(0,0,0)",
            }}
          />

          <Box
            position="absolute"
            right="0"
            top="0"
            height="40px"
            width="40px"
            display={isExpanded ? "flex" : "none"}
            alignItems="center"
            justifyContent="center"
            zIndex={2}
          >
            {query ? (
              <Box
                as="button"
                onClick={handleClear}
                color="fg.muted"
                cursor="pointer"
                _hover={{ color: "fg.DEFAULT" }}
                transition="color 0.15s"
                aria-label="Clear search"
                display="flex"
                alignItems="center"
                justifyContent="center"
                w="full"
                h="full"
              >
                <FiX size={18} />
              </Box>
            ) : isLoading ? (
              <Box
                display="flex"
                alignItems="center"
                justifyContent="center"
                w="full"
                h="full"
              >
                <Spinner size="sm" color="accent" />
              </Box>
            ) : null}
          </Box>
        </Box>

        {showResults && (
          <Box
            borderTop="1px solid"
            borderColor="border"
            maxH="280px"
            overflowY="auto"
            css={{
              "&::-webkit-scrollbar": {
                width: "6px",
              },
              "&::-webkit-scrollbar-track": {
                background: "transparent",
              },
              "&::-webkit-scrollbar-thumb": {
                background: "var(--chakra-colors-fg-subtle)",
                borderRadius: "3px",
              },
            }}
          >
            {isLoading && results.length === 0 ? (
              <Box py="4" textAlign="center">
                <Spinner size="sm" color="accent" />
              </Box>
            ) : (
              results.map((result, index) => (
                <Box
                  key={result.id}
                  as="button"
                  width="100%"
                  display="flex"
                  alignItems="center"
                  gap="3"
                  px="4"
                  py="3"
                  textAlign="left"
                  bg={selectedIndex === index ? "accent.subtle" : "transparent"}
                  _hover={{ bg: "accent.subtle" }}
                  transition="background 0.15s"
                  cursor="pointer"
                  onClick={() => handleSelect(result)}
                  borderBottom={
                    index < results.length - 1 ? "1px solid" : "none"
                  }
                  borderColor="border"
                >
                  <Box
                    flexShrink={0}
                    w="32px"
                    h="32px"
                    borderRadius="lg"
                    bg={getBgForType(result.type)}
                    display="flex"
                    alignItems="center"
                    justifyContent="center"
                    color={getColorForType(result.type)}
                  >
                    {getIconForType(result.type)}
                  </Box>
                  <Box flex="1" minW="0">
                    <Text
                      fontSize="sm"
                      fontWeight="500"
                      color="fg.DEFAULT"
                      truncate
                    >
                      {result.name}
                    </Text>
                    <Text fontSize="xs" color="fg.muted" truncate>
                      {result.description}
                    </Text>
                  </Box>
                </Box>
              ))
            )}
          </Box>
        )}

        {showNoResults && (
          <Box
            borderTop="1px solid"
            borderColor="border"
            py="4"
            px="4"
            textAlign="center"
          >
            <Text fontSize="sm" color="fg.muted">
              No results found
            </Text>
          </Box>
        )}
      </Box>

      {isFocused && !showResults && !showNoResults && query.length === 0 && (
        <Box
          mt="2"
          px="3"
          py="2"
          bg="surface.glass"
          backdropFilter="blur(8px)"
          borderRadius="lg"
          boxShadow="md"
        >
          <Text fontSize="xs" color="fg.subtle" textAlign="center">
            Press Enter to search. Try: "London", "My AOI", or "-61.5, 18"
          </Text>
        </Box>
      )}
    </Box>
  )
}

export default MapSearch
