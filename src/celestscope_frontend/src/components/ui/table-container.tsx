import { Box } from "@chakra-ui/react"
import type { ReactNode } from "react"

interface TableContainerProps {
  children: ReactNode
}

export function TableContainer({ children }: TableContainerProps) {
  return (
    <Box
      borderRadius="xl"
      overflow="hidden"
      border="1px solid"
      borderColor={{ _light: "gray.200", _dark: "#2a2a2a" }}
      boxShadow={{ _light: "sm", _dark: "0 2px 8px rgba(0,0,0,0.3)" }}
    >
      <Box
        overflowX="auto"
        css={{
          "& thead": {
            background: "var(--chakra-colors-orbital-electric-50)",
          },
          ".dark & thead": {
            background: "#1a2a1e",
          },
          "& th": {
            borderBottom: "1px solid var(--chakra-colors-gray-200)",
          },
          ".dark & th": {
            borderBottom: "1px solid #2a2a2a",
          },
          "& tr:not(:last-child) td": {
            borderBottom: "1px solid var(--chakra-colors-gray-200)",
          },
          ".dark & tr:not(:last-child) td": {
            borderBottom: "1px solid #3a3a3a",
          },
        }}
      >
        {children}
      </Box>
    </Box>
  )
}
