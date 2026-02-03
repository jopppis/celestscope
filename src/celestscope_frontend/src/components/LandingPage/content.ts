import type { IconType } from "react-icons"
import {
  FiEye,
  FiGlobe,
  FiMap,
  FiRadio,
  FiSmartphone,
  FiZap,
} from "react-icons/fi"

import { config } from "@/config"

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
  image: string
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
  comingSoon?: boolean
}

export interface FooterLink {
  label: string
  href: string
  isExternal?: boolean
}

export const stats: Stat[] = [
  { label: "Average Satellite Revisit", value: "5 days" },
  { label: "Image Resolution", value: "10m" },
  { label: "Coverage Area", value: "Global" },
  { label: "Things to Monitor", value: "Unlimited" },
]

export const features: Feature[] = [
  {
    icon: FiMap,
    title: "Define Areas of Interest",
    description:
      "Set precise monitoring zones anywhere on Earth using our interactive map interface.",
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
      "Get notified immediately when monitored phenomena are detected in your monitored areas.",
  },
  {
    icon: FiGlobe,
    title: "Global Coverage",
    description:
      "Monitor any location on Earth with less than 4-day average revisit times.",
  },
  {
    icon: FiSmartphone,
    title: "Access Anywhere",
    description:
      "Monitor your areas on the go with our fully responsive mobile and desktop interface.",
  },
]

export const useCases: UseCase[] = [
  {
    title: "Monitor Lands You Care About",
    description:
      "Care about forest, farmland, or undeveloped property? Spot malicious activities, unwanted logging, track changes, or just enjoy the view.",
    tags: ["Forest", "Farmland", "Land Ownership"],
    image: "/assets/images/use-cases/land.webp?v=3",
  },
  {
    title: "Watch Your Property",
    description:
      "Keep an eye on your vacation home, cabin, or remote land. Get notified when something changes while you're away.",
    tags: ["Vacation Home", "Remote Property", "Peace of Mind"],
    image: "/assets/images/use-cases/property.webp?v=2",
  },
  {
    title: "Track Your Build",
    description:
      "Waiting for a construction to finish? Watch progress from space and see updates every few days without visiting the site.",
    tags: ["New Home", "Construction", "Progress Updates"],
    image: "/assets/images/use-cases/construction.webp?v=1",
  },
  {
    title: "Follow Places You Love",
    description:
      "Watch your favorite beach, hiking trail, or that glacier you visited. See how places change over time.",
    tags: ["Travel", "Nature", "Curiosity"],
    image: "/assets/images/use-cases/places.webp?v=2",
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
      "Our system automatically fetches fresh satellite imagery for your area whenever new imagery is available.",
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
    price: "€0",
    description: "To get you started",
    features: [
      "1 AI monitoring area",
      "10 visual monitoring areas",
      "100 km² coverage area",
      "7-day scene history",
      "Email & push notifications",
      "Community support",
    ],
    cta: "Start Free",
    highlighted: true,
  },
  {
    name: "PRO",
    price: "€5",
    description: "For more complex monitoring needs",
    features: [
      "50 AI monitoring areas",
      "100 visual monitoring areas",
      "100 km² coverage area per monitoring",
      "90-day scene history",
      "Email & push notifications",
      "Email & chat support",
    ],
    cta: "Get Started",
    highlighted: false,
    comingSoon: true,
  },
  {
    name: "PRO MAX",
    price: "Custom",
    description: "For advanced needs",
    features: [
      "Unlimited AI monitorings",
      "Unlimited visual monitorings",
      "Unlimited coverage area",
      "Unlimited history",
      "Email & push notifications",
      "Priority support",
    ],
    cta: "Get in touch",
    highlighted: false,
  },
]

export const footerLinks: Record<string, FooterLink[]> = {
  product: [
    { label: "Features", href: "/#features" },
    { label: "Pricing", href: "/#pricing" },
    { label: "Use Cases", href: "/#use-cases" },
  ],
  company: [
    { label: "About", href: "/about" },
    {
      label: "Contact",
      href: `mailto:${config.contactEmail}`,
      isExternal: true,
    },
  ],
  legal: [
    { label: "Privacy Policy", href: "#" },
    { label: "Terms of Service", href: "#" },
    { label: "Cookie Policy", href: "#" },
  ],
}
