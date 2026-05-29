import { type LucideIcon } from "lucide-react"
import { Card, CardContent } from "@/components/common/Card"

interface StatCardProps {
  label: string
  value: string
  helper?: string
  icon: LucideIcon
}

export function StatCard({ label, value, helper, icon: Icon }: StatCardProps) {
  return (
    <Card className="bg-white/[0.02] border-white/10 backdrop-blur-md hover:bg-white/[0.04] transition-colors">
      <CardContent className="p-5">
        <div className="flex items-center justify-between">
          <span className="text-[10px] uppercase tracking-[0.2em] text-white/55 font-bold">
            {label}
          </span>
          <Icon className="h-4 w-4 text-white/40" />
        </div>
        <div className="mt-2 text-3xl font-semibold text-white tabular-nums">{value}</div>
        {helper ? <p className="mt-1 text-xs text-white/55">{helper}</p> : null}
      </CardContent>
    </Card>
  )
}
