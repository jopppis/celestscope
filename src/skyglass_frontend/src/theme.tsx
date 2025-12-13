import { createSystem, defaultConfig } from "@chakra-ui/react"
import { buttonRecipe } from "./theme/button.recipe"

export const system = createSystem(defaultConfig, {
  globalCss: {
    html: {
      fontSize: "16px",
    },
    body: {
      fontSize: "0.875rem",
      margin: 0,
      padding: 0,
    },
    ".main-link": {
      color: "ui.main",
      fontWeight: "bold",
    },
    "*:focus-visible": {
      outline: "2px solid",
      outlineColor: "emerald.500",
      outlineOffset: "2px",
    },
  },
  theme: {
    tokens: {
      colors: {
        ui: {
          main: { value: "#065F46" },
        },
        brand: {
          emerald: {
            50: { value: "#ECFDF5" },
            100: { value: "#D1FAE5" },
            200: { value: "#A7F3D0" },
            300: { value: "#6EE7B7" },
            400: { value: "#34D399" },
            500: { value: "#10B981" },
            600: { value: "#059669" },
            700: { value: "#047857" },
            800: { value: "#065F46" },
            900: { value: "#064E3B" },
          },
          amber: {
            50: { value: "#FFFBEB" },
            100: { value: "#FEF3C7" },
            200: { value: "#FDE68A" },
            300: { value: "#FCD34D" },
            400: { value: "#FBBF24" },
            500: { value: "#F59E0B" },
            600: { value: "#D97706" },
            700: { value: "#B45309" },
            800: { value: "#92400E" },
            900: { value: "#78350F" },
          },
        },
        landing: {
          bg: { value: "#030706" },
          surface: { value: "#0A110C" },
        },
      },
    },
    semanticTokens: {
      colors: {
        bg: {
          DEFAULT: {
            value: { _light: "#FAFDF7", _dark: "#0A0F0C" },
          },
          muted: {
            value: { _light: "#F0FDF4", _dark: "#121A14" },
          },
          subtle: {
            value: { _light: "#ECFDF5", _dark: "#1A2A1E" },
          },
        },
        fg: {
          DEFAULT: {
            value: { _light: "#1C2617", _dark: "#E8F5E9" },
          },
          muted: {
            value: { _light: "#4A5D3F", _dark: "#9CB3A0" },
          },
        },
        border: {
          DEFAULT: {
            value: { _light: "#D1FAE5", _dark: "#2D4033" },
          },
        },
      },
    },
    recipes: {
      button: buttonRecipe,
    },
  },
})
