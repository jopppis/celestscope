export const layerStyles = {
  "glass.subtle": {
    value: {
      bg: "surface.glass",
      borderWidth: "1px",
      borderColor: "accent/20",
      css: {
        backdropFilter: "blur(8px)",
      },
    },
  },
  "glass.strong": {
    value: {
      bg: "surface.panel",
      borderWidth: "1px",
      borderColor: "accent/30",
      css: {
        backdropFilter: "blur(12px)",
      },
    },
  },
  "card.interactive": {
    value: {
      p: 4,
      bg: "bg",
      borderWidth: "1px",
      borderColor: "border",
      transition: "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
      cursor: "pointer",
      _hover: {
        bg: "bg.subtle",
        transform: "translateX(6px)",
        boxShadow: "0 4px 12px rgba(0, 212, 255, 0.2)",
      },
    },
  },
  "card.alert": {
    value: {
      p: 4,
      bg: "alert.bg",
      borderLeftWidth: "4px",
      borderColor: "alert",
      transition: "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
      cursor: "pointer",
      _hover: {
        bg: "alert.subtle",
        transform: "translateX(6px)",
        boxShadow: "0 4px 12px rgba(255, 149, 0, 0.2)",
      },
    },
  },
  "overlay.scene": {
    value: {
      position: "absolute",
      bottom: 0,
      left: 0,
      right: 0,
      p: 2,
      bg: "blackAlpha.700",
      css: {
        backdropFilter: "blur(4px)",
      },
    },
  },
  "bg.radial-accent": {
    value: {
      _before: {
        content: '""',
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        opacity: 0.4,
        pointerEvents: "none",
        bgGradient: {
          base: "radial-gradient(circle at 20% 20%, rgba(0, 212, 255, 0.08), transparent 50%), radial-gradient(circle at 80% 80%, rgba(255, 149, 0, 0.06), transparent 50%)",
          _dark:
            "radial-gradient(circle at 20% 20%, rgba(0, 212, 255, 0.12), transparent 50%), radial-gradient(circle at 80% 80%, rgba(255, 149, 0, 0.08), transparent 50%)",
        },
        zIndex: 0,
      },
    },
  },
}
