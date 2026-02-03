import { Box, Text } from "@chakra-ui/react"
import { useEffect, useRef, useState } from "react"
import { FiLayers } from "react-icons/fi"

export interface StyleItem {
  id: string
  name: string
  styleUrl: string
  description?: string
}

interface StyleSwitcherProps {
  styles: StyleItem[]
  currentStyle: string
  onChange: (style: StyleItem) => void
}

const StyleSwitcher = ({
  styles,
  currentStyle,
  onChange,
}: StyleSwitcherProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent | TouchEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    document.addEventListener("touchstart", handleClickOutside)
    return () => {
      document.removeEventListener("mousedown", handleClickOutside)
      document.removeEventListener("touchstart", handleClickOutside)
    }
  }, [])

  return (
    <Box
      ref={containerRef}
      position="absolute"
      top="12px" // Top right corner
      right="12px"
      zIndex="1000"
      onMouseEnter={() => setIsOpen(true)}
      onMouseLeave={() => setIsOpen(false)}
    >
      <Box
        bg="whiteAlpha.900"
        _dark={{ bg: "blackAlpha.800" }}
        backdropFilter="blur(12px)"
        borderRadius="lg"
        boxShadow="lg"
        border="1px solid"
        borderColor="border"
        overflow="hidden"
        transition="all 0.2s ease"
        width={isOpen ? "200px" : "40px"}
        height={isOpen ? "auto" : "40px"}
        position="relative"
      >
        <Box
          width="40px"
          height="40px"
          display="flex"
          alignItems="center"
          justifyContent="center"
          color="fg.DEFAULT"
          _hover={{ color: "fg.DEFAULT", bg: "whiteAlpha.200" }}
          transition="all 0.15s"
          position="absolute" // Always absolute to stick to corner
          top="0"
          right="0" // Anchor to right so it doesn't move when width grows left
          zIndex="2"
        >
          <FiLayers size={20} />
        </Box>

        {isOpen && (
          <Box pt="10px" pb="2">
            <Text
              px="4"
              pb="2"
              fontSize="xs"
              fontWeight="bold"
              textTransform="uppercase"
              letterSpacing="wider"
              color="fg.subtle"
              pr="40px" // Space for the button on the right
              textAlign="right" // Align text to right for better flow? Or keep left. Let's try right aligned since it expands from right.
              lineHeight="20px"
            >
              Map Style
            </Text>
            {styles.map((style) => (
              <Box
                key={style.id}
                as="button"
                onClick={() => {
                  onChange(style)
                  setIsOpen(false)
                }}
                width="100%"
                display="flex"
                alignItems="center"
                gap="3"
                px="4"
                py="2"
                textAlign="left"
                bg="transparent"
                _hover={{ bg: "accent.subtle" }}
                transition="background 0.15s"
              >
                <Box
                  w="4"
                  h="4"
                  borderRadius="full"
                  border="2px solid"
                  borderColor={
                    currentStyle === style.id ? "accent" : "fg.muted"
                  }
                  bg={currentStyle === style.id ? "accent" : "transparent"}
                />
                <Box flex="1" minW="0">
                  <Text
                    fontSize="sm"
                    fontWeight="500"
                    color="fg.DEFAULT"
                    truncate
                  >
                    {style.name}
                  </Text>
                </Box>
              </Box>
            ))}
          </Box>
        )}
      </Box>
    </Box>
  )
}

export default StyleSwitcher
