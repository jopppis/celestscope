import { Box } from "@chakra-ui/react"
import { createFileRoute } from "@tanstack/react-router"

import BackgroundEffects from "@/components/LandingPage/BackgroundEffects"
import CTA from "@/components/LandingPage/CTA"
import Features from "@/components/LandingPage/Features"
import Footer from "@/components/LandingPage/Footer"
import Hero from "@/components/LandingPage/Hero"
import HowItWorks from "@/components/LandingPage/HowItWorks"
import Navigation from "@/components/LandingPage/Navigation"
import Pricing from "@/components/LandingPage/Pricing"
import UseCases from "@/components/LandingPage/UseCases"

export const Route = createFileRoute("/")({
  component: LandingPage,
})

function LandingPage() {
  return (
    <Box
      minH="100vh"
      bg="landing.bg"
      color="white"
      position="relative"
      overflow="hidden"
    >
      <BackgroundEffects />
      <Navigation />
      <Box as="main">
        <Hero />
        <Box
          as="hr"
          border="none"
          height="1px"
          bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.2), transparent)"
          my={0}
          position="relative"
          zIndex="1"
        />
        <Box id="features">
          <Features />
        </Box>
        <Box
          as="hr"
          border="none"
          height="1px"
          bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.15), transparent)"
          my={0}
          position="relative"
          zIndex="1"
        />
        <Box id="use-cases">
          <UseCases />
        </Box>
        <Box
          as="hr"
          border="none"
          height="1px"
          bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.15), transparent)"
          my={0}
          position="relative"
          zIndex="1"
        />
        <HowItWorks />
        <Box
          as="hr"
          border="none"
          height="1px"
          bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.15), transparent)"
          my={0}
          position="relative"
          zIndex="1"
        />
        <Box id="pricing">
          <Pricing />
        </Box>
        <Box
          as="hr"
          border="none"
          height="1px"
          bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.15), transparent)"
          my={0}
          position="relative"
          zIndex="1"
        />
        <CTA />
      </Box>
      <Footer />
    </Box>
  )
}
