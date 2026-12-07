// Shapes returned by the plans and quote endpoints (MAIN_PLAN 9.2).
export interface PlanItem {
  planId: string
  planName: string
  insurer: string
  popular: boolean
  annualPremium: number | null
  rated: boolean
  notRatedReason: string | null
  features: {
    roomRent: string
    copayPct: number
    pedWaitMonths: number
    restoration: string
    maternity: string
    cashlessHospitals: number
    claimSettlementPct: number
  }
}

export interface Breakdown {
  planId: string
  coverAmount: number
  familyType: string
  eldestAge: number
  basePremium: number
  familyFactor: string
  ageFactor: string
  planPremium: number
  discountPct: string
  discount: number
  addons: { code: string; name: string; price: number }[]
  addonsTotal: number
  taxRatePct: string
  taxes: number
  totalPayable: number
  monthlyEquivalent: number
  ratingVersion: string
}

export interface SavedQuote extends Breakdown {
  quoteRef: string
  validTill: string
}

export const COVERS = [500000, 1000000, 2000000]
export const ADDONS = [
  { code: 'CRITICAL_ILLNESS', label: 'Critical illness' },
  { code: 'PERSONAL_ACCIDENT', label: 'Personal accident' },
  { code: 'OPD', label: 'Outpatient (OPD)' },
]
const RELATION_BY_INDEX = ['self', 'spouse', 'son', 'daughter']

// Read members and cover from the page URL ("self:35,spouse:33&cover=1000000").
export function readSearch(params: URLSearchParams) {
  return { members: params.get('members') ?? '', cover: Number(params.get('cover') ?? 1000000) }
}

// Turn "self:35,son:6" into the API body shape.
export function membersBody(members: string) {
  return members
    .split(',')
    .filter(Boolean)
    .map((item) => {
      const [relation, age] = item.split(':')
      return { relation, age: Number(age) }
    })
}

export { RELATION_BY_INDEX }
