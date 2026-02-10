import { useRegisterSW } from "virtual:pwa-register/react"
import { useEffect } from "react"
import { toaster } from "./ui/toaster"

export function ReloadPrompt() {
  const {
    needRefresh: [needRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegistered(r) {
      console.log(`SW Registered: ${r}`)
    },
    onRegisterError(error) {
      console.log("SW registration error", error)
    },
  })

  useEffect(() => {
    if (needRefresh) {
      toaster.create({
        title: "New version available",
        description: "Click Reload to update.",
        type: "info",
        duration: 999999, // Keep it visible until action
        action: {
          label: "Reload",
          onClick: () => updateServiceWorker(true),
        },
        meta: {
          closable: true,
        },
      })
    }
  }, [needRefresh, updateServiceWorker])

  return null
}
