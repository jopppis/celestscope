# CelestScope Styling System

This document describes the comprehensive styling system for the CelestScope frontend application. The system centralizes colors, typography, effects, and component styles into reusable theme tokens.

## Overview

The styling system is built on Chakra UI v3's theme configuration and provides:
- **Semantic color tokens** with automatic light/dark mode support
- **Typography presets** for consistent text styling
- **Effect tokens** for blur, transitions, and transforms
- **Shadow presets** with colored glows
- **Layer styles** for complete UI patterns
- **Animation keyframes** for motion effects

## Colors

### Semantic Tokens

Use semantic color tokens for consistency across light/dark modes:

#### Accent (Primary Electric Blue)

```tsx
<Box color="accent">Primary accent text</Box>
<Box bg="accent.subtle">Subtle accent background</Box>
<Box borderColor="accent/20">Border with 20% opacity</Box>
```

Available variants:

- `accent` - Primary electric blue (#00D4FF)
- `accent.subtle` - Lighter/darker variant for backgrounds
- `accent.muted` - Medium variant

#### Secondary (Space Blue)

```tsx
<Box color="secondary">Secondary color text</Box>
<Box bg="secondary.subtle">Subtle secondary background</Box>
```

Available variants:

- `secondary` - Deep blue (#009EE6)
- `secondary.subtle` - Lighter/darker variant

#### Alert (Amber/Orange)

```tsx
<Box bg="alert.bg">Alert background</Box>
<Box borderColor="alert">Alert border</Box>
<Box bg="alert.subtle">Subtle alert background</Box>
```

Available variants:

- `alert` - Warm orange (#FF9500)
- `alert.bg` - Light/dark background for alert panels
- `alert.subtle` - Subtle alert background

#### Surface (Overlays and Glass Effects)

```tsx
<Box bg="surface.overlay">Overlay background</Box>
<Box bg="surface.glass">Glass morphism background</Box>
<Box bg="surface.panel">Panel with transparency</Box>
```

Available variants:

- `surface.overlay` - Semi-transparent overlay (80% opacity)
- `surface.glass` - Glass effect background (60% opacity)
- `surface.panel` - Panel background (40% opacity)

### Direct Color Access

For specific shades, use the orbital color palette directly:

```tsx
<Box color="orbital.electric.500">Electric blue</Box>
<Box bg="orbital.space.100">Light space blue</Box>
<Box borderColor="orbital.amber.700">Dark amber</Box>
```

Available palettes:

- `orbital.electric` (50-900) - Electric blue family
- `orbital.space` (50-950) - Space blue family
- `orbital.amber` (50-950) - Amber/orange family
- `orbital.cyan` (50-900) - Cyan family

## Typography

Apply complete typography presets using `textStyle`:

### Headings

```tsx
<Heading textStyle="heading.hero">
  Your Eyes in Orbit
</Heading>
```

- **heading.hero** - Large hero heading (5xl-8xl), used for landing page heroes
- **heading.section** - Section heading (4xl-6xl), used for major sections
- **heading.page** - Page heading (3xl), used for page titles
- **heading.card** - Card heading (lg), used for card titles

### Labels

```tsx
<Text textStyle="label.section">System Dashboard</Text>
<Text textStyle="label.subsection">Newest imagery</Text>
```

- **label.section** - Uppercase section label with letter spacing
- **label.subsection** - Subsection label without uppercase

### Body Text

```tsx
<Text textStyle="body.large">Real-time satellite monitoring...</Text>
<Text textStyle="body.default">Normal body text</Text>
```

- **body.large** - Large body text (xl-2xl) for hero descriptions
- **body.default** - Default body text (sm)

## Effects

### Blur

Apply backdrop blur using the `css` prop:

```tsx
<Box css={{ backdropFilter: "{blurs.md}" }}>
  Glass morphism content
</Box>
```

Available blur values:

- `{blurs.sm}` - blur(4px)
- `{blurs.md}` - blur(8px)
- `{blurs.lg}` - blur(10px)
- `{blurs.xl}` - blur(12px)
- `{blurs.2xl}` - blur(16px)

### Transitions

```tsx
<Box transition="{transitions.snappy}">
  Smooth transition
</Box>
```

Available transitions:

- `{transitions.base}` - all 0.2s
- `{transitions.smooth}` - all 0.3s
- `{transitions.snappy}` - all 0.3s cubic-bezier(0.4, 0, 0.2, 1)
- `{transitions.slow}` - all 0.5s cubic-bezier(0.4, 0, 0.2, 1)

### Transforms

```tsx
<Box _hover={{ transform: "{transforms.slide-right}" }}>
  Hover to slide right
</Box>
```

Available transforms:

- `{transforms.slide-right}` - translateX(6px)
- `{transforms.slide-left}` - translateX(-6px)
- `{transforms.slide-up}` - translateY(-2px)
- `{transforms.slide-down}` - translateY(2px)
- `{transforms.lift}` - translateY(-4px)
- `{transforms.scale-sm}` - scale(1.02)
- `{transforms.scale-md}` - scale(1.05)

### Shadows

```tsx
<Box boxShadow="glow.accent">Glowing box</Box>
<Box boxShadow="elevation.sm">Elevated box</Box>
```

Available shadows:

- **glow.accent** - Colored glow effect (20px, 30% opacity)
- **glow.accent.strong** - Strong glow (60px, 40% opacity)
- **glow.secondary** - Secondary color glow
- **glow.alert** - Alert color glow
- **elevation.sm** - Small elevation shadow
- **elevation.md** - Medium elevation shadow
- **elevation.lg** - Large elevation shadow

### Animations

```tsx
<Box css={{ animation: "fadeIn 0.5s ease-out" }}>
  Fade in animation
</Box>

<Box css={{ animation: `fadeInUp 0.6s ease-out ${index * 0.1}s backwards` }}>
  Staggered fade in
</Box>
```

Available keyframes:

- **fadeIn** - Fade from opacity 0 to 1
- **fadeInUp** - Fade and slide up from 20px
- **pulse** - Pulse opacity between 1 and 0.7
- **shimmer** - Shimmer effect for loading states

## Layer Styles

Apply complete style presets using `layerStyle`:

### Glass Morphism

```tsx
<Box layerStyle="glass.subtle">
  Subtle glass effect
</Box>

<Box layerStyle="glass.strong">
  Strong glass effect
</Box>
```

Includes background, border, and backdrop blur.

### Interactive Cards

```tsx
<Box layerStyle="card.interactive">
  Interactive card content
</Box>
```

Includes:

- Standard card styling with border
- Smooth transition
- Hover effects (background change, slide right, shadow)

### Alert Cards

```tsx
<Box layerStyle="card.alert">
  Alert card content
</Box>
```

Includes:

- Alert background color
- 4px left accent border
- Hover effects matching the alert theme

### Scene Overlay

```tsx
<Box position="relative">
  <Image src={sceneUrl} />
  <Box layerStyle="overlay.scene">
    <Text>Scene metadata</Text>
  </Box>
</Box>
```

Provides dark overlay with backdrop blur for text over images.

### Background Gradient

```tsx
<Box layerStyle="bg.radial-accent">
  Content with radial gradient background
</Box>
```

Creates ambient radial gradients using accent and alert colors.

## Common Patterns

### Hero Badge

```tsx
<Box
  px={5}
  py={2.5}
  bg="accent/8"
  borderRadius="full"
  borderWidth="1px"
  borderColor="accent/30"
  color="accent"
  textStyle="label.section"
  css={{
    backdropFilter: "{blurs.md}",
    boxShadow: "glow.accent",
  }}
>
  Orbital Intelligence Platform
</Box>
```

### Interactive Panel (Full Custom)

```tsx
<Box
  p={4}
  bg="bg"
  borderWidth="1px"
  borderColor="border"
  transition="{transitions.snappy}"
  cursor="pointer"
  _hover={{
    bg: "bg.subtle",
    transform: "{transforms.slide-right}",
    boxShadow: "0 4px 12px {colors.accent/20}",
  }}
>
  Custom interactive content
</Box>
```

Or use the layer style:

```tsx
<Box layerStyle="card.interactive">
  Interactive content
</Box>
```

### Gradient Text

```tsx
<Heading
  textStyle="heading.hero"
  css={{
    background: "linear-gradient(135deg, #FFFFFF 0%, {colors.orbital.electric.500} 50%, {colors.orbital.cyan.500} 100%)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
    backgroundClip: "text",
    textShadow: "0 0 80px {colors.accent/30}",
  }}
>
  Your Eyes in Orbit
</Heading>
```

### Alert Panel (Full Custom)

```tsx
<Box
  p={4}
  bg="alert.bg"
  borderLeftWidth="4px"
  borderColor="alert"
  transition="{transitions.snappy}"
  cursor="pointer"
  _hover={{
    bg: "alert.subtle",
    transform: "{transforms.slide-right}",
    boxShadow: "0 4px 12px {colors.alert/20}",
  }}
>
  <HStack mb={2}>
    <Icon as={FiAlertTriangle} color="alert" />
    <Text fontWeight="600" color="alert">Alert</Text>
  </HStack>
  <Text fontSize="sm">Alert content here</Text>
</Box>
```

Or use the layer style:

```tsx
<Box layerStyle="card.alert">
  Alert content
</Box>
```

## Migration Guide

When updating existing components to use the new styling system:

### Before (Hardcoded)

```tsx
<Box
  bg="rgba(19, 31, 53, 0.4)"
  borderColor="rgba(0, 212, 255, 0.2)"
  transition="all 0.3s cubic-bezier(0.4, 0, 0.2, 1)"
  css={{
    backdropFilter: "blur(12px)",
    boxShadow: "0 0 30px rgba(0, 212, 255, 0.2)",
  }}
  _hover={{
    transform: "translateY(-4px)",
    bg: "rgba(19, 31, 53, 0.6)",
  }}
>
  Content
</Box>
```

### After (Theme System)

```tsx
<Box layerStyle="glass.strong">
  Content
</Box>
```

Or with custom composition:

```tsx
<Box
  bg="surface.glass"
  borderColor="accent/20"
  transition="{transitions.snappy}"
  css={{
    backdropFilter: "{blurs.xl}",
    boxShadow: "glow.accent.lg",
  }}
  _hover={{
    transform: "{transforms.lift}",
  }}
>
  Content
</Box>
```

## Benefits

1. **No hardcoded values** - All colors, effects, and styles use theme tokens
2. **Automatic dark mode** - Semantic tokens handle light/dark switching
3. **Consistency** - Same effects everywhere from centralized definitions
4. **Developer-friendly** - IDE autocomplete for layer styles and text styles
5. **Maintainable** - Change once in theme, applies everywhere
6. **Type-safe** - TypeScript validates token references

## File Structure

```
src/celestscope_frontend/src/
├── theme.tsx                   # Main theme configuration
└── theme/
    ├── index.ts               # Re-exports all theme modules
    ├── button.recipe.ts       # Button component recipe
    ├── textStyles.ts          # Typography presets
    ├── layerStyles.ts         # Layer style presets
    ├── shadows.ts             # Shadow token definitions
    └── gradients.ts           # Gradient presets
```

## Theme Token Reference Syntax

Chakra UI v3 uses a specific syntax for referencing theme tokens:

- `{colors.accent}` - References theme token
- `{colors.accent/20}` - Applies 20% opacity to the color
- `{blurs.md}` - References custom blur token
- `{transitions.snappy}` - References transition token

## Dark Mode

All semantic tokens automatically adapt to dark mode. When using the color mode toggle:

- `accent` stays the same in both modes (electric blue)
- `accent.subtle` switches from light (100) to dark (900)
- `bg` switches from light gray to dark navy
- `surface.*` tokens use different RGBA values for light/dark

Test your components in both modes to ensure proper contrast and readability.
