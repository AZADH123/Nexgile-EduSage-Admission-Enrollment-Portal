import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createTheme, ThemeProvider } from '@mui/material';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/UI';
import { LandingPage } from './pages/LandingPage';
import { LoginPage, RegisterPage, ResetPasswordPage } from './pages/AuthPages';
import { StudentDashboard } from './pages/student/StudentDashboard';
import { StudentProfilePage } from './pages/student/StudentProfilePage';
import { StudentApplicationsPage } from './pages/student/StudentApplicationsPage';
import { StudentScholarshipsPage } from './pages/student/StudentScholarshipsPage';
import { StudentEventsPage } from './pages/student/StudentEventsPage';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { AdminAnalyticsPage } from './pages/admin/AdminAnalyticsPage';
import { AdminApplicationsPage } from './pages/admin/AdminApplicationsPage';
import { AdminManagementPage } from './pages/admin/AdminManagementPage';
import { ReviewerDashboard } from './pages/reviewer/ReviewerDashboard';
import { CounselorDashboard } from './pages/counselor/CounselorDashboard';
import { FinancialAidDashboard } from './pages/financial/FinancialAidDashboard';
import { RecruitmentDashboard } from './pages/recruitment/RecruitmentDashboard';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 20_000,
    },
  },
});

const muiTheme = createTheme({
  palette: {
    primary: { main: '#0b2239' },
    secondary: { main: '#0d9488' },
  },
  typography: {
    fontFamily: 'Inter, system-ui, -apple-system, sans-serif',
  },
});

export function App() {
  return (
    <ThemeProvider theme={muiTheme}>
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <AuthProvider>
            <BrowserRouter>
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />

                {/* Student Portal */}
                <Route path="/student" element={<ProtectedRoute allowedRoles={['STUDENT']}><Layout><StudentDashboard /></Layout></ProtectedRoute>} />
                <Route path="/student/profile" element={<ProtectedRoute allowedRoles={['STUDENT']}><Layout><StudentProfilePage /></Layout></ProtectedRoute>} />
                <Route path="/student/applications" element={<ProtectedRoute allowedRoles={['STUDENT']}><Layout><StudentApplicationsPage /></Layout></ProtectedRoute>} />
                <Route path="/student/scholarships" element={<ProtectedRoute allowedRoles={['STUDENT']}><Layout><StudentScholarshipsPage /></Layout></ProtectedRoute>} />
                <Route path="/student/events" element={<ProtectedRoute allowedRoles={['STUDENT']}><Layout><StudentEventsPage /></Layout></ProtectedRoute>} />

                {/* Admin Portal */}
                <Route path="/admin" element={<ProtectedRoute allowedRoles={['INSTITUTION_ADMIN', 'ADMISSION_OFFICER']}><Layout><AdminDashboard /></Layout></ProtectedRoute>} />
                <Route path="/admin/analytics" element={<ProtectedRoute allowedRoles={['INSTITUTION_ADMIN', 'ADMISSION_OFFICER', 'FINANCIAL_AID_OFFICER', 'RECRUITMENT_MANAGER']}><Layout><AdminAnalyticsPage /></Layout></ProtectedRoute>} />
                <Route path="/admin/applications" element={<ProtectedRoute allowedRoles={['INSTITUTION_ADMIN', 'ADMISSION_OFFICER']}><Layout><AdminApplicationsPage /></Layout></ProtectedRoute>} />
                <Route path="/admin/management" element={<ProtectedRoute allowedRoles={['INSTITUTION_ADMIN', 'ADMISSION_OFFICER']}><Layout><AdminManagementPage /></Layout></ProtectedRoute>} />

                {/* Reviewer Portal */}
                <Route path="/reviewer" element={<ProtectedRoute allowedRoles={['REVIEWER', 'INSTITUTION_ADMIN', 'ADMISSION_OFFICER']}><Layout><ReviewerDashboard /></Layout></ProtectedRoute>} />

                {/* Counselor CRM */}
                <Route path="/counselor" element={<ProtectedRoute allowedRoles={['COUNSELOR', 'INSTITUTION_ADMIN', 'ADMISSION_OFFICER']}><Layout><CounselorDashboard /></Layout></ProtectedRoute>} />

                {/* Financial Aid */}
                <Route path="/financial-aid" element={<ProtectedRoute allowedRoles={['FINANCIAL_AID_OFFICER', 'INSTITUTION_ADMIN']}><Layout><FinancialAidDashboard /></Layout></ProtectedRoute>} />

                {/* Recruitment */}
                <Route path="/recruitment" element={<ProtectedRoute allowedRoles={['RECRUITMENT_MANAGER', 'INSTITUTION_ADMIN']}><Layout><RecruitmentDashboard /></Layout></ProtectedRoute>} />

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </BrowserRouter>
          </AuthProvider>
        </ToastProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

export default App;
