import {
  Box,
  Container,
  Flex,
  Grid,
  Heading,
  Image,
  Text,
} from "@chakra-ui/react"
import { useState } from "react"

import {
  DialogBackdrop,
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogRoot,
} from "../ui/dialog"
import { type UseCase, useCases } from "./content"

export default function UseCases() {
  const [selectedUseCase, setSelectedUseCase] = useState<UseCase | null>(null)

  return (
    <Box py={20} position="relative" zIndex="1">
      <Container maxW="7xl">
        <Flex direction="column" align="center" gap={4} mb={16}>
          <Text
            fontSize="sm"
            fontWeight="600"
            letterSpacing="wider"
            color="orbital.electric.300"
            textTransform="uppercase"
          >
            Use Cases
          </Text>
          <Heading
            as="h2"
            fontSize={{ base: "3xl", md: "5xl" }}
            fontWeight="800"
            textAlign="center"
          >
            Trusted By Users
          </Heading>
        </Flex>

        <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)" }} gap={8}>
          {useCases.map((useCase, index) => (
            <Box
              key={useCase.title}
              position="relative"
              borderRadius="2xl"
              borderWidth="1px"
              borderColor="rgba(0, 212, 255, 0.2)"
              overflow="hidden"
              transition="all 0.4s cubic-bezier(0.4, 0, 0.2, 1)"
              transform="translateY(0)"
              cursor="pointer"
              onClick={() => setSelectedUseCase(useCase)}
              css={{
                animation: `fadeInUp 0.6s ${index * 0.1}s backwards`,
              }}
              _hover={{
                borderColor: "rgba(0, 212, 255, 0.5)",
                transform: "translateY(-4px)",
                boxShadow: "0 20px 40px rgba(0, 212, 255, 0.2)",
                "& .satellite-bg": {
                  transform: "scale(1.05)",
                  filter: "brightness(0.75)",
                },
                "& .card-overlay": {
                  background:
                    "linear-gradient(to top, rgba(0, 5, 16, 0.8) 0%, rgba(0, 5, 16, 0.4) 50%, rgba(0, 5, 16, 0.2) 100%)",
                },
              }}
            >
              {/* Satellite Image Background */}
              <Box
                className="satellite-bg"
                position="absolute"
                inset="0"
                backgroundImage={`url(${useCase.image})`}
                backgroundSize="cover"
                backgroundPosition="center"
                transition="all 0.6s cubic-bezier(0.4, 0, 0.2, 1)"
                filter="brightness(0.6)"
              />

              {/* Gradient Overlay */}
              <Box
                className="card-overlay"
                position="absolute"
                inset="0"
                background="linear-gradient(to top, rgba(0, 5, 16, 0.9) 0%, rgba(0, 5, 16, 0.5) 40%, rgba(0, 5, 16, 0.3) 100%)"
                transition="all 0.4s ease"
              />

              {/* Subtle scan line effect */}
              <Box
                position="absolute"
                inset="0"
                opacity="0.03"
                backgroundImage="repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0, 212, 255, 0.5) 2px, rgba(0, 212, 255, 0.5) 4px)"
                pointerEvents="none"
              />

              {/* Content */}
              <Box
                position="relative"
                p={8}
                minH="280px"
                display="flex"
                flexDirection="column"
                justifyContent="flex-end"
              >
                <Heading
                  as="h3"
                  fontSize="2xl"
                  fontWeight="700"
                  mb={3}
                  textShadow="0 2px 10px rgba(0,0,0,0.5)"
                >
                  {useCase.title}
                </Heading>
                <Text
                  color="whiteAlpha.800"
                  lineHeight="1.7"
                  mb={5}
                  textShadow="0 1px 4px rgba(0,0,0,0.5)"
                >
                  {useCase.description}
                </Text>
                <Flex gap={2} flexWrap="wrap">
                  {useCase.tags.map((tag) => (
                    <Box
                      key={tag}
                      px={3}
                      py={1}
                      bg="rgba(0, 212, 255, 0.15)"
                      borderRadius="md"
                      fontSize="xs"
                      fontWeight="600"
                      color="orbital.electric.200"
                      borderWidth="1px"
                      borderColor="rgba(0, 212, 255, 0.3)"
                      css={{
                        backdropFilter: "blur(8px)",
                      }}
                    >
                      {tag}
                    </Box>
                  ))}
                </Flex>
              </Box>
            </Box>
          ))}
        </Grid>
      </Container>

      {/* Image Lightbox Modal */}
      <DialogRoot
        size="full"
        placement="center"
        open={selectedUseCase !== null}
        onOpenChange={({ open }) => {
          if (!open) setSelectedUseCase(null)
        }}
      >
        <DialogBackdrop onPointerDown={() => setSelectedUseCase(null)} />
        <DialogContent
          backdrop={false}
          bg="transparent"
          w="fit-content"
          maxW={{ base: "95vw", md: "85vw" }}
          maxH="90vh"
          p={0}
          shadow="none"
        >
          <DialogBody
            p={0}
            display="flex"
            alignItems="center"
            justifyContent="center"
          >
            {selectedUseCase && (
              <Box position="relative">
                <DialogCloseTrigger
                  position="absolute"
                  top={2}
                  right={2}
                  bg="rgba(0, 212, 255, 0.2)"
                  borderRadius="full"
                  borderWidth="1px"
                  borderColor="rgba(0, 212, 255, 0.4)"
                  color="orbital.electric.300"
                  _hover={{ bg: "rgba(0, 212, 255, 0.5)" }}
                  focusVisibleRing="none"
                  zIndex={1}
                />
                <Image
                  src={selectedUseCase.image}
                  alt={selectedUseCase.title}
                  w={{ base: "90vw", md: "55vw" }}
                  h="auto"
                  maxH="90vh"
                  objectFit="contain"
                  borderRadius="md"
                />
              </Box>
            )}
          </DialogBody>
        </DialogContent>
      </DialogRoot>
    </Box>
  )
}
