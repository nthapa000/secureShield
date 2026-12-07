import type { ReactElement } from 'react'
import { Route, Routes } from 'react-router-dom'
import { ClaimDetailPage } from '../features/claims/ClaimDetailPage'
import { ClaimsPage } from '../features/claims/ClaimsPage'
import { NewClaimPage } from '../features/claims/NewClaimPage'
import { HomePage } from '../features/identity/HomePage'
import { LoginPage } from '../features/identity/LoginPage'
import { ProfilePage } from '../features/identity/ProfilePage'
import { RegisterPage } from '../features/identity/RegisterPage'
import { AdminKnowledgePage } from '../features/knowledge/AdminKnowledgePage'
import { PaymentPage } from '../features/payment/PaymentPage'
import { PaymentResultPage } from '../features/payment/PaymentResultPage'
import { AdminAiPage } from '../features/platform/AdminAiPage'
import { AgentsPage } from '../features/platform/AgentsPage'
import { InboxPage } from '../features/platform/InboxPage'
import { PoliciesPage } from '../features/policies/PoliciesPage'
import { PolicyDetailPage } from '../features/policies/PolicyDetailPage'
import { PolicyPrintPage } from '../features/policies/PolicyPrintPage'
import { ProposalPage } from '../features/proposal/ProposalPage'
import { StaffProposalsPage } from '../features/proposal/StaffProposalsPage'
import { ComparePage } from '../features/quote/ComparePage'
import { PlansPage } from '../features/quote/PlansPage'
import { QuotePage } from '../features/quote/QuotePage'
import { StaffClaimDetailPage } from '../features/staff/StaffClaimDetailPage'
import { StaffClaimsPage } from '../features/staff/StaffClaimsPage'
import { Layout } from './Layout'
import { RequireRole } from './RequireRole'

const CUSTOMER = ['CUSTOMER']
const CLAIMS_STAFF = ['CLAIMS_OFFICER', 'SENIOR_CLAIMS_MANAGER']

// Wrap a page so only the listed roles can open it.
function guard(roles: string[], page: ReactElement) {
  return <RequireRole roles={roles}>{page}</RequireRole>
}

// Every route of the product (MAIN_PLAN 18.1); each page lives in its owner's feature folder.
export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/profile" element={guard(CUSTOMER, <ProfilePage />)} />
        <Route path="/plans" element={<PlansPage />} />
        <Route path="/compare" element={<ComparePage />} />
        <Route path="/quote/:planId" element={<QuotePage />} />
        <Route
          path="/inbox"
          element={guard([...CUSTOMER, ...CLAIMS_STAFF, 'ADMIN'], <InboxPage />)}
        />
        <Route path="/proposal/:quoteRef" element={guard(CUSTOMER, <ProposalPage />)} />
        <Route path="/payment/:proposalId" element={guard(CUSTOMER, <PaymentPage />)} />
        <Route path="/payment/result" element={guard(CUSTOMER, <PaymentResultPage />)} />
        <Route path="/policies" element={guard(CUSTOMER, <PoliciesPage />)} />
        <Route path="/policies/:policyNo" element={guard(CUSTOMER, <PolicyDetailPage />)} />
        <Route path="/policies/:policyNo/print" element={guard(CUSTOMER, <PolicyPrintPage />)} />
        <Route path="/claims" element={guard(CUSTOMER, <ClaimsPage />)} />
        <Route path="/claims/new" element={guard(CUSTOMER, <NewClaimPage />)} />
        <Route path="/claims/:claimNo" element={guard(CUSTOMER, <ClaimDetailPage />)} />
        <Route path="/staff/claims" element={guard(CLAIMS_STAFF, <StaffClaimsPage />)} />
        <Route
          path="/staff/claims/:claimNo"
          element={guard(CLAIMS_STAFF, <StaffClaimDetailPage />)}
        />
        <Route
          path="/staff/agents"
          element={guard(['SENIOR_CLAIMS_MANAGER', 'ADMIN'], <AgentsPage />)}
        />
        <Route path="/staff/proposals" element={guard(['UNDERWRITER'], <StaffProposalsPage />)} />
        <Route path="/admin/ai" element={guard(['ADMIN'], <AdminAiPage />)} />
        <Route path="/admin/knowledge" element={guard(['ADMIN'], <AdminKnowledgePage />)} />
      </Route>
    </Routes>
  )
}
