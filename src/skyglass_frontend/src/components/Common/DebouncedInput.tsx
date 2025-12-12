import { useDebounce } from "@/hooks/useDebounce"
import { Input } from "@chakra-ui/react"
import { useEffect, useState } from "react"

interface DebouncedInputProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  delay?: number
  maxW?: string
  size?: "xs" | "sm" | "md" | "lg"
}

export function DebouncedInput({
  value,
  onChange,
  placeholder,
  delay = 300,
  maxW = "250px",
  size = "sm",
}: DebouncedInputProps) {
  const [localValue, setLocalValue] = useState(value)
  const debouncedValue = useDebounce(localValue, delay)

  // Sync debounced value to parent
  useEffect(() => {
    if (debouncedValue !== value) {
      onChange(debouncedValue)
    }
  }, [debouncedValue, value, onChange])

  // Sync external changes back to local state
  useEffect(() => {
    setLocalValue(value)
  }, [value])

  return (
    <Input
      placeholder={placeholder}
      value={localValue}
      onChange={(e) => setLocalValue(e.target.value)}
      maxW={maxW}
      size={size}
    />
  )
}
