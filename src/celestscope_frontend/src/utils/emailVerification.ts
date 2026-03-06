interface EmailVerificationAttempt {
  token: string
  previousToken: string | null
}

export const shouldAttemptEmailVerification = ({
  token,
  previousToken,
}: EmailVerificationAttempt): boolean =>
  token.length > 0 && token !== previousToken
