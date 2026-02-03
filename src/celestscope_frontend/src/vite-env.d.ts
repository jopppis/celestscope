/// <reference types="vite/client" />
/// <reference types="vite-plugin-pwa/client" />

declare const __APP_VERSION__: string
declare const __GIT_HASH__: string

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  readonly VITE_ADMIN_EMAIL: string
  readonly VITE_CONTACT_EMAIL: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
