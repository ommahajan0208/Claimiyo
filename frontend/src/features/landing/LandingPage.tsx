import { motion } from "framer-motion"
import { Plus } from "lucide-react"
import { Link, useNavigate } from "react-router-dom"
import { useAuth } from "@/context/AuthContext"
import "@/styles/animations.css"

export function LandingPage() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuth()

  // Optimized geometric background with CSS animations
  const DottedCircles = () => (
    <div className="absolute top-1/2 right-[-30%] md:right-[-10%] lg:right-[5%] -translate-y-1/2 w-[800px] h-[800px] md:w-[1200px] md:h-[1200px] pointer-events-none opacity-[0.35]">
      {[...Array(10)].map((_, i) => (
        <div
          key={i}
          className="absolute inset-0 rounded-full border border-white"
          style={{
            scale: 1 - i * 0.08,
            borderWidth: "1.5px",
            borderStyle: "dashed",
            borderDasharray: `${2 + i * 1.5} ${12 + i * 6}`,
            opacity: 1 - i * 0.05,
            animation: `rotate-${i % 2 === 0 ? 'cw' : 'ccw'} ${15 + i * 2}s linear infinite`,
            willChange: 'transform',
            transformOrigin: 'center',
            transform: 'translateZ(0)'
          } as any}
        />
      ))}
      <div className="absolute inset-0 bg-gradient-to-r from-[#050505] via-transparent to-transparent z-10" />
      <div className="absolute inset-0 bg-gradient-to-b from-[#050505] via-transparent to-[#050505] z-10" />
      <div className="absolute inset-0 bg-radial-gradient from-transparent to-[#050505] z-10" />
    </div>
  )

  return (
    <div className="relative min-h-screen w-full bg-[#050505] text-white overflow-hidden selection:bg-indigo-500/30 selection:text-indigo-200 font-sans">
      {/* Background elements */}
      <DottedCircles />
      
      {/* Subtle glow behind hero - reduced blur for performance */}
      <div className="absolute top-1/3 left-1/4 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-indigo-600/10 rounded-full blur-[80px] pointer-events-none will-change-transform" style={{ transform: 'translateZ(0)' }} />

      {/* Header */}
      <header className="relative z-20 flex items-center justify-between px-6 py-8 lg:px-16 lg:py-10 max-w-[1800px] mx-auto">
        <div className="flex items-center gap-10 lg:gap-20">
          <motion.div 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            className="text-2xl font-bold tracking-[0.2em] text-white/95 uppercase"
          >
            Clamiyo
          </motion.div>
          <div className="hidden md:flex items-center gap-8">
            <div className="w-px h-8 bg-white/10 mr-2" />
            {[
              { label: "Dashboard", href: "/dashboard" },
              { label: "New Claim", href: "/new-claim" },
              { label: "Queue", href: "/queue" },
              { label: "History", href: "/history" }
            ].map((item, i) => (
              <motion.div
                key={item.label}
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.2 + i * 0.1, duration: 0.5 }}
              >
                <Link
                  to={item.href}
                  className="text-[13px] font-semibold tracking-wide text-white/60 hover:text-white transition-colors uppercase"
                >
                  {item.label}
                </Link>
              </motion.div>
            ))}
          </div>
        </div>

        <div className="ml-auto flex items-center gap-4">
          <Link
            to="/login"
            className="text-sm font-semibold tracking-wide text-white/60 hover:text-white transition-colors uppercase"
          >
            Sign In
          </Link>
          <Link
            to="/signup"
            className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg font-semibold text-sm tracking-wide uppercase transition-colors"
          >
            Get Started
          </Link>
        </div>
      </header>

      {/* Hero Content */}
      <main className="relative z-20 flex flex-col justify-center min-h-[calc(100vh-140px)] px-6 lg:px-24 max-w-[1800px] mx-auto pb-20">
        <div className="max-w-4xl relative">
          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="inline-flex items-center gap-3 px-4 py-2 rounded-full border border-white/10 bg-white/[0.02] backdrop-blur-md mb-10"
          >
            <Plus className="w-3.5 h-3.5 text-white/60" />
            <span className="text-[10px] font-bold tracking-[0.2em] text-white/70 uppercase">
              Welcome to Clamiyo
            </span>
          </motion.div>

          {/* Headline */}
          <motion.h1
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
            className="text-[3.5rem] sm:text-[5rem] lg:text-[7rem] leading-[1.1] font-semibold tracking-[-0.03em] text-white mb-8"
          >
            Rethinking <span className="text-white/55">insurance</span><br/>
            for what's <span className="text-white/30 italic font-serif font-light pr-8 relative">
              next
            </span>
          </motion.h1>

          {/* Subtext */}
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
            className="text-xs sm:text-sm text-white/60 max-w-[460px] uppercase tracking-[0.12em] leading-[1.8] mb-12 font-medium"
          >
            AI-powered claims processing from submission to decision with consensus checks, fraud detection, and full traceability.
          </motion.p>

          {/* CTA */}
          <motion.button
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => navigate(isAuthenticated ? "/dashboard" : "/signup")}
            className="px-8 py-4 rounded-full bg-indigo-600 text-[11px] uppercase tracking-widest font-bold text-white shadow-[0_0_40px_rgba(79,70,229,0.4)] hover:shadow-[0_0_60px_rgba(79,70,229,0.6)] transition-all flex items-center justify-center gap-3 relative overflow-hidden group"
          >
            <span className="relative z-10">{isAuthenticated ? "Go to Dashboard" : "Get Started"}</span>
            <div className="absolute inset-0 bg-gradient-to-r from-blue-600 to-indigo-600 opacity-0 group-hover:opacity-100 transition-opacity z-0" />
          </motion.button>
        </div>
      </main>
      
      {/* Target markers at corners */}
      <div className="absolute top-8 left-8 text-white/10 pointer-events-none select-none hover:text-white/30 transition-colors"><Plus size={20} strokeWidth={1} /></div>
      <div className="absolute top-8 right-8 text-white/10 pointer-events-none select-none hover:text-white/30 transition-colors"><Plus size={20} strokeWidth={1} /></div>
      <div className="absolute bottom-8 left-8 text-white/10 pointer-events-none select-none hover:text-white/30 transition-colors"><Plus size={20} strokeWidth={1} /></div>
      <div className="absolute bottom-8 right-8 text-white/10 pointer-events-none select-none hover:text-white/30 transition-colors"><Plus size={20} strokeWidth={1} /></div>
    </div>
  )
}
