// Shapes returned by the claims endpoints (MAIN_PLAN 9.2, camelCase).

export interface TrackerStep {
  step: string
  status: 'DONE' | 'PENDING'
  date: string | null
}

export interface ClaimDocument {
  type: string
  status: string
}

export interface Claim {
  claimNo: string
  status: string
  tracker: TrackerStep[]
  documents: ClaimDocument[]
  // Optional extras the backend may add; the page shows them only when present.
  policyNo?: string
  memberName?: string
  hospital?: string
  admissionDate?: string
  estimate?: number
}

export interface Eligibility {
  eligible: boolean
  payable: number
  reasons: string[]
}

export interface StaffClaim {
  claimNo: string
  customerName: string
  planName: string
  estimate: number
  eligibility: Eligibility | null
  requiredAuthority: 'CLAIMS_OFFICER' | 'SENIOR_CLAIMS_MANAGER'
  status: string
  waitingSince: string
}

// Turn an enum code like DOCUMENTS_COMPLETE into "Documents complete".
export function label(code: string): string {
  const words = code.toLowerCase().replace(/_/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
