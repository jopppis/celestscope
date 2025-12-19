import { defineRecipe } from "@chakra-ui/react"

export const buttonRecipe = defineRecipe({
  base: {
    fontWeight: "bold",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    colorPalette: "green",
  },
  variants: {
    variant: {
      ghost: {
        bg: "transparent",
        _hover: {
          bg: { _light: "green.50", _dark: "whiteAlpha.100" },
        },
      },
      accent: {
        bg: "orbital.electric.500",
        color: "gray.950",
        fontWeight: "700",
        fontFamily: "heading",
        letterSpacing: "wide",
        boxShadow: "glow.accent",
        _hover: {
          bg: "orbital.cyan.500",
          transform: "translateY(-1px)",
        },
      },
    },
  },
})
