import { createSystem, defaultConfig } from "@chakra-ui/react"
import { buttonRecipe } from "./theme/button.recipe"
import { layerStyles } from "./theme/layerStyles"
import { semanticShadows, shadows } from "./theme/shadows"
import { textStyles } from "./theme/textStyles"

export { buttonRecipe, layerStyles, shadows, semanticShadows, textStyles }

export const system = createSystem(defaultConfig, {
  globalCss: {
    html: {
      fontSize: "16px",
      scrollBehavior: "smooth",
    },
    body: {
      fontSize: "0.9375rem",
      margin: 0,
      padding: 0,
      fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
    },
    "h1, h2, h3, h4, h5, h6": {
      fontFamily:
        "'Space Grotesk', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
      fontWeight: "600",
    },
    ".main-link": {
      color: "ui.main",
      fontWeight: "600",
      transition: "all 0.2s",
      _hover: {
        color: "ui.accent",
      },
    },
    "*:focus-visible": {
      outline: "2px solid",
      outlineColor: "ui.accent",
      outlineOffset: "2px",
    },
  },
  theme: {
    tokens: {
      fonts: {
        heading: {
          value:
            "'Space Grotesk', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        },
        body: {
          value: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        },
      },
      shadows,
      colors: {
        ui: {
          main: { value: "#00D4FF" },
          accent: { value: "#00FFF5" },
          surface: { value: "#0A1628" },
          surfaceLight: { value: "#131F35" },
        },
        orbital: {
          space: {
            50: { value: "#E6F7FF" },
            100: { value: "#B3E5FF" },
            200: { value: "#80D4FF" },
            300: { value: "#4DC2FF" },
            400: { value: "#1AB0FF" },
            500: { value: "#009EE6" },
            600: { value: "#007BB3" },
            700: { value: "#005880" },
            800: { value: "#00354D" },
            900: { value: "#001219" },
            950: { value: "#000A0F" },
          },
          cyan: {
            50: { value: "#E0FFFF" },
            100: { value: "#B3FFFF" },
            200: { value: "#80FFFF" },
            300: { value: "#4DFFFF" },
            400: { value: "#1AFFFF" },
            500: { value: "#00FFF5" },
            600: { value: "#00CCC2" },
            700: { value: "#00998F" },
            800: { value: "#00665C" },
            900: { value: "#003329" },
          },
          electric: {
            50: { value: "#E6F9FF" },
            100: { value: "#CCEFFF" },
            200: { value: "#99E0FF" },
            300: { value: "#66D0FF" },
            400: { value: "#33C1FF" },
            500: { value: "#00D4FF" },
            600: { value: "#00A3CC" },
            700: { value: "#007A99" },
            800: { value: "#005266" },
            900: { value: "#002933" },
          },
          amber: {
            50: { value: "#FFF7ED" },
            100: { value: "#FFEDD5" },
            200: { value: "#FED7AA" },
            300: { value: "#FDBA74" },
            400: { value: "#FFB020" },
            500: { value: "#FF9500" },
            600: { value: "#E67E00" },
            700: { value: "#C26200" },
            800: { value: "#9A4E00" },
            900: { value: "#7C3A00" },
            950: { value: "#431A00" },
          },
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
          bg: { value: "#000510" },
          surface: { value: "#0A1628" },
        },
      },
    },
    semanticTokens: {
      colors: {
        bg: {
          DEFAULT: {
            value: { _light: "#F8FAFC", _dark: "#000510" },
          },
          muted: {
            value: { _light: "#F1F5F9", _dark: "#0A1628" },
          },
          subtle: {
            value: { _light: "#E2E8F0", _dark: "#131F35" },
          },
        },
        fg: {
          DEFAULT: {
            value: { _light: "#0F172A", _dark: "#F1F5F9" },
          },
          muted: {
            value: { _light: "#475569", _dark: "#94A3B8" },
          },
          subtle: {
            value: { _light: "#64748B", _dark: "rgba(255, 255, 255, 0.7)" },
          },
          subdued: {
            value: { _light: "#71717A", _dark: "rgba(255, 255, 255, 0.6)" },
          },
        },
        border: {
          DEFAULT: {
            value: { _light: "#CBD5E1", _dark: "#1E293B" },
          },
          divider: {
            value: { _light: "#D1D5DB", _dark: "rgba(255, 255, 255, 0.3)" },
          },
        },
        accent: {
          DEFAULT: {
            value: {
              _light: "{colors.orbital.electric.500}",
              _dark: "{colors.orbital.electric.500}",
            },
          },
          subtle: {
            value: {
              _light: "{colors.orbital.electric.100}",
              _dark: "{colors.orbital.electric.900}",
            },
          },
          muted: {
            value: {
              _light: "{colors.orbital.electric.200}",
              _dark: "{colors.orbital.electric.800}",
            },
          },
          text: {
            value: {
              _light: "{colors.orbital.electric.700}",
              _dark: "{colors.orbital.electric.400}",
            },
          },
          fg: {
            value: {
              _light: "{colors.orbital.electric.500}",
              _dark: "{colors.orbital.electric.500}",
            },
          },
        },
        secondary: {
          DEFAULT: {
            value: {
              _light: "{colors.orbital.space.500}",
              _dark: "{colors.orbital.space.500}",
            },
          },
          subtle: {
            value: {
              _light: "{colors.orbital.space.100}",
              _dark: "{colors.orbital.space.900}",
            },
          },
          text: {
            value: {
              _light: "{colors.orbital.space.700}",
              _dark: "{colors.orbital.space.400}",
            },
          },
          fg: {
            value: {
              _light: "{colors.orbital.space.500}",
              _dark: "{colors.orbital.space.500}",
            },
          },
          dark: {
            value: {
              _light: "{colors.orbital.space.600}",
              _dark: "{colors.orbital.space.600}",
            },
          },
          darker: {
            value: {
              _light: "{colors.orbital.space.700}",
              _dark: "{colors.orbital.space.700}",
            },
          },
        },
        alert: {
          DEFAULT: {
            value: {
              _light: "{colors.orbital.amber.500}",
              _dark: "{colors.orbital.amber.500}",
            },
          },
          bg: {
            value: {
              _light: "{colors.orbital.amber.50}",
              _dark: "{colors.orbital.amber.950}",
            },
          },
          subtle: {
            value: {
              _light: "{colors.orbital.amber.100}",
              _dark: "{colors.orbital.amber.900}",
            },
          },
          text: {
            value: {
              _light: "{colors.orbital.amber.800}",
              _dark: "{colors.orbital.amber.400}",
            },
          },
          fg: {
            value: {
              _light: "{colors.orbital.amber.500}",
              _dark: "{colors.orbital.amber.400}",
            },
          },
          textDark: {
            value: {
              _light: "{colors.orbital.amber.800}",
              _dark: "{colors.orbital.amber.300}",
            },
          },
        },
        surface: {
          overlay: {
            value: {
              _light: "rgba(248, 250, 252, 0.8)",
              _dark: "rgba(0, 5, 16, 0.8)",
            },
          },
          glass: {
            value: {
              _light: "rgba(255, 255, 255, 0.6)",
              _dark: "rgba(19, 31, 53, 0.4)",
            },
          },
          panel: {
            value: {
              _light: "rgba(255, 255, 255, 0.4)",
              _dark: "rgba(10, 22, 40, 0.6)",
            },
          },
        },
        success: {
          DEFAULT: {
            value: { _light: "#15803D", _dark: "#15803D" },
          },
          bg: {
            value: { _light: "#15803D", _dark: "#15803D" },
          },
        },
        status: {
          muted: {
            value: { _light: "#52525B", _dark: "#52525B" },
          },
        },
      },
      shadows: semanticShadows,
    },
    textStyles,
    layerStyles,
    recipes: {
      button: buttonRecipe,
    },
    keyframes: {
      fadeIn: {
        from: { opacity: 0 },
        to: { opacity: 1 },
      },
      fadeInUp: {
        from: { opacity: 0, transform: "translateY(20px)" },
        to: { opacity: 1, transform: "translateY(0)" },
      },
      pulse: {
        "0%, 100%": { opacity: 1 },
        "50%": { opacity: 0.7 },
      },
      shimmer: {
        "0%": { backgroundPosition: "-200% 0" },
        "100%": { backgroundPosition: "200% 0" },
      },
    },
  },
})
