import type { IconType } from "react-icons"
import { FiEye, FiGlobe, FiMap, FiRadio, FiZap } from "react-icons/fi"

export interface Stat {
  label: string
  value: string
}

export interface Feature {
  icon: IconType
  title: string
  description: string
}

export interface UseCase {
  title: string
  description: string
  tags: string[]
}

export interface ProcessStep {
  step: string
  title: string
  description: string
}

export interface PricingPlan {
  name: string
  price: string
  description: string
  features: string[]
  cta: string
  highlighted: boolean
}

export const stats: Stat[] = [
  { label: "AverageSatellite Revisit", value: "3.9 days" },
  { label: "Coverage Area", value: "Global" },
  { label: "Image Resolution", value: "10m" },
  { label: "Things to Monitor", value: "Unlimited" },
]

export const features: Feature[] = [
  {
    icon: FiMap,
    title: "Draw Areas of Interest",
    description:
      "Define precise monitoring zones anywhere on Earth using our interactive map interface.",
  },
  {
    icon: FiRadio,
    title: "Automatic Image Acquisition",
    description:
      "We automatically fetch and process Sentinel-2 satellite imagery for your areas.",
  },
  {
    icon: FiEye,
    title: "AI or Manual Analysis",
    description:
      "Choose AI-powered interpretation for automatic alerts, or image-only mode for manual review.",
  },
  {
    icon: FiZap,
    title: "Instant Alerts",
    description:
      "Get notified immediately when significant changes are detected in your monitored areas.",
  },
  {
    icon: FiGlobe,
    title: "Global Coverage",
    description:
      "Monitor any location on Earth with less than 4-day average revisit times.",
  },
]

export const useCases: UseCase[] = [
  {
    title: "Construction Monitoring",
    description:
      "Track construction progress, detect unauthorized activities, and ensure compliance with automated site monitoring.",
    tags: ["Progress Tracking", "Site Security", "Compliance"],
  },
  {
    title: "Agriculture & Forestry",
    description:
      "Monitor crop health, detect deforestation, track land use changes, and optimize agricultural operations.",
    tags: ["Crop Health", "Deforestation", "Land Use"],
  },
  {
    title: "Environmental Monitoring",
    description:
      "Track glaciers, monitor water bodies, detect illegal mining, and observe ecosystem changes over time.",
    tags: ["Climate", "Water Resources", "Conservation"],
  },
  {
    title: "Disaster Response",
    description:
      "Rapidly assess damage from floods, fires, earthquakes, and other natural disasters for emergency response.",
    tags: ["Floods", "Wildfires", "Damage Assessment"],
  },
]

export const processSteps: ProcessStep[] = [
  {
    step: "01",
    title: "Define Your Area",
    description:
      "Draw your area of interest on the map and specify what you want to monitor.",
  },
  {
    step: "02",
    title: "Automatic Acquisition",
    description:
      "Our system automatically fetches fresh Sentinel-2 imagery for your area whenever new imagery is available.",
  },
  {
    step: "03",
    title: "Optional AI Analysis",
    description:
      "Enable AI analysis for automatic detection, or receive images directly for manual review.",
  },
  {
    step: "04",
    title: "Instant Alerts",
    description:
      "Receive notifications when significant events or changes are detected.",
  },
]

export const pricingPlans: PricingPlan[] = [
  {
    name: "FREE",
    price: "$0",
    description: "To get you started",
    features: [
      "1 active monitoring",
      "100 km² coverage area",
      "Email notifications",
      "7-day scene history",
      "Community support",
    ],
    cta: "Start Free",
    highlighted: false,
  },
  {
    name: "PRO",
    price: "$5",
    description: "For more complex monitoring needs",
    features: [
      "10 active monitorings",
      "100 km² coverage area per monitoring",
      "90-day scene history",
      "Email & chat support",
    ],
    cta: "Get Started",
    highlighted: true,
  },
  {
    name: "PRO MAX",
    price: "Custom",
    description: "For advanced needs",
    features: [
      "Unlimited monitorings",
      "Unlimited coverage area",
      "Unlimited history",
      "Priority support",
    ],
    cta: "Get in touch",
    highlighted: false,
  },
]

export const footerLinks = {
  product: ["Features", "Pricing", "Use Cases", "Documentation"],
  company: ["About", "Blog", "Careers", "Contact"],
  legal: ["Privacy Policy", "Terms of Service", "Cookie Policy"],
}
