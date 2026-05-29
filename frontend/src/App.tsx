import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom"
import { ThemeProvider } from "@/components/common/ThemeProvider"
import { AppLayout } from "@/components/layout/AppLayout"
import { AuthProvider, useAuth } from "@/context/AuthContext"
import { LandingPage } from "@/features/landing/LandingPage"
import { LoginPage } from "@/features/auth/LoginPage"
import { SignupPage } from "@/features/auth/SignupPage"
import { NewClaim } from "@/features/claims/NewClaim"
import { Dashboard } from "@/features/dashboard/Dashboard"
import { ClaimQueue } from "@/features/claims/ClaimQueue"
import { ClaimHistory } from "@/features/claims/ClaimHistory"
import { ClaimDetail } from "@/features/claims/ClaimDetail"
import { AuditLog } from "@/features/audit/AuditLog"

type AppPage = "dashboard" | "new-claim" | "queue" | "history" | "audit"

function getActivePage(pathname: string): AppPage {
  if (pathname.startsWith("/new-claim")) return "new-claim"
  if (pathname.startsWith("/queue")) return "queue"
  if (pathname.startsWith("/claim/")) return "queue"
  if (pathname.startsWith("/history")) return "history"
  if (pathname.startsWith("/audit")) return "audit"
  return "dashboard"
}

function AppShell() {
  const location = useLocation()
  const activePage = getActivePage(location.pathname)

  return (
    <AppLayout activePage={activePage}>
      <Outlet />
    </AppLayout>
  )
}

function ProtectedRoute() {
  const { isAuthenticated } = useAuth()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <AppShell />
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/new-claim" element={<NewClaim />} />
        <Route path="/queue" element={<ClaimQueue />} />
        <Route path="/history" element={<ClaimHistory />} />
        <Route path="/audit" element={<AuditLog />} />
        <Route path="/claim/:claimId" element={<ClaimDetail />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function App() {
  return (
    <AuthProvider>
      <ThemeProvider defaultTheme="system" storageKey="clamiyo-ui-theme">
        <AppRoutes />
      </ThemeProvider>
    </AuthProvider>
  )
}

export default App
