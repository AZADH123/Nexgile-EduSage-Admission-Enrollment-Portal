import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Calendar, QrCode, Video } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { PageHeader, StatusBadge } from '../../components/UI';
import type { AppointmentItem, EventItem } from '../../types';

export const StudentEventsPage: React.FC = () => {
  const { user } = useAuth();
  const { notify } = useToast();
  const qc = useQueryClient();
  const [qrTokens, setQrTokens] = useState<Record<number, string>>({});
  const [appt, setAppt] = useState({ counselor_id: '', title: 'Application Advising Session', scheduled_at: '', notes: '' });

  const { data: events } = useQuery({
    queryKey: ['events'],
    queryFn: async () => (await api.get<EventItem[]>('/events')).data,
  });
  const { data: counselors } = useQuery({
    queryKey: ['counselors'],
    queryFn: async () => (await api.get<Array<{ id: number; full_name: string; email: string }>>('/appointments/counselors')).data,
  });
  const { data: appointments } = useQuery({
    queryKey: ['appointments'],
    queryFn: async () => (await api.get<AppointmentItem[]>('/appointments')).data,
  });

  const registerEvent = async (eventId: number) => {
    try {
      const { data } = await api.post(`/events/${eventId}/register`, {
        attendee_name: user?.full_name || 'Student',
        attendee_email: user?.email || '',
      });
      setQrTokens((prev) => ({ ...prev, [eventId]: data.qr_code_token }));
      qc.invalidateQueries({ queryKey: ['events'] });
      notify(`Registered! Your QR token is ${data.qr_code_token}`, 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const bookAppointment = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/appointments', {
        counselor_id: Number(appt.counselor_id),
        title: appt.title,
        scheduled_at: new Date(appt.scheduled_at).toISOString(),
        notes: appt.notes || undefined,
      });
      qc.invalidateQueries({ queryKey: ['appointments'] });
      setAppt({ counselor_id: '', title: 'Application Advising Session', scheduled_at: '', notes: '' });
      notify('Appointment booked!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Events & Counselor Advising" subtitle="Register for campus/virtual sessions and schedule 1-on-1 counseling" />

      <div className="grid md:grid-cols-2 gap-5">
        {(events || []).map((ev) => (
          <div key={ev.id} className="enterprise-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase px-2.5 py-0.5 rounded-full bg-teal-50 text-teal-700">{ev.event_type}</span>
              <span className="text-xs text-slate-500">{ev.registration_count}/{ev.capacity} registered</span>
            </div>
            <h3 className="font-bold text-navy-900">{ev.title}</h3>
            <p className="text-xs text-slate-500">{ev.description}</p>
            <div className="text-xs text-slate-600 flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5 text-teal-600" /> {new Date(ev.start_time).toLocaleString()}
            </div>
            {qrTokens[ev.id] ? (
              <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-800 flex items-center gap-2">
                <QrCode className="h-4 w-4" /> Registered! Check-In Token: <strong className="font-mono">{qrTokens[ev.id]}</strong>
              </div>
            ) : (
              <button onClick={() => registerEvent(ev.id)} className="btn-teal text-xs">Register & Get QR Token</button>
            )}
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form onSubmit={bookAppointment} className="enterprise-card p-5 space-y-3">
          <h2 className="text-base font-semibold text-navy-900">Book Counselor Appointment</h2>
          <select required className="input-field" value={appt.counselor_id} onChange={(e) => setAppt({ ...appt, counselor_id: e.target.value })}>
            <option value="">Select counselor...</option>
            {(counselors || []).map((c) => <option key={c.id} value={c.id}>{c.full_name} ({c.email})</option>)}
          </select>
          <input required className="input-field" value={appt.title} onChange={(e) => setAppt({ ...appt, title: e.target.value })} placeholder="Topic" />
          <input required type="datetime-local" className="input-field" value={appt.scheduled_at} onChange={(e) => setAppt({ ...appt, scheduled_at: e.target.value })} />
          <textarea rows={2} className="input-field" value={appt.notes} onChange={(e) => setAppt({ ...appt, notes: e.target.value })} placeholder="Questions for counselor..." />
          <button type="submit" className="btn-primary text-xs">Schedule Session</button>
        </form>

        <div className="enterprise-card p-5 space-y-3">
          <h2 className="text-base font-semibold text-navy-900">My Scheduled Appointments</h2>
          {(appointments || []).length === 0 ? (
            <p className="text-sm text-slate-500">No upcoming appointments.</p>
          ) : (
            (appointments || []).map((a) => (
              <div key={a.id} className="rounded-lg border border-slate-200 p-3 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-navy-900">{a.title}</span>
                  <StatusBadge status={a.status} />
                </div>
                <p className="text-slate-600">{new Date(a.scheduled_at).toLocaleString()} • {a.counselor_name}</p>
                {a.meeting_link && <a href={a.meeting_link} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-teal-700 hover:underline"><Video className="h-3 w-3" /> Join Link</a>}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
