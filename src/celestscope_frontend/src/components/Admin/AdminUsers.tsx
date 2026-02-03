import {
  Badge,
  Flex,
  HStack,
  Input,
  Table,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useMemo, useState } from "react"
import { FiChevronDown, FiChevronUp } from "react-icons/fi"

import { type UserPublic, UsersService } from "@/client"
import AddUser from "@/components/Admin/AddUser"
import { UserActionsMenu } from "@/components/Common/UserActionsMenu"
import PendingUsers from "@/components/Pending/PendingUsers"
import {
  PaginationItems,
  PaginationNextTrigger,
  PaginationPrevTrigger,
  PaginationRoot,
} from "@/components/ui/pagination.tsx"
import { TableContainer } from "@/components/ui/table-container"

const PER_PAGE = 10

function getUsersQueryOptions() {
  return {
    queryFn: () => UsersService.readUsers({ skip: 0, limit: 1000 }),
    queryKey: ["users", "all"],
  }
}

interface UsersTableProps {
  page: number
  setPage: (page: number) => void
}

function UsersTable({ page, setPage }: UsersTableProps) {
  const queryClient = useQueryClient()
  const currentUser = queryClient.getQueryData<UserPublic>(["currentUser"])
  const [searchQuery, setSearchQuery] = useState("")
  const [roleFilter, setRoleFilter] = useState<string>("all")
  const [statusFilter, setStatusFilter] = useState<string>("all")
  const [sortBy, setSortBy] = useState<"full_name" | "email" | "role">(
    "full_name"
  )
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("asc")

  const { data, isLoading } = useQuery(getUsersQueryOptions())

  const allUsers = data?.data ?? []

  const filteredAndSortedUsers = useMemo(() => {
    let filtered = allUsers

    // Filter by search query (name or email)
    if (searchQuery) {
      filtered = filtered.filter((user) => {
        const query = searchQuery.toLowerCase()
        const matchesName = user.full_name?.toLowerCase().includes(query)
        const matchesEmail = user.email.toLowerCase().includes(query)
        return matchesName || matchesEmail
      })
    }

    // Filter by role
    if (roleFilter !== "all") {
      filtered = filtered.filter((user) => user.role === roleFilter)
    }

    // Filter by status
    if (statusFilter !== "all") {
      if (statusFilter === "active") {
        filtered = filtered.filter((user) => user.is_active)
      } else if (statusFilter === "inactive") {
        filtered = filtered.filter((user) => !user.is_active)
      }
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      if (sortBy === "full_name") {
        const nameA = a.full_name || ""
        const nameB = b.full_name || ""
        return sortOrder === "asc"
          ? nameA.localeCompare(nameB)
          : nameB.localeCompare(nameA)
      }
      if (sortBy === "email") {
        return sortOrder === "asc"
          ? a.email.localeCompare(b.email)
          : b.email.localeCompare(a.email)
      }
      if (sortBy === "role") {
        const roleA = a.role || "FREE"
        const roleB = b.role || "FREE"
        return sortOrder === "asc"
          ? roleA.localeCompare(roleB)
          : roleB.localeCompare(roleA)
      }
      return 0
    })

    return sorted
  }, [allUsers, searchQuery, roleFilter, statusFilter, sortBy, sortOrder])

  // Paginate filtered results
  const paginatedUsers = useMemo(() => {
    const startIndex = (page - 1) * PER_PAGE
    return filteredAndSortedUsers.slice(startIndex, startIndex + PER_PAGE)
  }, [filteredAndSortedUsers, page])

  const users = paginatedUsers
  const count = filteredAndSortedUsers.length

  const handleSort = (column: "full_name" | "email" | "role") => {
    if (sortBy === column) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc")
    } else {
      setSortBy(column)
      setSortOrder("asc")
    }
  }

  const getSortIcon = (column: "full_name" | "email" | "role") => {
    if (sortBy !== column) return null
    return sortOrder === "asc" ? <FiChevronUp /> : <FiChevronDown />
  }

  if (isLoading) {
    return <PendingUsers />
  }

  return (
    <>
      <VStack align="stretch" gap={4} mb={4}>
        <HStack justify="space-between" align="center" flexWrap="wrap" gap={2}>
          <Text fontSize="lg" fontWeight="semibold">
            Users
          </Text>
        </HStack>

        <HStack gap={2} flexWrap="wrap">
          <Input
            placeholder="Search by name or email..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            maxW="250px"
            size="sm"
          />
          <select
            aria-label="Filter by role"
            value={roleFilter}
            onChange={(e) => {
              setRoleFilter(e.target.value)
              setPage(1)
            }}
            style={{
              maxWidth: "150px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Roles</option>
            <option value="ADMIN">Admin</option>
            <option value="FREE">Free</option>
          </select>
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            style={{
              maxWidth: "150px",
              padding: "0.5rem",
              borderRadius: "0.375rem",
              borderWidth: "1px",
              fontSize: "0.875rem",
            }}
          >
            <option value="all">All Status</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
          </select>
        </HStack>
      </VStack>

      <TableContainer>
        <Table.Root size={{ base: "sm", md: "md" }}>
          <Table.Header>
            <Table.Row>
              <Table.ColumnHeader
                w="sm"
                cursor="pointer"
                onClick={() => handleSort("full_name")}
                _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
              >
                <HStack gap={1}>
                  <Text>Full name</Text>
                  {getSortIcon("full_name")}
                </HStack>
              </Table.ColumnHeader>
              <Table.ColumnHeader
                w="sm"
                cursor="pointer"
                onClick={() => handleSort("email")}
                _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
              >
                <HStack gap={1}>
                  <Text>Email</Text>
                  {getSortIcon("email")}
                </HStack>
              </Table.ColumnHeader>
              <Table.ColumnHeader
                w="sm"
                cursor="pointer"
                onClick={() => handleSort("role")}
                _hover={{ bg: "gray.100", _dark: { bg: "gray.700" } }}
              >
                <HStack gap={1}>
                  <Text>Role</Text>
                  {getSortIcon("role")}
                </HStack>
              </Table.ColumnHeader>
              <Table.ColumnHeader w="sm">Status</Table.ColumnHeader>
              <Table.ColumnHeader w="sm">Actions</Table.ColumnHeader>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {users?.map((user) => (
              <Table.Row key={user.id}>
                <Table.Cell color={!user.full_name ? "gray" : "inherit"}>
                  {user.full_name || "N/A"}
                  {currentUser?.id === user.id && (
                    <Badge ml="1" colorScheme="teal">
                      You
                    </Badge>
                  )}
                </Table.Cell>
                <Table.Cell truncate maxW="sm">
                  {user.email}
                </Table.Cell>
                <Table.Cell>{user.role || "FREE"}</Table.Cell>
                <Table.Cell>
                  {user.is_active ? "Active" : "Inactive"}
                </Table.Cell>
                <Table.Cell>
                  <UserActionsMenu
                    user={user}
                    disabled={currentUser?.id === user.id}
                  />
                </Table.Cell>
              </Table.Row>
            ))}
          </Table.Body>
        </Table.Root>
      </TableContainer>
      <Flex
        justify="space-between"
        align="center"
        flexWrap="wrap"
        gap={2}
        mt={4}
      >
        <Text fontSize="sm" color="gray.600" _dark={{ color: "gray.400" }}>
          Showing {users.length} of {count} {count === 1 ? "user" : "users"}
        </Text>
        <PaginationRoot
          count={count}
          pageSize={PER_PAGE}
          page={page}
          onPageChange={({ page }) => setPage(page)}
        >
          <Flex>
            <PaginationPrevTrigger />
            <PaginationItems />
            <PaginationNextTrigger />
          </Flex>
        </PaginationRoot>
      </Flex>
    </>
  )
}

interface AdminUsersProps {
  page: number
  setPage: (page: number) => void
}

export default function AdminUsers({ page, setPage }: AdminUsersProps) {
  return (
    <>
      <AddUser />
      <UsersTable page={page} setPage={setPage} />
    </>
  )
}
