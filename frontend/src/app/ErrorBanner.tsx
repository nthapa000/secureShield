// A plain-language error message every page can show.
export function ErrorBanner({ message }: { message: string }) {
  return (
    <p role="alert" className="error-banner">
      {message}
    </p>
  )
}
