import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ProtectedRoute, StatCard, StatusBadge } from '../components/UI';
import { AuthProvider, resolveHomeForRoles } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import { LoginPage } from '../pages/AuthPages';
import { getApiErrorMessage } from '../api/client';

describe('UI Components', () => {
  it('renders StatusBadge formatted text', () => {
    render(<StatusBadge status="DOCUMENT_VERIFICATION" />);
    expect(screen.getByText('DOCUMENT VERIFICATION')).toBeInTheDocument();
  });

  it('renders StatCard label and value', () => {
    render(<StatCard label="Total Applicants" value={142} sublabel="Fall 2027" />);
    expect(screen.getByText('Total Applicants')).toBeInTheDocument();
    expect(screen.getByText('142')).toBeInTheDocument();
    expect(screen.getByText('Fall 2027')).toBeInTheDocument();
  });
});

describe('Role Routing & Auth Helpers', () => {
  it('maps roles to the correct default portal dashboard', () => {
    expect(resolveHomeForRoles(['STUDENT'])).toBe('/student');
    expect(resolveHomeForRoles(['INSTITUTION_ADMIN'])).toBe('/admin');
    expect(resolveHomeForRoles(['REVIEWER'])).toBe('/reviewer');
    expect(resolveHomeForRoles(['COUNSELOR'])).toBe('/counselor');
    expect(resolveHomeForRoles(['FINANCIAL_AID_OFFICER'])).toBe('/financial-aid');
    expect(resolveHomeForRoles(['RECRUITMENT_MANAGER'])).toBe('/recruitment');
  });

  it('redirects unauthenticated users from protected routes to login', async () => {
    localStorage.clear();
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={['/admin']}>
            <Routes>
              <Route path="/login" element={<div>Login Screen</div>} />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={['INSTITUTION_ADMIN']}>
                    <div>Secret Admin Panel</div>
                  </ProtectedRoute>
                }
              />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );
    await waitFor(() => expect(screen.getByText('Login Screen')).toBeInTheDocument());
  });
});

describe('Login Form Validation', () => {
  it('shows validation errors on empty submit', async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>
            <LoginPage />
          </MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    );
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/valid email/i)).toBeInTheDocument();
      expect(screen.getByText(/password is required/i)).toBeInTheDocument();
    });
  });

  it('extracts friendly error messages from unknown errors', () => {
    expect(getApiErrorMessage(new Error('Network offline'))).toBe('Network offline');
    expect(getApiErrorMessage(null, 'Fallback msg')).toBe('Fallback msg');
  });
});
