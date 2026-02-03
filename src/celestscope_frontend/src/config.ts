export const config = {
  apiUrl: import.meta.env.VITE_API_URL || "http://localhost:8000",
  appVersion: __APP_VERSION__,
  gitHash: __GIT_HASH__,
  adminEmail: import.meta.env.VITE_ADMIN_EMAIL || "",
  contactEmail: import.meta.env.VITE_CONTACT_EMAIL || "",
}
