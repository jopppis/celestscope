import { Link } from "@chakra-ui/react"

interface SkipLinkProps {
  href: string
  children: React.ReactNode
}

export const SkipLink = ({ href, children }: SkipLinkProps) => {
  return (
    <Link
      href={href}
      position="absolute"
      left="-999px"
      width="1px"
      height="1px"
      top="auto"
      overflow="hidden"
      zIndex={-999}
      _focus={{
        left: "6px",
        top: "6px",
        width: "auto",
        height: "auto",
        overflow: "auto",
        zIndex: 999,
        padding: "8px",
        backgroundColor: "blue.500",
        color: "white",
        borderRadius: "md",
        textDecoration: "none",
        fontWeight: "bold",
      }}
    >
      {children}
    </Link>
  )
}
