import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { AlertCircle, ArrowRight, Calendar, FileText, GraduationCap, Sparkles, Wallet } from 'lucide-react';
import { api } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingState, PageHeader, StatCard, StatusBadge } from '../../components/UI';
import type { AdmissionCycle, Application, AppointmentItem, PaginatedResponse, StudentProfile } from '../../types';

export const StudentDashboard: React.FC = () => {
  const { user } = useAuth();

  const { data: profile, isLoading: pLoading } = useQuery({
    queryKey: ['student-me'],
    queryFn: async () => (await api.get<StudentProfile>('/students/me')).data,
  });
  const { data: appsData } = useQuery({
    queryKey: ['my-applications'],
    queryFn: async () => (await api.get<PaginatedResponse<Application>>('/applications?page_size=20')).data.items,
  });
  const { data: cycles } = useQuery({
    queryKey: ['cycles'],
    queryFn: async () => (await api.get<AdmissionCycle[]>('/institutions/cycles')).data,
  });
  const { data: appointments } = useQuery({
    queryKey: ['appointments'],
    queryFn: async () => (await api.get<AppointmentItem[]>('/appointments')).data,
  });
  const { data: scholRecs } = useQuery({
    queryKey: ['schol-recs'],
    queryFn: async () => (await api.get<Array<{ scholarship_id: number; name: string; amount: number; eligible: boolean; match_probability: number }>>('/analytics/scholarship-recommendations')).data,
  });

  if (pLoading) return <LoadingState />;

  const apps = appsData || [];
  const totalMissing = apps.reduce((sum, a) => sum + (a.missing_documents?.length || 0), 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${user?.first_name}!`}
        subtitle={`Student ID: ${profile?.student_number || '—'} • Track your admissions journey in real time`}
        action={
          <Link to="/student/applications" className="btn-teal">
            Manage Applications <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Profile Completion" value={`${profile?.profile_completion_pct || 0}%`} icon={<GraduationCap className="h-5 w-5" />} accent="teal" />
        <StatCard label="Active Applications" value={apps.length} icon={<FileText className="h-5 w-5" />} accent="navy" />
        <StatCard label="Missing Documents" value={totalMissing} icon={<AlertCircle className="h-5 w-5" />} accent={totalMissing > 0 ? 'amber' : 'teal'} />
        <StatCard label="Cumulative GPA" value={profile?.calculated_gpa ? profile.calculated_gpa.toFixed(2) : '—'} icon={<Sparkles className="h-5 w-5" />} accent="blue" />
      </div>

      {/* Progress bar */}
      <div className="enterprise-card p-5">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-semibold text-navy-900">Admission Profile Readiness</span>
          <Link to="/student/profile" className="text-xs font-medium text-teal-700 hover:underline">Update Profile & Transcripts</Link>
        </div>
        <div className="w-full bg-slate-100 rounded-full h-2.5 overflow-hidden">
          <div className="bg-teal-600 h-2.5 rounded-full transition-all" style={{ width: `${profile?.profile_completion_pct || 0}%` }} />
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 enterprise-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-navy-900">My Applications</h2>
            <Link to="/student/applications" className="text-xs text-teal-700 hover:underline">View All</Link>
          </div>
          {apps.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">No applications yet. Start your first application today!</p>
          ) : (
            <div className="space-y-3">
              {apps.map((a) => (
                <div key={a.id} className="rounded-lg border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-navy-900">{a.program_name}</span>
                      <StatusBadge status={a.status} />
                    </div>
                    <p className="text-xs text-slate-500 mt-1">{a.application_number} • {a.cycle_name} • Fee: {a.fee_status}</p>
                    {a.missing_documents.length > 0 && (
                      <p className="text-xs text-amber-700 mt-1.5 flex items-center gap-1">
                        <AlertCircle className="h-3.5 w-3.5" /> Missing: {a.missing_documents.join(', ')}
                      </p>
                    )}
                  </div>
                  <Link to="/student/applications" className="btn-secondary text-xs py-1.5 px-3 shrink-0">Open</Link>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div className="enterprise-card p-5">
            <h2 className="text-sm font-semibold text-navy-900 mb-3 flex items-center gap-2">
              <Calendar className="h-4 w-4 text-teal-600" /> Upcoming Deadlines
            </h2>
            <div className="space-y-2.5">
              {(cycles || []).map((c) => (
                <div key={c.id} className="text-xs border-l-2 border-teal-500 pl-3 py-0.5">
                  <div className="font-semibold text-slate-800">{c.name}</div>
                  <div className="text-slate-500">Priority Deadline: {c.application_deadline}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="enterprise-card p-5">
            <h2 className="text-sm font-semibold text-navy-900 mb-3 flex items-center gap-2">
              <Wallet className="h-4 w-4 text-blue-600" /> Matched Scholarships
            </h2>
            <div className="space-y-2">
              {(scholRecs || []).slice(0, 3).map((s) => (
                <div key={s.scholarship_id} className="rounded-lg bg-slate-50 border border-slate-100 p-2.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-800">{s.name}</span>
                    <span className="text-teal-700 font-bold">${s.amount.toLocaleString()}</span>
                  </div>
                  <p className="text-[11px] text-slate-500 mt-0.5">Match score: {Math.round(s.match_probability * 100)}% • {s.eligible ? 'Eligible' : 'Review criteria'}</p>
                </div>
              ))}
            </div>
            <Link to="/student/scholarships" className="block text-xs text-teal-700 font-medium mt-3 hover:underline">Explore Scholarships →</Link>
          </div>

          {(appointments || []).length > 0 && (
            <div className="enterprise-card p-5">
              <h2 className="text-sm font-semibold text-navy-900 mb-2">Appointments</h2>
              {(appointments || []).slice(0, 2).map((ap) => (
                <div key={ap.id} className="text-xs py-1.5 border-b last:border-0 border-slate-100">
                  <p className="font-medium text-slate-800">{ap.title}</p>
                  <p className="text-slate-500">{new Date(ap.scheduled_at).toLocaleString()}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
