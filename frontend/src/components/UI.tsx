import React from 'react';
import { Navigate } from 'react-router-dom';
import { CircularProgress } from '@mui/material';
import { X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import type { RoleName } from '../types';

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const s = (status || '').toUpperCase();
  const styles: Record<string, string> = {
    DRAFT: 'bg-slate-100 text-slate-700 border-slate-200',
    SUBMITTED: 'bg-blue-50 text-blue-700 border-blue-200',
    DOCUMENT_VERIFICATION: 'bg-amber-50 text-amber-800 border-amber-200',
    UNDER_REVIEW: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    COMMITTEE_REVIEW: 'bg-purple-50 text-purple-700 border-purple-200',
    DECISION_PENDING: 'bg-orange-50 text-orange-700 border-orange-200',
    ACCEPTED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    ENROLLED: 'bg-teal-50 text-teal-800 border-teal-200',
    APPROVED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    VERIFIED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    PAID: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    COMPLETED: 'bg-teal-50 text-teal-800 border-teal-200',
    CONFIRMED: 'bg-teal-50 text-teal-800 border-teal-200',
    WAITLISTED: 'bg-amber-50 text-amber-700 border-amber-200',
    PENDING: 'bg-amber-50 text-amber-700 border-amber-200',
    UNDER_VERIFICATION: 'bg-amber-50 text-amber-700 border-amber-200',
    ASSIGNED: 'bg-blue-50 text-blue-700 border-blue-200',
    IN_PROGRESS: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    REJECTED: 'bg-rose-50 text-rose-700 border-rose-200',
    DENIED: 'bg-rose-50 text-rose-700 border-rose-200',
    WITHDRAWN: 'bg-slate-100 text-slate-500 border-slate-200',
    UNPAID: 'bg-rose-50 text-rose-700 border-rose-200',
    ESCALATED: 'bg-rose-50 text-rose-700 border-rose-200',
    HIGH: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    MEDIUM: 'bg-amber-50 text-amber-700 border-amber-200',
    LOW: 'bg-slate-100 text-slate-700 border-slate-200',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border whitespace-nowrap ${
        styles[s] || 'bg-slate-100 text-slate-700 border-slate-200'
      }`}
    >
      {s.replace(/_/g, ' ')}
    </span>
  );
};

export const StatCard: React.FC<{
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: React.ReactNode;
  accent?: 'navy' | 'teal' | 'blue' | 'amber' | 'rose';
}> = ({ label, value, sublabel, icon, accent = 'navy' }) => {
  const accentBg = {
    navy: 'bg-navy-50 text-navy-800',
    teal: 'bg-teal-50 text-teal-700',
    blue: 'bg-blue-50 text-blue-700',
    amber: 'bg-amber-50 text-amber-700',
    rose: 'bg-rose-50 text-rose-700',
  }[accent];

  return (
    <div className="enterprise-card p-5 flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-1.5 text-2xl font-bold text-slate-900 tabular-nums">{value}</p>
        {sublabel && <p className="mt-1 text-xs text-slate-500">{sublabel}</p>}
      </div>
      {icon && <div className={`p-2.5 rounded-lg shrink-0 ${accentBg}`}>{icon}</div>}
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}> = ({ title, subtitle, action }) => (
  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
    <div>
      <h1 className="text-xl sm:text-2xl font-bold text-navy-900 tracking-tight">{title}</h1>
      {subtitle && <p className="text-sm text-slate-500 mt-0.5">{subtitle}</p>}
    </div>
    {action && <div className="flex items-center gap-2">{action}</div>}
  </div>
);

export const LoadingState: React.FC<{ message?: string }> = ({ message = 'Loading data...' }) => (
  <div className="flex flex-col items-center justify-center py-16 gap-3 text-slate-500">
    <CircularProgress size={30} sx={{ color: '#0d9488' }} />
    <span className="text-sm">{message}</span>
  </div>
);

export const EmptyState: React.FC<{ title: string; description?: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="enterprise-card p-10 text-center">
    <h3 className="text-base font-semibold text-slate-800">{title}</h3>
    {description && <p className="mt-1 text-sm text-slate-500 max-w-md mx-auto">{description}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const Modal: React.FC<{
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  maxWidth?: string;
}> = ({ open, title, onClose, children, maxWidth = 'max-w-2xl' }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-[1px]">
      <div className={`bg-white rounded-xl shadow-2xl border border-slate-200 w-full ${maxWidth} max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-200">
          <h3 className="text-base font-semibold text-navy-900">{title}</h3>
          <button onClick={onClose} className="p-1 rounded-md text-slate-400 hover:text-slate-700 hover:bg-slate-100">
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto flex-1">{children}</div>
      </div>
    </div>
  );
};

export const ProtectedRoute: React.FC<{
  children: React.ReactNode;
  allowedRoles?: RoleName[];
}> = ({ children, allowedRoles }) => {
  const { isAuthenticated, loading, hasRole, getDefaultHome } = useAuth();
  if (loading) return <LoadingState message="Verifying session..." />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (allowedRoles && allowedRoles.length > 0 && !hasRole(...allowedRoles)) {
    return <Navigate to={getDefaultHome()} replace />;
  }
  return <>{children}</>;
};
