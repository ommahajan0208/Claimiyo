import { AlertTriangle, CheckCircle2, Clock3, XCircle } from "lucide-react"
import { Badge } from "@/components/common/Badge"
import { cn } from "@/lib/utils"

export type ClaimStatus =
  | "approved"
  | "rejected"
  | "needs_review"
  | "processing"
  | "failed"
  | "unknown"

const statusLabelMap: Record<ClaimStatus, string> = {
  approved: "Approved",
  rejected: "Rejected",
  needs_review: "Needs Review",
  processing: "Processing",
  failed: "Failed",
  unknown: "Unknown",
}

function normalizeStatus(status: string | undefined): ClaimStatus {
  if (!status) {
    return "unknown"
  }

  const value = status.toLowerCase()
  if (value === "approved") return "approved"
  if (value === "rejected") return "rejected"
  if (value === "needs_review") return "needs_review"
  if (value === "processing") return "processing"
  if (value === "failed") return "failed"

  return "unknown"
}

export function StatusBadge({ status }: { status?: string }) {
  const normalizedStatus = normalizeStatus(status)

  const icon =
    normalizedStatus === "approved" ? (
      <CheckCircle2 className="h-3.5 w-3.5" />
    ) : normalizedStatus === "rejected" || normalizedStatus === "failed" ? (
      <XCircle className="h-3.5 w-3.5" />
    ) : normalizedStatus === "needs_review" ? (
      <AlertTriangle className="h-3.5 w-3.5" />
    ) : (
      <Clock3 className="h-3.5 w-3.5" />
    )

  return (
    <Badge
      variant="outline"
      className={cn(
        "gap-1.5 border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide",
        normalizedStatus === "approved" && "border-emerald-500/30 text-emerald-300",
        normalizedStatus === "rejected" && "border-red-500/30 text-red-300",
        normalizedStatus === "failed" && "border-red-500/30 text-red-300",
        normalizedStatus === "needs_review" && "border-amber-500/30 text-amber-300",
        normalizedStatus === "processing" && "border-indigo-500/30 text-indigo-300",
        normalizedStatus === "unknown" && "border-white/20 text-white/60"
      )}
    >
      {icon}
      {statusLabelMap[normalizedStatus]}
    </Badge>
  )
}
