import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from 'recharts';
import { Calendar, Megaphone, Plus, QrCode, Users } from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatCard } from '../../components/UI';
import type { Campaign, EventItem } from '../../types';

export const RecruitmentDashboard: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [campOpen, setCampOpen] = useState(false);
  const [campForm, setCampForm] = useState({ name: '', slug: '', channel: 'Search', budget: '20000', target_leads: '150', landing_page_headline: '' });
  const [evOpen, setEvOpen] = useState(false);
  const [evForm, setEvForm] = useState({ title: '', event_type: 'VIRTUAL', start_time: '', end_time: '', capacity: '100', description: '' });
  const [checkInEventId, setCheckInEventId] = useState('');
  const [qrToken, setQrToken] = useState('');

  const { data: campaigns, isLoading } = useQuery({
    queryKey: ['campaigns'],
    queryFn: async () => (await api.get<Campaign[]>('/leads/campaigns')).data,
  });
  const { data: funnel } = useQuery({
    queryKey: ['funnel'],
    queryFn: async () => (await api.get<{ total_leads: number; stages: Array<{ stage: string; count: number }> }>('/leads/funnel')).data,
  });
  const { data: events } = useQuery({
    queryKey: ['events'],
    queryFn: async () => (await api.get<EventItem[]>('/events')).data,
  });

  if (isLoading) return <LoadingState />;

  const totalRegs = (events || []).reduce((s, e) => s + e.registration_count, 0);
  const totalCheckedIn = (events || []).reduce((s, e) => s + e.checked_in_count, 0);

  const createCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/leads/campaigns', { ...campForm, budget: Number(campForm.budget), target_leads: Number(campForm.target_leads) });
      setCampOpen(false);
      qc.invalidateQueries({ queryKey: ['campaigns'] });
      notify('Recruitment campaign launched!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const createEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/events', {
        ...evForm,
        start_time: new Date(evForm.start_time).toISOString(),
        end_time: new Date(evForm.end_time).toISOString(),
        capacity: Number(evForm.capacity),
      });
      setEvOpen(false);
      qc.invalidateQueries({ queryKey: ['events'] });
      notify('Event published!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const handleCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const { data } = await api.post(`/events/${checkInEventId}/check-in`, { qr_code_token: qrToken });
      setQrToken('');
      qc.invalidateQueries({ queryKey: ['events'] });
      notify(`Checked in ${data.attendee_name}!`, 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Recruitment, Campaigns & Events"
        subtitle="Track acquisition channels, conversion funnels, campus/virtual events, and QR check-in"
        action={
          <div className="flex gap-2">
            <button onClick={() => setCampOpen(true)} className="btn-secondary text-xs"><Plus className="h-4 w-4" /> Campaign</button>
            <button onClick={() => setEvOpen(true)} className="btn-teal text-xs"><Plus className="h-4 w-4" /> Event</button>
          </div>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Active Campaigns" value={(campaigns || []).length} icon={<Megaphone className="h-5 w-5" />} accent="navy" />
        <StatCard label="Total Leads" value={funnel?.total_leads || 0} icon={<Users className="h-5 w-5" />} accent="teal" />
        <StatCard label="Event Registrations" value={totalRegs} icon={<Calendar className="h-5 w-5" />} accent="blue" />
        <StatCard label="Checked-In Attendance" value={totalCheckedIn} icon={<QrCode className="h-5 w-5" />} accent="amber" />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="enterprise-card p-5">
          <h2 className="text-sm font-semibold text-navy-900 mb-4">Lead Conversion Funnel</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnel?.stages || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#102a43" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <form onSubmit={handleCheckIn} className="enterprise-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-2"><QrCode className="h-4 w-4 text-teal-600" /> Event QR-Code Check-In Console</h2>
          <select required className="input-field" value={checkInEventId} onChange={(e) => setCheckInEventId(e.target.value)}>
            <option value="">Select event...</option>
            {(events || []).map((ev) => <option key={ev.id} value={ev.id}>{ev.title}</option>)}
          </select>
          <input required className="input-field font-mono" placeholder="Enter QR token (e.g. QR-1-MEERA202)" value={qrToken} onChange={(e) => setQrToken(e.target.value)} />
          <button type="submit" className="btn-teal w-full">Verify & Check In Attendee</button>
        </form>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {(campaigns || []).map((c) => (
          <div key={c.id} className="enterprise-card p-5 text-sm space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="font-bold text-navy-900">{c.name}</span>
              <span className="text-xs font-semibold text-teal-700 bg-teal-50 px-2 py-0.5 rounded-full">{c.channel}</span>
            </div>
            <p className="text-xs text-slate-500">Leads: <strong>{c.lead_count}/{c.target_leads}</strong> • Converted: <strong>{c.converted_count}</strong></p>
            <p className="text-xs text-slate-500">Budget: ${c.spent.toLocaleString()} / ${c.budget.toLocaleString()}</p>
          </div>
        ))}
      </div>

      <Modal open={campOpen} title="Launch Recruitment Campaign" onClose={() => setCampOpen(false)}>
        <form onSubmit={createCampaign} className="space-y-3">
          <input required className="input-field" placeholder="Campaign Name" value={campForm.name} onChange={(e) => setCampForm({ ...campForm, name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <input required className="input-field" placeholder="slug-url" value={campForm.slug} onChange={(e) => setCampForm({ ...campForm, slug: e.target.value })} />
            <input required className="input-field" placeholder="Channel (Search/Social/Fair)" value={campForm.channel} onChange={(e) => setCampForm({ ...campForm, channel: e.target.value })} />
            <input type="number" className="input-field" placeholder="Budget USD" value={campForm.budget} onChange={(e) => setCampForm({ ...campForm, budget: e.target.value })} />
            <input type="number" className="input-field" placeholder="Target Leads" value={campForm.target_leads} onChange={(e) => setCampForm({ ...campForm, target_leads: e.target.value })} />
          </div>
          <input className="input-field" placeholder="Landing Page Headline" value={campForm.landing_page_headline} onChange={(e) => setCampForm({ ...campForm, landing_page_headline: e.target.value })} />
          <button type="submit" className="btn-teal w-full">Create Campaign</button>
        </form>
      </Modal>

      <Modal open={evOpen} title="Create Recruitment Event" onClose={() => setEvOpen(false)}>
        <form onSubmit={createEvent} className="space-y-3">
          <input required className="input-field" placeholder="Event Title" value={evForm.title} onChange={(e) => setEvForm({ ...evForm, title: e.target.value })} />
          <select className="input-field" value={evForm.event_type} onChange={(e) => setEvForm({ ...evForm, event_type: e.target.value })}>
            {['VIRTUAL', 'CAMPUS', 'HYBRID', 'INTERVIEW'].map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <input required type="datetime-local" className="input-field" value={evForm.start_time} onChange={(e) => setEvForm({ ...evForm, start_time: e.target.value })} />
            <input required type="datetime-local" className="input-field" value={evForm.end_time} onChange={(e) => setEvForm({ ...evForm, end_time: e.target.value })} />
          </div>
          <textarea rows={2} className="input-field" placeholder="Description" value={evForm.description} onChange={(e) => setEvForm({ ...evForm, description: e.target.value })} />
          <button type="submit" className="btn-teal w-full">Publish Event</button>
        </form>
      </Modal>
    </div>
  );
};
