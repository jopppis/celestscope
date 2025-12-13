import type { IconType } from "react-icons"
import { FiEye, FiGlobe, FiLayers, FiMap, FiRadio, FiZap } from "react-icons/fi"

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
  { label: "Satellite Revisit", value: "3.9 days" },
  { label: "Coverage Area", value: "Global" },
  { label: "Image Resolution", value: "10m" },
  { label: "Monitoring Types", value: "Unlimited" },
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
    title: "AI-Powered Interpretation",
    description:
      "Advanced vision models analyze imagery and detect events based on your criteria.",
  },
  {
    icon: FiZap,
    title: "Instant Alerts",
    description:
      "Get notified immediately when significant changes are detected in your monitored areas.",
  },
  {
    icon: FiLayers,
    title: "Multi-Band Analysis",
    description:
      "Leverage full spectral data from Sentinel-2 for comprehensive Earth observation.",
  },
  {
    icon: FiGlobe,
    title: "Global Coverage",
    description:
      "Monitor any location on Earth with consistent 5-day revisit times.",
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
    title: "AI Analysis",
    description:
      "Advanced vision models analyze the imagery based on your monitoring criteria.",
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
    description: "Perfect for personal projects and testing",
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
    price: "$49",
    description: "For professionals and small teams",
    features: [
      "10 active monitorings",
      "1,000 km² coverage area",
      "Priority processing",
      "90-day scene history",
      "API access",
      "Email & chat support",
    ],
    cta: "Get Started",
    highlighted: true,
  },
  {
    name: "ENTERPRISE",
    price: "Custom",
    description: "For organizations with advanced needs",
    features: [
      "Unlimited monitorings",
      "Unlimited coverage area",
      "Dedicated processing",
      "Unlimited history",
      "Custom integrations",
      "Priority support & SLA",
    ],
    cta: "Contact Sales",
    highlighted: false,
  },
]

export const footerLinks = {
  product: ["Features", "Pricing", "Use Cases", "Documentation"],
  company: ["About", "Blog", "Careers", "Contact"],
  legal: ["Privacy Policy", "Terms of Service", "Cookie Policy"],
}
