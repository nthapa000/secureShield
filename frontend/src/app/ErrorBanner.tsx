// A plain-language error message every page can show.
export function ErrorBanner({ message }: { message: string }) {
  return (
    <p role="alert" style={{ color: '#b00020' }}>
      {message}
    </p>
  )
}
