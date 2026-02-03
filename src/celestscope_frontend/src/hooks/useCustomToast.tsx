"use client"

import { FiX } from "react-icons/fi"
import { ApiError } from "@/client"
import { toaster } from "@/components/ui/toaster"

const useCustomToast = () => {
  const showSuccessToast = (description: string) => {
    const toastId = toaster.create({
      title: "Success!",
      description,
      type: "success",
      duration: 5000,
      action: {
        label: (<FiX />) as any,
        onClick: () => toaster.remove(toastId),
      },
    })
  }

  const showErrorToast = (description: string | Error) => {
    let errorMessage = description

    if (description instanceof ApiError) {
      const errorBody = description.body as { detail?: string }

      switch (description.status) {
        case 400:
          errorMessage = "Invalid request. Please check your input."
          break
        case 401:
          errorMessage = "You are not authenticated. Please log in."
          break
        case 403:
          errorMessage = "You don't have permission to perform this action."
          break
        case 404:
          errorMessage = "The requested resource was not found."
          break
        case 409:
          errorMessage = "This operation conflicts with existing data."
          break
        case 422:
          errorMessage =
            errorBody?.detail || "Validation error. Please check your input."
          break
        case 429:
          errorMessage = "Too many requests. Please try again later."
          break
        case 500:
          errorMessage = "Server error. Please try again later."
          break
        case 503:
          errorMessage = "Service unavailable. Please try again later."
          break
        default:
          errorMessage =
            errorBody?.detail ||
            description.message ||
            "An unexpected error occurred."
      }
    } else if (description instanceof Error) {
      if (description.message.includes("fetch")) {
        errorMessage = "Network error. Please check your connection."
      } else {
        errorMessage = description.message
      }
    }

    const toastId = toaster.create({
      title: "Error",
      description: String(errorMessage),
      type: "error",
      duration: 7000,
      action: {
        label: (<FiX />) as any,
        onClick: () => toaster.remove(toastId),
      },
    })
  }

  return { showSuccessToast, showErrorToast }
}

export default useCustomToast
