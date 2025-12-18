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
      <Hero />
      <Features />
      <UseCases />
      <HowItWorks />
      <Pricing />
      <CTA />
      <Footer />
    </Box>
  )
}
