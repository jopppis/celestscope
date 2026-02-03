import {
  Box,
  Container,
  Heading,
  Link,
  Stack,
  Text,
  VStack,
} from "@chakra-ui/react"

import { config } from "@/config"

const About = () => {
  const versionDisplay = `${config.appVersion} (${config.gitHash})`

  return (
    <Container maxW="full">
      <Heading as="h2" size="sm" py={4}>
        About CelestScope
      </Heading>

      <Stack gap={6}>
        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Version
          </Heading>
          <Text fontFamily="mono" fontSize="sm">
            {versionDisplay}
          </Text>
        </Box>

        {config.adminEmail && (
          <Box>
            <Heading size="xs" mb={2}>
              Contact
            </Heading>
            <Text fontSize="sm">
              For support or inquiries, contact the administrator at{" "}
              <Link
                href={`mailto:${config.adminEmail}`}
                color="teal.500"
                fontWeight="medium"
              >
                {config.adminEmail}
              </Link>
            </Text>
          </Box>
        )}

        <Box>
          <Heading as="h3" size="xs" mb={2}>
            Attributions
          </Heading>
          <VStack align="start" gap={2}>
            <Text fontSize="sm">
              Satellite imagery provided by{" "}
              <Link
                href="https://sentinels.copernicus.eu/copernicus/sentinel-2"
                target="_blank"
                rel="noopener noreferrer"
                color="teal.500"
                fontWeight="medium"
              >
                Copernicus Sentinel-2
              </Link>
              , operated by the European Space Agency (ESA).
            </Text>
            <Text fontSize="sm">
              Map data from{" "}
              <Link
                href="https://www.openstreetmap.org/copyright"
                target="_blank"
                rel="noopener noreferrer"
                color="teal.500"
                fontWeight="medium"
              >
                OpenStreetMap
              </Link>{" "}
              contributors.
            </Text>
            <Text fontSize="sm">
              Maps rendered with{" "}
              <Link
                href="https://maplibre.org/"
                target="_blank"
                rel="noopener noreferrer"
                color="teal.500"
                fontWeight="medium"
              >
                MapLibre GL JS
              </Link>
              .
            </Text>
            <Text fontSize="sm">
              Built using{" "}
              <Link
                href="https://github.com/fastapi/full-stack-fastapi-template"
                target="_blank"
                rel="noopener noreferrer"
                color="teal.500"
                fontWeight="medium"
              >
                Full Stack FastAPI Template
              </Link>
              .
            </Text>
          </VStack>
        </Box>
      </Stack>
    </Container>
  )
}

export default About
