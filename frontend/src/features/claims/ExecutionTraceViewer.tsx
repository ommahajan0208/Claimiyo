import {
  Check,
  X,
  AlertTriangle,
  Clock,
  Bot,
  FileSearch,
  ShieldCheck,
} from "lucide-react"

export interface TraceEvent {
  node: string
  status: "success" | "pending" | "error" | "warning"
  duration: string
  details: string
}

export function ExecutionTraceViewer({ events }: { events: TraceEvent[] }) {
  const getIcon = (node: string) => {
    switch (node.toLowerCase()) {
      case "planner":
        return <Bot className="h-5 w-5" />
      case "executor":
        return <FileSearch className="h-5 w-5" />
      case "verifier":
        return <ShieldCheck className="h-5 w-5" />
      case "output_validation":
        return <Check className="h-5 w-5" />
      default:
        return <Clock className="h-5 w-5" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "success":
        return "bg-green-100 text-green-700 border-green-200"
      case "error":
        return "bg-red-100 text-red-700 border-red-200"
      case "warning":
        return "bg-yellow-100 text-yellow-700 border-yellow-200"
      default:
        return "bg-blue-100 text-blue-700 border-blue-200"
    }
  }

  return (
    <div className="relative space-y-8 pl-8 border-l-2 my-6">
      {events.map((event, idx) => (
        <div key={idx} className="relative">
          <div
            className={`absolute -left-[45px] top-1 flex h-10 w-10 items-center justify-center rounded-full border-2 bg-background shadow-sm ${getStatusColor(
              event.status
            )}`}
          >
            {event.status === "error" ? (
              <X className="h-5 w-5" />
            ) : event.status === "warning" ? (
              <AlertTriangle className="h-5 w-5" />
            ) : (
              getIcon(event.node)
            )}
          </div>

          <div className="rounded-lg border bg-card p-5 shadow-sm transition-shadow hover:shadow-md">
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-sm font-bold uppercase tracking-wider text-primary">
                {event.node}
              </h4>
              <span className="font-mono rounded-md bg-muted px-2 py-1 text-xs text-muted-foreground">
                {event.duration}
              </span>
            </div>

            <p className="whitespace-pre-wrap text-sm leading-relaxed text-card-foreground">
              {event.details}
            </p>
          </div>
        </div>
      ))}
    </div>
  )
}
