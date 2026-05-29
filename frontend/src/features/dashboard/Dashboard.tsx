import * as React from "react"
import { AlertTriangle, CheckCircle2, Clock3, DollarSign, ListChecks, ShieldAlert } from "lucide-react"
import { Link } from "react-router-dom"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/common/Card"
import { StatCard } from "@/components/common/StatCard"
import { StatusBadge } from "@/components/common/StatusBadge"
import { claimService, type ClaimListItem, type ClaimStatsResponse } from "@/services/api/claims"

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value)
}

export function Dashboard() {
  const [stats, setStats] = React.useState<ClaimStatsResponse | null>(null)
  const [recentClaims, setRecentClaims] = React.useState<ClaimListItem[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState("")

  React.useEffect(() => {
    let isMounted = true

    const loadData = async () => {
      setLoading(true)
      setError("")
      try {
        const [statsResponse, claimsResponse] = await Promise.all([
          claimService.getStats("today"),
          claimService.listClaims({ page: 1, page_size: 5, sort_by: "submitted_at", sort_order: "desc" }),
        ])

        if (!isMounted) return
        setStats(statsResponse)
        setRecentClaims(claimsResponse?.items ?? [])
      } catch (err) {
        if (!isMounted) return
        console.error("Dashboard fetch error:", err)
        setError("Unable to load dashboard data. Please try again.")
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    void loadData()

    return () => {
      isMounted = false
    }
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Operational Dashboard</h2>
        <p className="text-sm text-white/60 mt-1">Live claim metrics for today.</p>
      </div>

      {error ? (
        <Card className="bg-red-500/10 border-red-500/30">
          <CardContent className="p-4 text-sm text-red-200">{error}</CardContent>
        </Card>
      ) : null}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <StatCard
          label="Total Claims"
          value={loading || !stats ? "--" : String(stats.total_claims ?? 0)}
          helper="Submitted today"
          icon={ListChecks}
        />
        <StatCard
          label="Pending Review"
          value={loading || !stats ? "--" : String(stats.pending_review ?? 0)}
          helper="Needs manual attention"
          icon={Clock3}
        />
        <StatCard
          label="Fraud Alerts"
          value={loading || !stats ? "--" : String(stats.fraud_alerts ?? 0)}
          helper="Claims with fraud indicators"
          icon={ShieldAlert}
        />
        <StatCard
          label="Approval Rate"
          value={loading || !stats ? "--" : `${(stats.approval_rate ?? 0).toFixed(1)}%`}
          helper="Completed claims"
          icon={CheckCircle2}
        />
        <StatCard
          label="Avg Processing"
          value={loading || !stats ? "--" : `${(stats.avg_processing_time_seconds ?? 0).toFixed(1)}s`}
          helper="Submission to decision"
          icon={AlertTriangle}
        />
        <StatCard
          label="Total Payout"
          value={loading || !stats ? "--" : formatCurrency(stats.total_payout ?? 0)}
          helper="Approved claims today"
          icon={DollarSign}
        />
      </div>

      <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
          <CardDescription className="text-white/60">Latest claims across the pipeline.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {loading ? <p className="text-sm text-white/50">Loading recent claims...</p> : null}
          {!loading && (!recentClaims || recentClaims.length === 0) ? (
            <p className="text-sm text-white/50">No claims found for this period.</p>
          ) : null}
          {!loading
            ? recentClaims?.map((claim) => (
                <div
                  key={claim.claim_id}
                  className="rounded-lg border border-white/10 bg-white/[0.01] px-4 py-3 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-white truncate">{claim.claim_id}</p>
                    <p className="text-xs text-white/60 truncate">
                      {claim.policy_number} • {claim.claim_type.toUpperCase()}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <StatusBadge status={claim.normalized_status || claim.decision || claim.status} />
                    <Link
                      to={`/claim/${claim.claim_id}`}
                      className="text-xs text-indigo-300 hover:text-indigo-200 transition-colors"
                    >
                      View
                    </Link>
                  </div>
                </div>
              ))
            : null}
        </CardContent>
      </Card>
    </div>
  )
}
