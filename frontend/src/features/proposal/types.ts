// Shapes returned by the Track B endpoints (MAIN_PLAN 9.2, 12a.3).
import type { Breakdown } from '../quote/types'

export interface SavedQuote extends Breakdown {
  quoteRef: string
  validTill: string
  expired: boolean
}

export interface Proposal {
  proposalId: string
  status: 'ACCEPTED' | 'REFERRED' | 'DECLINED'
  reasons: { rule: string; member: string | null; message: string }[]
  checks: { rule: string; passed: boolean; message: string }[]
  canPay: boolean
  totalPayable: number
  quoteRef: string
  planId: string
  coverAmount: number
}

export interface IssuedPolicy {
  policyNo: string
  startDate: string
  endDate: string
  freeLookEnd: string
}

export interface PaymentResult {
  paymentId: string
  status: 'SUCCEEDED' | 'FAILED'
  amount: number
  method: string
  gatewayRef: string | null
  failureReason: string | null
  policy: IssuedPolicy | null
}

export interface Policy {
  policyNo: string
  planId: string
  planName: string
  insurer: string
  coverAmount: number
  startDate: string
  endDate: string
  coverSince: string
  premiumPaid: number
  members: { relation: string; fullName: string; dob: string | null }[]
  status: 'STARTS_ON' | 'ACTIVE' | 'GRACE' | 'EXPIRED' | 'CANCELLED'
  statusLabel: string
  freeLookEnd: string
  canCancel: boolean
  wordingVersion: string
  renewal: {
    daysToRenewal: number
    reminderDate: string
    renewNowAvailable: boolean
    graceEnd: string
  }
  nominee: { name: string; relationship: string; sharePct: number } | null
  issuedOn: string | null
}

export interface CancelResult {
  policyNo: string
  status: string
  cancelledOn: string
  daysInForce: number
  premiumPaid: number
  riskPremium: number
  refund: number
  refundReason: string
}

// Members implied by the family type of a quote (the quote stores relations, not names).
export function relationsFor(familyType: string): string[] {
  const relations: Record<string, string[]> = {
    '1A': ['self'],
    '2A': ['self', 'spouse'],
    '2A1C': ['self', 'spouse', 'son'],
    '2A2C': ['self', 'spouse', 'son', 'daughter'],
  }
  return relations[familyType] ?? ['self']
}

// "2026-11-26" -> "26 Nov 2026"
export function showDate(iso: string): string {
  return new Date(`${iso}T00:00:00`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}
