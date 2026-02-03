import {
  Box,
  Container,
  Flex,
  Heading,
  IconButton,
  Tabs,
  Text,
} from "@chakra-ui/react"
import { createFileRoute, getRouteApi } from "@tanstack/react-router"
import { useCallback, useEffect, useRef, useState } from "react"
import { FiChevronLeft, FiChevronRight } from "react-icons/fi"
import { z } from "zod"

import AdminDashboard from "@/components/Admin/AdminDashboard"
import AdminMonitorings from "@/components/Admin/AdminMonitorings"
import AdminScenes from "@/components/Admin/AdminScenes"
import AdminScheduler from "@/components/Admin/AdminScheduler"
import AdminUsers from "@/components/Admin/AdminUsers"

const adminSearchSchema = z.object({
  page: z.number().catch(1),
  tab: z
    .enum(["dashboard", "users", "monitorings", "scenes", "scheduler"])
    .optional()
    .default("dashboard"),
})

export const Route = createFileRoute("/dashboard/admin")({
  component: Admin,
  validateSearch: (search) => adminSearchSchema.parse(search),
})

const routeApi = getRouteApi("/dashboard/admin")

function Admin() {
  const navigate = routeApi.useNavigate()
  const { page, tab } = routeApi.useSearch()

  const setPage = (newPage: number) =>
    navigate({
      search: (prev) => ({ ...prev, page: newPage }),
    })

  const handleTabChange = (details: { value: string | null }) => {
    if (
      details.value &&
      ["dashboard", "users", "monitorings", "scenes", "scheduler"].includes(
        details.value
      )
    ) {
      navigate({
        search: (prev) => ({
          ...prev,
          tab: details.value as
            | "dashboard"
            | "users"
            | "monitorings"
            | "scenes"
            | "scheduler",
        }),
      })
    }
  }

  const scrollRef = useRef<HTMLDivElement>(null)
  const [canScrollLeft, setCanScrollLeft] = useState(false)
  const [canScrollRight, setCanScrollRight] = useState(false)

  const checkScroll = useCallback(() => {
    if (scrollRef.current) {
      const { scrollLeft, scrollWidth, clientWidth } = scrollRef.current
      setCanScrollLeft(scrollLeft > 0)
      setCanScrollRight(scrollLeft + clientWidth < scrollWidth - 1)
    }
  }, [])

  useEffect(() => {
    const el = scrollRef.current
    if (!el) return

    checkScroll()

    const handleScroll = () => checkScroll()
    el.addEventListener("scroll", handleScroll)

    const observer = new ResizeObserver(() => checkScroll())
    observer.observe(el)

    return () => {
      el.removeEventListener("scroll", handleScroll)
      observer.disconnect()
    }
  }, [checkScroll])

  const scroll = (direction: "left" | "right") => {
    if (scrollRef.current) {
      const scrollAmount = 200
      scrollRef.current.scrollBy({
        left: direction === "left" ? -scrollAmount : scrollAmount,
        behavior: "smooth",
      })
    }
  }

  return (
    <Container maxW="full">
      <Heading
        as="h1"
        size="lg"
        textAlign={{ base: "center", md: "left" }}
        py={{ base: 1, md: 2 }}
      >
        Admin Panel
      </Heading>

      <Tabs.Root value={tab} onValueChange={handleTabChange} variant="enclosed">
        <Flex align="center" position="relative" mb={2}>
          <IconButton
            aria-label="Scroll Left"
            variant="ghost"
            size="sm"
            onClick={() => scroll("left")}
            display={{
              base: canScrollLeft ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronLeft />
          </IconButton>
          <Tabs.List
            ref={scrollRef}
            overflowX="auto"
            whiteSpace="nowrap"
            scrollbarWidth="none"
            flex="1"
            maxW="100%"
            css={{
              "&::-webkit-scrollbar": { display: "none" },
              msOverflowStyle: "none",
            }}
          >
            <Tabs.Trigger value="dashboard" fontSize="sm" flexShrink={0}>
              <Text>Dashboard</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="users" fontSize="sm" flexShrink={0}>
              <Text>Users</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="monitorings" fontSize="sm" flexShrink={0}>
              <Text>Monitorings</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="scenes" fontSize="sm" flexShrink={0}>
              <Text>Scenes</Text>
            </Tabs.Trigger>
            <Tabs.Trigger value="scheduler" fontSize="sm" flexShrink={0}>
              <Text>Scheduler</Text>
            </Tabs.Trigger>
          </Tabs.List>
          <IconButton
            aria-label="Scroll Right"
            variant="ghost"
            size="sm"
            onClick={() => scroll("right")}
            display={{
              base: canScrollRight ? "flex" : "none",
              md: "none",
            }}
          >
            <FiChevronRight />
          </IconButton>
        </Flex>

        <Tabs.Content value="dashboard">
          <Box p={4}>
            <AdminDashboard />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="users">
          <Box p={4}>
            <AdminUsers page={page} setPage={setPage} />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="monitorings">
          <Box p={4}>
            <AdminMonitorings />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scenes">
          <Box p={4}>
            <AdminScenes />
          </Box>
        </Tabs.Content>

        <Tabs.Content value="scheduler">
          <Box p={4}>
            <AdminScheduler />
          </Box>
        </Tabs.Content>
      </Tabs.Root>
    </Container>
  )
}
