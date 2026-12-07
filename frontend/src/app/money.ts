const inrFormat = new Intl.NumberFormat('en-IN')

// Show whole rupees with Indian digit grouping, e.g. formatInr(125000) -> "Rs 1,25,000".
export function formatInr(amount: number): string {
  return `Rs ${inrFormat.format(amount)}`
}
