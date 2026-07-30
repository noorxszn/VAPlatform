import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "@/contexts/AuthContext";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AppLayout } from "@/components/layout/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ProjectsPage } from "@/pages/ProjectsPage";
import { AssetsPage } from "@/pages/AssetsPage";
import { ScanJobsPage } from "@/pages/ScanJobsPage";
import { FindingsPage } from "@/pages/FindingsPage";
import { REWorkspacePage } from "@/pages/REWorkspacePage";
import { ReportsPage } from "@/pages/ReportsPage";
import { RetestPage } from "@/pages/RetestPage";
import { AuditLogPage } from "@/pages/AuditLogPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<DashboardPage />} />
              <Route path="projects" element={<ProjectsPage />} />
              <Route path="assets" element={<AssetsPage />} />
              <Route path="scan-jobs" element={<ScanJobsPage />} />
              <Route path="findings" element={<FindingsPage />} />
              <Route path="re-workspace" element={<REWorkspacePage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="retest" element={<RetestPage />} />
              <Route path="audit-log" element={<AuditLogPage />} />
            </Route>
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
