import type { AxiosError } from "axios"

export interface ApiErrorBody {
  detail?: string | Array<{ msg: string; loc: string[] }>
}

export class ApiError extends Error {
  public readonly status: number
  public readonly body: ApiErrorBody | unknown
  public readonly statusText: string
  public readonly url: string

  constructor(axiosError: AxiosError) {
    const message = axiosError.message || "Unknown error"
    super(message)
    this.name = "ApiError"
    this.status = axiosError.response?.status ?? 0
    this.statusText = axiosError.response?.statusText ?? ""
    this.body = axiosError.response?.data ?? {}
    this.url = axiosError.config?.url ?? ""
  }

  static isApiError(error: unknown): error is ApiError {
    return error instanceof ApiError
  }

  static fromAxiosError(error: AxiosError): ApiError {
    return new ApiError(error)
  }
}

export const isAxiosError = (error: unknown): error is AxiosError => {
  return (
    typeof error === "object" &&
    error !== null &&
    "isAxiosError" in error &&
    (error as AxiosError).isAxiosError === true
  )
}

export const toApiError = (error: unknown): ApiError | Error => {
  if (error instanceof ApiError) {
    return error
  }
  if (isAxiosError(error)) {
    return new ApiError(error)
  }
  if (error instanceof Error) {
    return error
  }
  return new Error(String(error))
}
