import * as React from "react"
import { Link, useParams } from "react-router-dom"
import { AlertTriangle, Check, ShieldAlert, X } from "lucide-react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/common/Card"
import { StatusBadge } from "@/components/common/StatusBadge"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/common/Tabs"
import { claimService, type ClaimDetailResponse } from "@/services/api/claims"
import { ExecutionTraceViewer, type TraceEvent } from "@/features/claims/ExecutionTraceViewer"

function mapTraceToEvents(traces: Array<Record<string, unknown>>): TraceEvent[] {
  return traces.map((trace) => {
    const node = String(trace.node ?? "node")
    const details = Object.entries(trace)
      .filter(([key]) => !["node", "timestamp", "status"].includes(key))
      .map(([key, value]) => `${key}: ${String(value)}`)
      .join("\n")

    const statusRaw = String(trace.status ?? "success").toLowerCase()
    const status: TraceEvent["status"] =
      statusRaw === "error"
        ? "error"
        : statusRaw === "warning"
          ? "warning"
          : statusRaw === "pending"
            ? "pending"
            : "success"

    return {
      node,
      status,
      duration: "--",
      details: details || "No details",
    }
  })
}

export function ClaimDetail() {
  const { claimId } = useParams<{ claimId: string }>()
  const [claim, setClaim] = React.useState<ClaimDetailResponse | null>(null)
  const [events, setEvents] = React.useState<TraceEvent[]>([])
  const [rawTrace, setRawTrace] = React.useState<Array<Record<string, unknown>>>([])
  const [loading, setLoading] = React.useState(true)
  const [error, setError] = React.useState("")

  React.useEffect(() => {
    if (!claimId) return

    let isMounted = true

    const loadClaim = async () => {
      setLoading(true)
      setError("")
      try {
        const [claimData, traceData] = await Promise.all([
          claimService.getClaim(claimId),
          claimService.getClaimTrace(claimId),
        ])

        if (!isMounted) return
        setClaim(claimData)
        setRawTrace(traceData.traces)
        setEvents(mapTraceToEvents(traceData.traces))
      } catch {
        if (!isMounted) return
        setError("Unable to load claim details.")
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    void loadClaim()

    return () => {
      isMounted = false
    }
  }, [claimId])

  const fraudFromTrace = React.useMemo(() => {
    const verifier = rawTrace.find((node) => node.node === "verifier_node")
    const count = Number(verifier?.fraud_indicators_count ?? 0)
    const coverageValid = verifier?.coverage_valid
    return { count, coverageValid }
  }, [rawTrace])

  const consensusFromTrace = React.useMemo(() => {
    const validation = rawTrace.find((node) => node.node === "output_validation_node")
    if (!validation) {
      return null
    }

    const reviewer1 = String(validation.reviewer_1_judgment ?? "unknown")
    const reviewer2 = String(validation.reviewer_2_judgment ?? "unknown")
    const reviewer3 = String(validation.reviewer_3_judgment ?? "unknown")
    const finalJudgment = String(validation.final_judgment ?? "unknown")
    const decision = String(validation.decision ?? claim?.decision ?? claim?.status ?? "unknown")
    return { reviewer1, reviewer2, reviewer3, finalJudgment, decision }
  }, [rawTrace, claim?.decision, claim?.status])

  const evidenceImages = claim?.damage_image_paths ?? claim?.document_image_paths ?? []

  return (
    <div className="space-y-4">
      <Link to="/queue" className="text-sm text-indigo-300 hover:text-indigo-200">
        Back to Queue
      </Link>

      <div className="grid grid-cols-1 xl:grid-cols-[340px_1fr] gap-4">
        <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md xl:sticky xl:top-20 h-fit">
          <CardHeader>
            <CardTitle>Claim Summary</CardTitle>
            <CardDescription className="text-white/60">Claim {claimId}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading ? <p className="text-sm text-white/50">Loading claim details...</p> : null}
            {error ? <p className="text-sm text-red-300">{error}</p> : null}
            {!loading && claim ? (
              <>
                <StatusBadge status={claim.normalized_status || claim.decision || claim.status || "unknown"} />
                <p className="text-xs text-white/60 uppercase tracking-wider">Policy</p>
                <p className="text-sm text-white">{claim.policy_number || "--"}</p>

                <p className="text-xs text-white/60 uppercase tracking-wider">Claim Type</p>
                <p className="text-sm text-white uppercase">{claim.claim_type || "--"}</p>

                <p className="text-xs text-white/60 uppercase tracking-wider">Submitted</p>
                <p className="text-sm text-white/80">
                  {claim.submitted_at ? new Date(claim.submitted_at).toLocaleString() : "--"}
                </p>

                <p className="text-xs text-white/60 uppercase tracking-wider">Description</p>
                <p className="text-sm text-white/80 leading-relaxed">{claim.description || "No description"}</p>
              </>
            ) : null}
          </CardContent>
        </Card>

        <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md">
          <CardHeader>
            <CardTitle>Claim Analysis</CardTitle>
            <CardDescription className="text-white/60">
              Evidence, AI analysis, consensus, fraud, and full audit trail.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Tabs defaultValue="evidence">
              <TabsList className="flex flex-wrap h-auto gap-1">
                <TabsTrigger value="evidence">Evidence</TabsTrigger>
                <TabsTrigger value="analysis">AI Analysis</TabsTrigger>
                <TabsTrigger value="consensus">Consensus</TabsTrigger>
                <TabsTrigger value="fraud">Fraud</TabsTrigger>
                <TabsTrigger value="audit">Audit Trail</TabsTrigger>
              </TabsList>

              <TabsContent value="evidence">
                <div className="space-y-3">
                  <p className="text-sm text-white/70">Uploaded files and generated documents.</p>
                  {evidenceImages.length === 0 ? (
                    <p className="text-sm text-white/50">No evidence images available for this claim.</p>
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {evidenceImages.map((path) => (
                        <div key={path} className="rounded-lg border border-white/10 p-3 bg-white/[0.01]">
                          <p className="text-xs text-white/60 break-all">{path}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </TabsContent>

              <TabsContent value="analysis">
                <div className="space-y-3">
                  <p className="text-sm text-white/70">Model output and reasoning summary.</p>
                  <div className="rounded-lg border border-white/10 p-4 bg-white/[0.01]">
                    <p className="text-xs uppercase tracking-wider text-white/60 mb-1">Reasoning</p>
                    <p className="text-sm text-white/80">{claim?.reasoning || "No reasoning captured in claim payload."}</p>
                  </div>
                </div>
              </TabsContent>

              <TabsContent value="consensus">
                <div className="space-y-3">
                  <p className="text-sm text-white/70">Reviewer and verifier consensus snapshot.</p>
                  {!consensusFromTrace ? (
                    <p className="text-sm text-white/50">No consensus trace available.</p>
                  ) : (
                    <>
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        {[
                          { label: "Reviewer 1", value: consensusFromTrace.reviewer1 },
                          { label: "Reviewer 2", value: consensusFromTrace.reviewer2 },
                          { label: "Reviewer 3", value: consensusFromTrace.reviewer3 },
                        ].map((reviewer) => (
                          <div key={reviewer.label} className="rounded-lg border border-white/10 p-3 bg-white/[0.01]">
                            <p className="text-xs uppercase tracking-wider text-white/60">{reviewer.label}</p>
                            <p className="text-sm text-white mt-2 flex items-center gap-2">
                              {reviewer.value === "agree" ? <Check className="h-4 w-4 text-emerald-400" /> : <X className="h-4 w-4 text-red-400" />}
                              {reviewer.value}
                            </p>
                          </div>
                        ))}
                      </div>
                      <div className="rounded-lg border border-indigo-500/25 p-4 bg-indigo-500/[0.06]">
                        <p className="text-xs uppercase tracking-wider text-indigo-200/80">Final Consensus</p>
                        <p className="text-sm text-white mt-1">
                          Judgment: {consensusFromTrace.finalJudgment} • Decision: {consensusFromTrace.decision}
                        </p>
                      </div>
                    </>
                  )}
                </div>
              </TabsContent>

              <TabsContent value="fraud">
                <div className="space-y-3">
                  <p className="text-sm text-white/70">Fraud indicators and verification status.</p>
                  <div className="rounded-lg border border-white/10 p-4 bg-white/[0.01]">
                    <div className="flex items-center gap-2 text-white">
                      <ShieldAlert className="h-4 w-4 text-amber-400" />
                      <span className="text-sm">Fraud Indicators: {fraudFromTrace.count}</span>
                    </div>
                    <p className="text-xs text-white/60 mt-2">
                      Coverage Valid: {String(fraudFromTrace.coverageValid ?? "unknown")}
                    </p>
                  </div>
                  {(claim?.fraud_indicators?.length ?? 0) > 0 ? (
                    <div className="space-y-2">
                      {claim?.fraud_indicators?.map((indicator, index) => (
                        <div key={`${indicator}-${index}`} className="rounded-lg border border-red-500/25 p-3 bg-red-500/[0.06] flex items-start gap-2">
                          <AlertTriangle className="h-4 w-4 text-red-300 mt-0.5" />
                          <p className="text-sm text-red-100">{indicator}</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-white/50">No detailed fraud indicators in claim payload.</p>
                  )}
                </div>
              </TabsContent>

              <TabsContent value="audit">
                {events.length > 0 ? (
                  <ExecutionTraceViewer events={events} />
                ) : (
                  <p className="text-sm text-white/50">No trace data available.</p>
                )}
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
