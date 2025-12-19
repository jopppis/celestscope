import { Button } from "@chakra-ui/react"
import { FiPlus } from "react-icons/fi"

interface MapFABProps {
  onClick: () => void
  ariaLabel: string
}

const MapFAB = ({ onClick, ariaLabel }: MapFABProps) => {
  return (
    <Button
      variant={"accent" as any}
      position="absolute"
      bottom={{ base: "48px", md: "48px" }}
      right="4"
      size="lg"
      borderRadius="full"
      width="56px"
      height="56px"
      onClick={onClick}
      aria-label={ariaLabel}
      zIndex="1000"
    >
      <FiPlus fontSize="24px" />
    </Button>
  )
}

export default MapFAB
