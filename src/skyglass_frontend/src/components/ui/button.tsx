import type {
  ButtonProps as ChakraButtonProps,
  ConditionalValue,
} from "@chakra-ui/react"
import {
  AbsoluteCenter,
  Button as ChakraButton,
  Span,
  Spinner,
} from "@chakra-ui/react"
import * as React from "react"

interface ButtonLoadingProps {
  loading?: boolean
  loadingText?: React.ReactNode
}

export interface ButtonProps
  extends Omit<ChakraButtonProps, "variant">,
    ButtonLoadingProps {
  variant?: ConditionalValue<
    | "outline"
    | "solid"
    | "subtle"
    | "surface"
    | "ghost"
    | "plain"
    | "accent"
    | undefined
  >
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(props, ref) {
    const { loading, disabled, loadingText, children, ...rest } = props
    return (
      <ChakraButton
        disabled={loading || disabled}
        ref={ref}
        {...(rest as ChakraButtonProps)}
      >
        {loading && !loadingText ? (
          <>
            <AbsoluteCenter display="inline-flex">
              <Spinner size="inherit" color="inherit" />
            </AbsoluteCenter>
            <Span opacity={0}>{children}</Span>
          </>
        ) : loading && loadingText ? (
          <>
            <Spinner size="inherit" color="inherit" />
            {loadingText}
          </>
        ) : (
          children
        )}
      </ChakraButton>
    )
  }
)
