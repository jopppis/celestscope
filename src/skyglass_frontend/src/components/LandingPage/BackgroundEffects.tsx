import { Box } from "@chakra-ui/react"

export default function BackgroundEffects() {
  return (
    <>
      <Box
        position="absolute"
        inset="0"
        opacity="0.12"
        css={{
          backgroundImage: `
            linear-gradient(to right, rgba(52, 211, 153, 0.1) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(52, 211, 153, 0.1) 1px, transparent 1px)
          `,
          backgroundSize: "60px 60px",
          animation: "gridMove 20s linear infinite",
          "@keyframes gridMove": {
            "0%": { transform: "translate(0, 0)" },
            "100%": { transform: "translate(60px, 60px)" },
          },
        }}
      />

      <Box
        position="absolute"
        top="-20%"
        right="-10%"
        w="800px"
        h="800px"
        borderRadius="full"
        bg="#34D399"
        filter="blur(120px)"
        opacity="0.15"
        css={{
          animation: "float 15s ease-in-out infinite",
          "@keyframes float": {
            "0%, 100%": { transform: "translate(0, 0)" },
            "50%": { transform: "translate(-50px, 50px)" },
          },
        }}
      />

      <Box
        position="absolute"
        bottom="-20%"
        left="-10%"
        w="700px"
        h="700px"
        borderRadius="full"
        bg="#F59E0B"
        filter="blur(120px)"
        opacity="0.15"
        css={{
          animation: "float 18s ease-in-out infinite reverse",
        }}
      />
    </>
  )
}
