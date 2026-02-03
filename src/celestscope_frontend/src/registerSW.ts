import { registerSW } from "virtual:pwa-register"

export const updateSW = registerSW({
  onNeedRefresh() {
    console.log("New content available, please refresh.")
  },
  onOfflineReady() {
    console.log("App ready to work offline")
  },
  onRegistered(registration) {
    console.log("Service Worker registered:", registration)
  },
  onRegisterError(error) {
    console.error("Service Worker registration error:", error)
  },
})
