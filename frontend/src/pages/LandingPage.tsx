import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { GraduationCap, ArrowRight, Bot, ShieldCheck, BarChart3, Calendar, CheckCircle2 } from 'lucide-react';
import { api, getApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { ChatbotDrawer } from '../components/ChatbotDrawer';
import type { EventItem, PaginatedResponse, Program } from '../types';

export const LandingPage: React.FC = () => {
  const { isAuthenticated, getDefaultHome } = useAuth();
  const { notify } = useToast();
  const [chatOpen, setChatOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    interested_program_id: '',
    gpa_estimate: '',
    inquiry_message: '',
  });

  const { data: programs } = useQuery({
    queryKey: ['public-programs'],
    queryFn: async () => (await api.get<PaginatedResponse<Program>>('/programs?page_size=6')).data.items,
  });

  const { data: events } = useQuery({
    queryKey: ['public-events'],
    queryFn: async () => (await api.get<EventItem[]>('/events')).data.slice(0, 3),
  });

  const handleInquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.post('/leads/capture', {
        first_name: form.first_name,
        last_name: form.last_name,
        email: form.email,
        phone: form.phone || undefined,
        interested_program_id: form.interested_program_id ? Number(form.interested_program_id) : undefined,
        gpa_estimate: form.gpa_estimate ? Number(form.gpa_estimate) : undefined,
        inquiry_message: form.inquiry_message || undefined,
        source: 'Landing Page',
      });
      setSubmitted(true);
      notify('Thank you! An admissions counselor will contact you shortly.', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f4f6f9] text-slate-900">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-navy-900 flex items-center justify-center text-white">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div>
              <span className="font-bold text-navy-900">Nexgile–EduSage</span>
              <span className="hidden sm:inline text-xs text-slate-500 ml-2">Admissions Portal</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={() => setChatOpen(true)} className="btn-secondary text-xs py-1.5 px-3">
              <Bot className="h-4 w-4 text-teal-600" /> Ask AI
            </button>
            {isAuthenticated ? (
              <Link to={getDefaultHome()} className="btn-primary text-xs py-2 px-4">
                Open Portal <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="text-sm font-medium text-slate-700 hover:text-navy-900">
                  Sign In
                </Link>
                <Link to="/register" className="btn-teal text-xs py-2 px-4">
                  Apply Now
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="bg-navy-900 text-white py-16 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-teal-600/20 border border-teal-500/30 px-3 py-1 text-xs font-medium text-teal-200">
              Fall 2027 Admissions Now Open
            </div>
            <h1 className="text-3xl sm:text-5xl font-bold leading-tight tracking-tight">
              AI-Powered Admission & Enrollment Management
            </h1>
            <p className="text-slate-300 text-base sm:text-lg max-w-2xl leading-relaxed">
              One unified enterprise platform connecting prospective students, holistic faculty reviewers, counselors, financial aid officers, and recruitment teams with transparent, human-approved workflows.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link to="/register" className="btn-teal px-6 py-3 text-sm">
                Start Student Application <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/login" className="inline-flex items-center gap-2 px-6 py-3 text-sm font-medium rounded-lg border border-white/25 text-white hover:bg-white/10 transition">
                Staff & Reviewer Login
              </Link>
            </div>
            <div className="grid grid-cols-3 gap-4 pt-4 border-t border-white/10 max-w-lg text-xs text-slate-300">
              <div className="flex items-center gap-2"><ShieldCheck className="h-4 w-4 text-teal-400" /> Human-Approved AI</div>
              <div className="flex items-center gap-2"><Bot className="h-4 w-4 text-teal-400" /> RAG Assistant</div>
              <div className="flex items-center gap-2"><BarChart3 className="h-4 w-4 text-teal-400" /> Live Analytics</div>
            </div>
          </div>

          {/* Lead Capture Card */}
          <div className="lg:col-span-5">
            <div className="bg-white text-slate-900 rounded-2xl shadow-xl p-6 border border-slate-200">
              <h2 className="text-lg font-bold text-navy-900">Request Program Information</h2>
              <p className="text-xs text-slate-500 mt-0.5 mb-4">Connect directly with an admissions counselor.</p>
              {submitted ? (
                <div className="py-8 text-center space-y-2">
                  <CheckCircle2 className="h-10 w-10 text-teal-600 mx-auto" />
                  <p className="font-semibold text-navy-900">Inquiry Received!</p>
                  <p className="text-xs text-slate-500">Your inquiry has been logged in our CRM and scored for counselor follow-up.</p>
                </div>
              ) : (
                <form onSubmit={handleInquiry} className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <input required placeholder="First name" className="input-field" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
                    <input required placeholder="Last name" className="input-field" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
                  </div>
                  <input required type="email" placeholder="Email address" className="input-field" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                  <div className="grid grid-cols-2 gap-3">
                    <input placeholder="Phone (optional)" className="input-field" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                    <input type="number" step="0.01" min="0" max="4" placeholder="GPA (0-4.0)" className="input-field" value={form.gpa_estimate} onChange={(e) => setForm({ ...form, gpa_estimate: e.target.value })} />
                  </div>
                  <select className="input-field" value={form.interested_program_id} onChange={(e) => setForm({ ...form, interested_program_id: e.target.value })}>
                    <option value="">Select program of interest...</option>
                    {(programs || []).map((p) => (
                      <option key={p.id} value={p.id}>{p.name} ({p.degree_level})</option>
                    ))}
                  </select>
                  <textarea rows={2} placeholder="Questions about scholarships, deadlines, or eligibility..." className="input-field" value={form.inquiry_message} onChange={(e) => setForm({ ...form, inquiry_message: e.target.value })} />
                  <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
                    {submitting ? 'Submitting...' : 'Submit Inquiry'}
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Programs */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14">
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-navy-900">Featured Academic Programs</h2>
          <p className="text-sm text-slate-500 mt-1">Explore live programs retrieved directly from our institutional catalog.</p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {(programs || []).map((p) => (
            <div key={p.id} className="enterprise-card p-5 flex flex-col justify-between hover:border-teal-400 transition">
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-teal-700 bg-teal-50 px-2.5 py-0.5 rounded-full">
                    {p.degree_level}
                  </span>
                  <span className="text-xs text-slate-500 font-mono">{p.code}</span>
                </div>
                <h3 className="font-bold text-navy-900 text-base">{p.name}</h3>
                <p className="text-xs text-slate-500 mt-1.5 line-clamp-2">{p.description}</p>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-600">
                <span>Min GPA: <strong>{p.min_gpa.toFixed(1)}</strong></span>
                <span>Tuition: <strong>${p.tuition_fee.toLocaleString()}</strong></span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Upcoming Events */}
      {(events || []).length > 0 && (
        <section className="bg-white border-t border-slate-200 py-12 px-4 sm:px-6">
          <div className="max-w-7xl mx-auto">
            <h2 className="text-xl font-bold text-navy-900 mb-6 flex items-center gap-2">
              <Calendar className="h-5 w-5 text-teal-600" /> Upcoming Recruitment Events
            </h2>
            <div className="grid md:grid-cols-3 gap-5">
              {(events || []).map((ev) => (
                <div key={ev.id} className="rounded-xl border border-slate-200 p-5 bg-slate-50/50">
                  <span className="text-[11px] font-semibold uppercase text-blue-700 bg-blue-50 px-2 py-0.5 rounded-full">
                    {ev.event_type}
                  </span>
                  <h3 className="font-semibold text-navy-900 mt-2">{ev.title}</h3>
                  <p className="text-xs text-slate-500 mt-1">{new Date(ev.start_time).toLocaleString()}</p>
                  <p className="text-xs text-slate-600 mt-2 line-clamp-2">{ev.description}</p>
                  <Link to="/register" className="inline-flex items-center gap-1 text-xs font-medium text-teal-700 mt-3 hover:underline">
                    Register in Student Portal <ArrowRight className="h-3 w-3" />
                  </Link>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      <footer className="bg-navy-900 text-slate-400 text-xs py-6 text-center">
        © 2026 Nexgile–EduSage University. Enterprise Admission & Enrollment Management Portal.
      </footer>
      <ChatbotDrawer open={chatOpen} onClose={() => setChatOpen(false)} />
    </div>
  );
};
