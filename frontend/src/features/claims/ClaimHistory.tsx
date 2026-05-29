import * as React from "react"
import { Link } from "react-router-dom"
import { ArrowDownAZ, ArrowUpAZ } from "lucide-react"
import { useSearchParams } from "react-router-dom"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/common/Card"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/common/Table"
import { Input } from "@/components/common/Input"
import { Button } from "@/components/common/Button"
import { StatusBadge } from "@/components/common/StatusBadge"
import { claimService, type ClaimListItem } from "@/services/api/claims"

type SortField = "submitted_at" | "claim_amount" | "status"

function formatCurrency(value: number | undefined) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value ?? 0)
}

export function ClaimHistory() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [claims, setClaims] = React.useState<ClaimListItem[]>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState("")
  const [totalPages, setTotalPages] = React.useState(1)

  const search = searchParams.get("q") ?? ""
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

    const timeoutId = setTimeout(() => {
      void (async () => {
        setLoading(true)
        setError("")
        try {
          const response = await claimService.listClaims({
            page,
            page_size: 10,
            q: search || undefined,
            sort_by: sortBy,
            sort_order: sortOrder,
          })
          if (!isMounted) return
          setClaims(response?.items ?? [])
          setTotalPages(Math.max(response?.meta?.total_pages ?? 1, 1))
        } catch (err) {
          if (!isMounted) return
          console.error("ClaimHistory fetch error:", err)
          setError("Unable to load claim history.")
        } finally {
          if (isMounted) {
            setLoading(false)
          }
        }
      })()
    }, 250)

    return () => {
      isMounted = false
      clearTimeout(timeoutId)
    }
  }, [page, search, searchParams])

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
      <CardHeader className="space-y-3">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div>
            <CardTitle>Claim History</CardTitle>
            <CardDescription className="text-white/60">
              Search and review historical claims.
            </CardDescription>
          </div>
          <Input
            value={search}
            onChange={(e) => {
              updateSearchParam({ q: e.target.value || null, page: "1" })
            }}
            placeholder="Search by claim id, policy, description"
            className="md:w-[360px] border-white/15 placeholder:text-white/40"
          />
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {error ? <p className="text-sm text-red-300">{error}</p> : null}

        <div className="rounded-lg border border-white/10 overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Claim</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("status")}>
                    Status {sortIcon("status")}
                  </button>
                </TableHead>
                <TableHead>
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("submitted_at")}>
                    Date {sortIcon("submitted_at")}
                  </button>
                </TableHead>
                <TableHead className="text-right">
                  <button type="button" className="inline-flex items-center gap-1" onClick={() => toggleSort("claim_amount")}>
                    Amount {sortIcon("claim_amount")}
                  </button>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-white/50 py-8">
                    Loading claims...
                  </TableCell>
                </TableRow>
              ) : !claims || claims.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-white/50 py-8">
                    No claims found.
                  </TableCell>
                </TableRow>
              ) : (
                claims.map((claim) => (
                  <TableRow key={claim.claim_id}>
                    <TableCell>
                      <div className="font-medium text-white">{claim.claim_id}</div>
                      <div className="text-sm text-white/60">{claim.policy_number}</div>
                    </TableCell>
                    <TableCell className="uppercase text-xs tracking-wide text-white/70">
                      {claim.claim_type}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={claim.normalized_status || claim.decision || claim.status} />
                    </TableCell>
                    <TableCell className="text-white/70">
                      {claim.submitted_at ? new Date(claim.submitted_at).toLocaleString() : "--"}
                    </TableCell>
                    <TableCell className="text-right text-white">
                      {formatCurrency(claim.claim_amount ?? claim.approved_amount)}
                      <Link to={`/claim/${claim.claim_id}`} className="block text-xs text-indigo-300 mt-1 hover:text-indigo-200">
                        View details
                      </Link>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>

        <div className="flex items-center justify-between">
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
      </CardContent>
    </Card>
  )
}
