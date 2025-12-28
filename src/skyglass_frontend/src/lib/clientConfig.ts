import type { AxiosRequestConfig, AxiosResponse } from "axios"
import type { ApiRequestOptions } from "@/client/core/ApiRequestOptions"
import type { OpenAPIConfig } from "@/client/core/OpenAPI"
import { Interceptors } from "@/client/core/OpenAPI"

export const createClientConfig = (
  config: Partial<OpenAPIConfig> = {}
): OpenAPIConfig => ({
  BASE: import.meta.env.VITE_API_URL || "",
  CREDENTIALS: "include",
  ENCODE_PATH: undefined,
  HEADERS: undefined,
  PASSWORD: undefined,
  TOKEN: async (_options: ApiRequestOptions<string>) => {
    return localStorage.getItem("access_token") || ""
  },
  USERNAME: undefined,
  VERSION: "0.1.0",
  WITH_CREDENTIALS: false,
  interceptors: {
    request: new Interceptors<AxiosRequestConfig>(),
    response: new Interceptors<AxiosResponse>(),
  },
  ...config,
})
