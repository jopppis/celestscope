import { Box } from "@chakra-ui/react"
import { useEffect, useRef } from "react"

export default function BackgroundEffects() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext("2d")
    if (!ctx) return

    const stars: Array<{
      x: number
      y: number
      size: number
      opacity: number
      speed: number
    }> = []

    // Initialize stars (positions will be set correctly after resize)
    for (let i = 0; i < 200; i++) {
      stars.push({
        x: 0,
        y: 0,
        size: Math.random() * 2,
        opacity: Math.random(),
        speed: Math.random() * 0.5 + 0.1,
      })
    }

    let animationFrameId: number

    const animate = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height)

      stars.forEach((star) => {
        ctx.fillStyle = `rgba(0, 212, 255, ${star.opacity})`
        ctx.beginPath()
        ctx.arc(star.x, star.y, star.size, 0, Math.PI * 2)
        ctx.fill()

        star.opacity += (Math.random() - 0.5) * 0.02
        star.opacity = Math.max(0.1, Math.min(1, star.opacity))

        star.y += star.speed
        if (star.y > canvas.height) {
          star.y = 0
          star.x = Math.random() * canvas.width
        }
      })

      animationFrameId = requestAnimationFrame(animate)
    }

    // Use requestAnimationFrame to avoid synchronous layout thrashing on mount
    requestAnimationFrame(() => {
      if (!canvas) return
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight

      // Randomize star positions now that we have dimensions
      stars.forEach((star) => {
        star.x = Math.random() * canvas.width
        star.y = Math.random() * canvas.height
      })

      animate()
    })

    const handleResize = () => {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
    }

    window.addEventListener("resize", handleResize)

    return () => {
      cancelAnimationFrame(animationFrameId)
      window.removeEventListener("resize", handleResize)
    }
  }, [])

  return (
    <>
      <canvas
        ref={canvasRef}
        style={{
          position: "fixed",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
          zIndex: 0,
          pointerEvents: "none",
        }}
      />
      <Box
        position="fixed"
        top="0"
        left="0"
        right="0"
        bottom="0"
        zIndex="0"
        pointerEvents="none"
        css={{
          background: `
            radial-gradient(ellipse 100% 60% at 50% 0%, rgba(0, 212, 255, 0.12) 0%, transparent 50%),
            radial-gradient(ellipse 80% 50% at 50% 100%, rgba(0, 158, 230, 0.08) 0%, transparent 60%),
            radial-gradient(ellipse 60% 40% at 20% 50%, rgba(0, 255, 245, 0.06) 0%, transparent 70%),
            radial-gradient(ellipse 50% 35% at 80% 50%, rgba(0, 212, 255, 0.05) 0%, transparent 70%),
            linear-gradient(180deg, rgba(0, 5, 16, 0) 0%, rgba(0, 5, 16, 0.3) 50%, rgba(0, 5, 16, 0.6) 100%)
          `,
        }}
      />
      <Box
        position="fixed"
        top="0"
        left="0"
        right="0"
        height="2px"
        bg="linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.4), rgba(0, 255, 245, 0.3), rgba(0, 212, 255, 0.4), transparent)"
        opacity="0.4"
        zIndex="0"
        pointerEvents="none"
        css={{
          boxShadow: "0 0 30px rgba(0, 212, 255, 0.3)",
        }}
      />
    </>
  )
}
