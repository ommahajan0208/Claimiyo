import * as React from "react"
import {
  LayoutDashboard,
  FilePlus,
  Clock,
  ListFilter,
  ScrollText,
  LogOut,
  User,
} from "lucide-react"
import { Link, NavLink, useNavigate } from "react-router-dom"
import { cn } from "@/lib/utils"
import { motion } from "framer-motion"
import { Button } from "@/components/common/Button"
import { useAuth } from "@/context/AuthContext"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/common/DropdownMenu"

export interface LayoutProps {
  children: React.ReactNode
  activePage?: "dashboard" | "new-claim" | "queue" | "history" | "audit"
}

export function AppLayout({ children, activePage = "dashboard" }: LayoutProps) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const navItems = [
    { id: "dashboard", label: "Dashboard", icon: LayoutDashboard, href: "/dashboard" },
    { id: "new-claim", label: "New Claim", icon: FilePlus, href: "/new-claim" },
    { id: "queue", label: "Review Queue", icon: ListFilter, href: "/queue" },
    { id: "history", label: "Claim History", icon: Clock, href: "/history" },
    { id: "audit", label: "Audit Log", icon: ScrollText, href: "/audit" },
  ]

  return (
    <div className="relative flex flex-col min-h-screen w-full bg-[#050505] text-white selection:bg-indigo-500/30 selection:text-indigo-200">
      {/* DottedCircles disabled for better performance */}
      <div className="fixed top-1/3 left-1/4 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-indigo-600/5 rounded-full blur-[150px] pointer-events-none z-0" />
      
      {/* Header - Landing Page Style */}
      <header className="relative z-20 border-b border-white/10 bg-[#050505]/60 backdrop-blur-xl">
        <div className="flex items-center justify-between px-6 py-8 lg:px-16 lg:py-10 max-w-[1800px] mx-auto w-full">
          {/* Left: Branding */}
          <div className="flex items-center gap-10 lg:gap-20">
            <Link to="/" className="flex items-center gap-2 font-semibold">
              <LayoutDashboard className="h-6 w-6 text-white" />
              <span className="text-lg tracking-widest uppercase hidden sm:inline">Clamiyo</span>
            </Link>
            
            {/* Center: Navigation with divider */}
            <div className="hidden md:flex items-center gap-8">
              <div className="w-px h-8 bg-white/10" />
              <nav className="flex items-center gap-8">
                {navItems.map((item, i) => (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 + i * 0.1, duration: 0.5 }}
                  >
                    <NavLink
                      to={item.href}
                      className={cn(
                        "text-[13px] font-semibold tracking-wide uppercase transition-colors",
                        activePage === item.id
                          ? "text-white"
                          : "text-white/60 hover:text-white"
                      )}
                    >
                      {item.label}
                    </NavLink>
                  </motion.div>
                ))}
              </nav>
            </div>
          </div>

          {/* Right: User Profile */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="secondary" size="icon" className="rounded-full bg-white/5 border border-white/10 hover:bg-white/10">
                <img
                  src={`https://ui-avatars.com/api/?name=${encodeURIComponent(user?.name || "User")}&background=4f46e5&color=fff`}
                  alt="user"
                  className="rounded-full h-8 w-8"
                />
                <span className="sr-only">Toggle user menu</span>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>{user?.name}</DropdownMenuLabel>
              <div className="px-2 py-1.5 text-xs text-white/60">{user?.email}</div>
              <DropdownMenuSeparator />
              <DropdownMenuItem disabled>
                <User className="mr-2 h-4 w-4" />
                <span>Profile (Coming soon)</span>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                onClick={() => {
                  logout()
                  navigate("/")
                }}
              >
                <LogOut className="mr-2 h-4 w-4" />
                <span>Logout</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>

      <main className="flex flex-1 flex-col gap-4 p-4 lg:gap-6 lg:p-6 relative z-20 max-w-[1800px] mx-auto w-full">
        {children}
      </main>
    </div>
  )
}
