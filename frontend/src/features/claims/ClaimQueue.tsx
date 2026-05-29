import * as React from "react"
import { Link } from "react-router-dom"
import { ArrowDownAZ, ArrowUpAZ } from "lucide-react"
import { useSearchParams } from "react-router-dom"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/common/Card"
import { Button } from "@/components/common/Button"
import { Input } from "@/components/common/Input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/common/Table"
import { StatusBadge } from "@/components/common/StatusBadge"
import { claimService, type ClaimListItem } from "@/services/api/claims"

const quickFilters = [
  { id: "all", label: "All" },
  { id: "fraud", label: "Fraud" },
  { id: "needs_review", label: "Needs Review" },
  { id: "processing", label: "Processing" },
] as const

type QuickFilter = (typeof quickFilters)[number]["id"]
type SortField = "submitted_at" | "claim_amount" | "status" | "fraud_indicators_count"

function urgencyRank(claim: ClaimListItem) {
  if ((claim.fraud_indicators_count ?? 0) > 0) return 1
  if ((claim.normalized_status || "").toLowerCase() === "needs_review") return 2
  if (claim.reviewer_disagreement) return 3
  if ((claim.claim_amount ?? 0) > 10000) return 4
  return 5
}

export function ClaimQueue() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [claims, setClaims] = React.useState<ClaimListItem[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState("")
  const [totalPages, setTotalPages] = React.useState(1)
  const [selectedIds, setSelectedIds] = React.useState<Set<string>>(new Set())

  const activeFilter = (searchParams.get("filter") as QuickFilter | null) ?? "all"
  const q = searchParams.get("q") ?? ""
  const page = Number(searchParams.get("page") ?? "1")
  const sortBy = (searchParams.get("sort_by") as SortField | null) ?? "submitted_at"
  const sortOrder = (searchParams.get("sort_order") as "asc" | "desc" | null) ?? "desc"

  const updateSearchParam = React.useCallback(
    (updates: Record<string, string | null>) => {
      const next = new URLSearchParams(searchParams)
      Object.entries(updates).forEach(([key, value]) => {
        if (!value) {
          next.delete(key)
        } else {
          next.set(key, value)
        }
      })
      setSearchParams(next)
    },
    [searchParams, setSearchParams]
  )

  const toggleSort = (field: SortField) => {
    const nextOrder = sortBy === field && sortOrder === "asc" ? "desc" : "asc"
    updateSearchParam({ sort_by: field, sort_order: nextOrder, page: "1" })
  }

  React.useEffect(() => {
    let isMounted = true

    const loadClaims = async () => {
      setLoading(true)
      setError("")
      try {
        const response = await claimService.listClaims({
          page,
          page_size: 12,
          q: q || undefined,
          status: activeFilter === "needs_review" || activeFilter === "processing" ? activeFilter : undefined,
          has_fraud: activeFilter === "fraud" ? true : undefined,
          sort_by: sortBy,
          sort_order: sortOrder,
        })
        if (!isMounted) return

        const sorted = [...(response?.items ?? [])].sort((a, b) => urgencyRank(a) - urgencyRank(b))
        setClaims(sorted)
        setTotalPages(Math.max(response?.meta?.total_pages ?? 1, 1))
      } catch (err) {
        if (!isMounted) return
        console.error("ClaimQueue fetch error:", err)
        setError("Unable to load review queue.")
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
  }, [activeFilter, page, q, sortBy, sortOrder])

  const allSelected = claims && claims.length > 0 && claims.every((claim) => selectedIds.has(claim.claim_id))

  const toggleAll = () => {
    if (allSelected) {
      setSelectedIds(new Set())
      return
    }
    setSelectedIds(new Set(claims?.map((claim) => claim.claim_id) ?? []))
  }

  const toggleOne = (claimId: string) => {
    setSelectedIds((current) => {
      const next = new Set(current)
      if (next.has(claimId)) {
        next.delete(claimId)
      } else {
        next.add(claimId)
      }
      return next
    })
  }

  const sortIcon = (field: SortField) => {
    if (sortBy !== field) {
      return <ArrowDownAZ className="h-3.5 w-3.5 text-white/35" />
    }
    return sortOrder === "asc" ? (
      <ArrowUpAZ className="h-3.5 w-3.5 text-white/70" />
    ) : (
      <ArrowDownAZ className="h-3.5 w-3.5 text-white/70" />
    )
  }

  return (
    <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
      <CardHeader className="space-y-4">
        <CardTitle>Review Queue</CardTitle>
        <div className="flex flex-col md:flex-row md:items-center gap-3">
          <Input
            value={q}
            onChange={(event) => updateSearchParam({ q: event.target.value || null, page: "1" })}
            placeholder="Search claim id, policy, description"
            className="md:w-[320px] border-white/15 placeholder:text-white/40"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {quickFilters.map((filter) => (
            <Button
              key={filter.id}
              size="sm"
              variant={activeFilter === filter.id ? "default" : "outline"}
              onClick={() => updateSearchParam({ filter: filter.id, page: "1" })}
            >
              {filter.label}
            </Button>
          ))}
        </div>
      </CardHeader>
      <CardContent>
        {error ? <p className="text-sm text-red-300 mb-3">{error}</p> : null}
        <div className="rounded-lg border border-white/10 overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-[50px]">
                  <input
                    type="checkbox"
                    aria-label="Select all claims"
                    checked={allSelected}
                    onChange={toggleAll}
                    className="h-4 w-4 rounded border-white/30 bg-transparent"
                  />
                </TableHead>
                <TableHead>Claim</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("fraud_indicators_count")}>
                    Fraud {sortIcon("fraud_indicators_count")}
                  </button>
                </TableHead>
                <TableHead>
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("status")}>
                    Status {sortIcon("status")}
                  </button>
                </TableHead>
                <TableHead>
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("claim_amount")}>
                    Amount {sortIcon("claim_amount")}
                  </button>
                </TableHead>
                <TableHead className="text-right">Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-white/50 py-8">
                    Loading queue...
                  </TableCell>
                </TableRow>
              ) : !claims || claims.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-white/50 py-8">
                    No claims in this filter.
                  </TableCell>
                </TableRow>
              ) : (
                claims?.map((claim) => (
                  <TableRow key={claim.claim_id}>
                    <TableCell>
                      <input
                        type="checkbox"
                        aria-label={`Select ${claim.claim_id}`}
                        checked={selectedIds.has(claim.claim_id)}
                        onChange={() => toggleOne(claim.claim_id)}
                        className="h-4 w-4 rounded border-white/30 bg-transparent"
                      />
                    </TableCell>
                    <TableCell>
                      <p className="text-white font-medium">{claim.claim_id}</p>
                      <p className="text-xs text-white/60">{claim.policy_number}</p>
                    </TableCell>
                    <TableCell className="uppercase text-xs tracking-wide text-white/70">{claim.claim_type}</TableCell>
                    <TableCell className="text-white/70">
                      {(claim.fraud_indicators_count ?? 0) > 0
                        ? `${claim.fraud_indicators_count} flag(s)`
                        : "Clean"}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={claim.normalized_status || claim.decision || claim.status} />
                    </TableCell>
                    <TableCell className="text-white/70">${(claim.claim_amount ?? 0).toLocaleString()}</TableCell>
                    <TableCell className="text-right">
                      <Link to={`/claim/${claim.claim_id}`} className="text-indigo-300 text-sm hover:text-indigo-200">
                        Open
                      </Link>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>

        <div className="flex items-center justify-between mt-4">
          <p className="text-xs text-white/60">Page {page} of {totalPages}</p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => updateSearchParam({ page: String(Math.max(page - 1, 1)) })}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => updateSearchParam({ page: String(Math.min(page + 1, totalPages)) })}
            >
              Next
            </Button>
          </div>
        </div>

        {selectedIds.size > 0 ? (
          <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 rounded-xl border border-white/10 bg-black/60 backdrop-blur-xl px-4 py-3 flex items-center gap-3">
            <span className="text-sm text-white/70">{selectedIds.size} selected</span>
            <Button size="sm" disabled className="bg-emerald-700/80 hover:bg-emerald-700/80">Bulk Approve</Button>
            <Button size="sm" variant="outline" disabled>Bulk Escalate</Button>
            <Button size="sm" variant="ghost" onClick={() => setSelectedIds(new Set())}>Clear</Button>
          </div>
        ) : null}
      </CardContent>
    </Card>
  )
}
