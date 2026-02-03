import { createListCollection } from "@chakra-ui/react"
import type { ApiError } from "./client"
import { toaster } from "./components/ui/toaster"

export const emailPattern = {
  value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
  message: "Invalid email address",
}

export const namePattern = {
  value: /^[A-Za-z\s\u00C0-\u017F]{1,30}$/,
  message: "Invalid name",
}

export const passwordRules = (isRequired = true) => {
  const rules: any = {
    minLength: {
      value: 8,
      message: "Password must be at least 8 characters",
    },
  }

  if (isRequired) {
    rules.required = "Password is required"
  }

  return rules
}

export const confirmPasswordRules = (
  getValues: () => any,
  isRequired = true
) => {
  const rules: any = {
    validate: (value: string) => {
      const password = getValues().password || getValues().new_password
      return value === password ? true : "The passwords do not match"
    },
  }

  if (isRequired) {
    rules.required = "Password confirmation is required"
  }

  return rules
}

export const handleError = (err: ApiError | Error) => {
  let errorMessage = "Something went wrong."

  if ("body" in err && err.body) {
    const errDetail = (err.body as any)?.detail
    errorMessage = errDetail || "Something went wrong."
    if (Array.isArray(errDetail) && errDetail.length > 0) {
      errorMessage = errDetail[0].msg
    }
  } else if (err instanceof Error) {
    errorMessage = err.message
  }

  toaster.create({
    title: "Error",
    description: errorMessage,
    type: "error",
    duration: 7000,
  })
}

export const roleCollection = createListCollection({
  items: [
    { value: "FREE", label: "Free" },
    { value: "PRO", label: "Pro" },
    { value: "ENTERPRISE", label: "Enterprise" },
    { value: "ADMIN", label: "Admin" },
  ],
})

const NAV_STACK_KEY = "celestscope_nav_stack"
const MAX_STACK_SIZE = 10

interface NavStackEntry {
  pathname: string
  search: string
  timestamp: number
}

const getNavStack = (): NavStackEntry[] => {
  try {
    const stored = sessionStorage.getItem(NAV_STACK_KEY)
    if (!stored) return []
    return JSON.parse(stored)
  } catch {
    return []
  }
}

const saveNavStack = (stack: NavStackEntry[]): void => {
  try {
    sessionStorage.setItem(NAV_STACK_KEY, JSON.stringify(stack))
  } catch {
    // Ignore storage errors
  }
}

export const pushToNavStack = (): void => {
  const pathname = window.location.pathname
  const searchParams = new URLSearchParams(window.location.search)
  const cleanSearch = searchParams.toString()

  const currentEntry: NavStackEntry = {
    pathname,
    search: cleanSearch,
    timestamp: Date.now(),
  }

  const stack = getNavStack()

  // Don't push if it's the same as the last entry
  const lastEntry = stack[stack.length - 1]
  if (
    lastEntry &&
    lastEntry.pathname === currentEntry.pathname &&
    lastEntry.search === currentEntry.search
  ) {
    return
  }

  stack.push(currentEntry)

  // Limit stack size
  if (stack.length > MAX_STACK_SIZE) {
    stack.shift()
  }

  saveNavStack(stack)
}

export const popFromNavStack = (): string | null => {
  const stack = getNavStack()
  if (stack.length === 0) return null

  const entry = stack.pop()!
  saveNavStack(stack)

  const url = entry.search
    ? `${entry.pathname}?${entry.search}`
    : entry.pathname
  return url
}

export const peekNavStack = (): string | null => {
  const stack = getNavStack()
  if (stack.length === 0) return null

  const entry = stack[stack.length - 1]
  const url = entry.search
    ? `${entry.pathname}?${entry.search}`
    : entry.pathname
  return url
}

export const clearNavStack = (): void => {
  sessionStorage.removeItem(NAV_STACK_KEY)
}
