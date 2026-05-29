import * as React from "react"
import { Link } from "react-router-dom"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/common/Card"
import { claimService, type ClaimListItem } from "@/services/api/claims"

export function AuditLog() {
  const [claims, setClaims] = React.useState<ClaimListItem[]>([])
  const [loading, setLoading] = React.useState(true)

  React.useEffect(() => {
    let isMounted = true

    const loadClaims = async () => {
      try {
        const response = await claimService.listClaims({ page: 1, page_size: 20, sort_by: "submitted_at", sort_order: "desc" })
        if (!isMounted) return
        setClaims(response?.items ?? [])
      } catch (err) {
        if (!isMounted) return
        console.error("AuditLog fetch error:", err)
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    void loadClaims()

    return () => {
      isMounted = false
    }
  }, [])

  return (
    <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
      <CardHeader>
        <CardTitle>Audit Log</CardTitle>
        <CardDescription className="text-white/60">
          Claim-centric trace entry point. Select a claim to inspect full execution details.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {loading ? <p className="text-sm text-white/50">Loading claims...</p> : null}
        {!loading && (!claims || claims.length === 0) ? (
          <p className="text-sm text-white/50">No claims available.</p>
        ) : null}
        {!loading && claims
          ? claims.map((claim) => (
              <div
                key={claim.claim_id}
                className="rounded-lg border border-white/10 bg-white/[0.01] px-4 py-3 flex items-center justify-between gap-3"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{claim.claim_id}</p>
                  <p className="text-xs text-white/60">
                    {claim.policy_number} • {claim.claim_type.toUpperCase()} • {claim.submitted_at ? new Date(claim.submitted_at).toLocaleString() : "--"}
                  </p>
                </div>
                <Link to={`/claim/${claim.claim_id}`} className="text-xs text-indigo-300 hover:text-indigo-200 transition-colors">
                  Open Trace
                </Link>
              </div>
            ))
          : null}
      </CardContent>
    </Card>
  )
}
