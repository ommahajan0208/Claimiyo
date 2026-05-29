import * as React from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Activity } from "lucide-react"
import "@/styles/animations.css"

export function Preloader({ onComplete }: { onComplete: () => void }) {
  const [isVisible, setIsVisible] = React.useState(true)

  React.useEffect(() => {
    // Simulate loading sequence (asset resolution, initial data, etc.)
    const timer = setTimeout(() => {
      setIsVisible(false)
    }, 1500) // 1.5 seconds for dramatic effect

    return () => clearTimeout(timer)
  }, [])

  return (
    <AnimatePresence onExitComplete={onComplete}>
      {isVisible && (
        <motion.div
          key="preloader"
          initial={{ opacity: 1 }}
          exit={{ 
            opacity: 0,
            transition: { duration: 0.8, ease: [0.76, 0, 0.24, 1] } 
          }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-background pointer-events-none"
        >
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 1.1, opacity: 0 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className="flex flex-col items-center gap-4"
          >
            <div
              className="h-12 w-12 text-primary"
              style={{
                animation: 'spin-smooth 2s linear infinite',
                willChange: 'transform',
                transform: 'translateZ(0)'
              }}
            >
              <Activity className="h-12 w-12" />
            </div>
            <motion.div 
              className="overflow-hidden"
              initial={{ height: 0 }}
              animate={{ height: "auto" }}
              transition={{ delay: 0.2, duration: 0.5 }}
            >
              <h1 className="text-xl font-semibold tracking-widest uppercase">
                Initializing System
              </h1>
            </motion.div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
