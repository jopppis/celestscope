import { useColorMode } from "@/components/ui/color-mode"
import "altcha"
import { useEffect, useRef } from "react"

interface CaptchaProps {
  onVerified: (payload: string) => void
  onError?: (error: Error) => void
  onExpire?: () => void // Called when challenge expires or needs to be redone
}

/**
 * ALTCHA CAPTCHA component using proof-of-work verification.
 * European, GDPR-compliant alternative to reCAPTCHA/hCaptcha.
 */
export function Captcha({ onVerified, onError, onExpire }: CaptchaProps) {
  const widgetRef = useRef<HTMLElement | null>(null)
  const { colorMode } = useColorMode()

  useEffect(() => {
    const widget = widgetRef.current
    if (!widget) return

    const handleVerified = (event: Event) => {
      const customEvent = event as CustomEvent<{ payload: string }>
      if (customEvent.detail?.payload) {
        onVerified(customEvent.detail.payload)
      }
    }

    const handleError = (event: Event) => {
      const customEvent = event as CustomEvent<{ error: Error }>
      if (onError && customEvent.detail?.error) {
        onError(customEvent.detail.error)
      }
    }

    const handleStateChange = (event: Event) => {
      const customEvent = event as CustomEvent<{ state: string }>
      const state = customEvent.detail?.state
      // Reset when challenge expires or restarts
      if (state === "expired") {
        onExpire?.()
      }
    }

    widget.addEventListener("verified", handleVerified)
    widget.addEventListener("error", handleError)
    widget.addEventListener("statechange", handleStateChange)

    return () => {
      widget.removeEventListener("verified", handleVerified)
      widget.removeEventListener("error", handleError)
      widget.removeEventListener("statechange", handleStateChange)
    }
  }, [onVerified, onError, onExpire])

  const challengeUrl = `${import.meta.env.VITE_API_URL || ""}/api/v1/captcha/challenge`

  return (
    <altcha-widget
      ref={widgetRef as React.RefObject<HTMLElement>}
      challengeurl={challengeUrl}
      hidelogo
      hidefooter
      auto="onload"
      style={{
        "--altcha-max-width": "100%",
        ...(colorMode === "dark"
          ? {
              "--altcha-color-base": "#1a202c",
              "--altcha-color-text": "#e2e8f0",
              "--altcha-color-border": "#4a5568",
              "--altcha-color-border-focus": "#805ad5",
            }
          : {}),
      }}
    />
  )
}
