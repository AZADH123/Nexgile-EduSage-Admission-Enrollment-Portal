import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from 'recharts';
import {
  Bookmark,
  CalendarClock,
  Download,
  FileSpreadsheet,
  FileText,
  Layers,
  Plus,
  SlidersHorizontal,
  Trash2,
  TrendingUp,
} from 'lucide-react';
import { api, getApiErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { LoadingState, Modal, PageHeader, StatCard, StatusBadge } from '../../components/UI';

type TabKey = 'operational' | 'funnel' | 'cohorts' | 'forecasts' | 'reports';

export const AdminAnalyticsPage: React.FC = () => {
  const { notify } = useToast();
  const qc = useQueryClient();
  const [tab, setTab] = useState<TabKey>('operational');
  const [exportDataset, setExportDataset] = useState<'applications' | 'programs' | 'leads' | 'financial_aid'>('applications');

  // Cohort form
  const [cohortOpen, setCohortOpen] = useState(false);
  const [cohortForm, setCohortForm] = useState({
    name: '',
    code: '',
    academic_year: '2026-2027',
    target_applications: '150',
    target_enrollments: '60',
    target_yield_pct: '40',
    budget_allocation: '250000',
  });

  // Forecast form
  const [forecastForm, setForecastForm] = useState({
    name: 'Fall 2027 Baseline Forecast',
    application_growth_pct: '15',
    yield_rate_delta_pct: '5',
    aid_budget_pct_of_tuition: '18',
  });

  // Scenario sliders
  const [scenario, setScenario] = useState({
    tuition_change_pct: 5,
    aid_budget_change_pct: 10,
    yield_delta_pct: 5,
    capacity_change_pct: 10,
  });

  // Saved Report & Schedule forms
  const [reportForm, setReportForm] = useState({ name: '', report_type: 'EXECUTIVE', is_shared: true });
  const [schedForm, setSchedForm] = useState({ saved_report_id: '', frequency: 'WEEKLY', export_format: 'PDF', recipients: '' });

  const { data: operational, isLoading: opLoading } = useQuery({
    queryKey: ['analytics-operational'],
    queryFn: async () => (await api.get('/analytics/operational')).data,
  });

  const { data: funnel } = useQuery({
    queryKey: ['analytics-funnel'],
    queryFn: async () => (await api.get('/analytics/funnel')).data,
    enabled: tab === 'funnel',
  });

  const { data: cohorts } = useQuery({
    queryKey: ['analytics-cohorts'],
    queryFn: async () => (await api.get<Array<Record<string, unknown>>>('/analytics/cohorts')).data,
    enabled: tab === 'cohorts',
  });

  const { data: forecasts } = useQuery({
    queryKey: ['analytics-forecasts'],
    queryFn: async () => (await api.get<Array<Record<string, unknown>>>('/analytics/forecasts')).data,
    enabled: tab === 'forecasts',
  });

  const { data: scenarioRes, refetch: runScenario } = useQuery({
    queryKey: ['analytics-scenario', scenario],
    queryFn: async () => (await api.post('/analytics/scenarios', scenario)).data,
    enabled: tab === 'forecasts',
  });

  const { data: savedReports } = useQuery({
    queryKey: ['analytics-reports'],
    queryFn: async () => (await api.get<Array<Record<string, unknown>>>('/analytics/reports')).data,
    enabled: tab === 'reports',
  });

  const { data: schedules } = useQuery({
    queryKey: ['analytics-schedules'],
    queryFn: async () => (await api.get<Array<Record<string, unknown>>>('/analytics/schedules')).data,
    enabled: tab === 'reports',
  });

  const handleExport = async (format: 'csv' | 'excel' | 'pdf') => {
    try {
      const resp = await api.get(`/analytics/export?dataset=${exportDataset}&format=${format}`, {
        responseType: 'blob',
      });
      const ext = format === 'excel' ? 'xlsx' : format;
      const url = window.URL.createObjectURL(new Blob([resp.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `${exportDataset}_report.${ext}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      notify(`Exported ${exportDataset} (${ext.toUpperCase()})`, 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const createCohort = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/analytics/cohorts', {
        ...cohortForm,
        target_applications: Number(cohortForm.target_applications),
        target_enrollments: Number(cohortForm.target_enrollments),
        target_yield_pct: Number(cohortForm.target_yield_pct),
        budget_allocation: Number(cohortForm.budget_allocation),
      });
      setCohortOpen(false);
      qc.invalidateQueries({ queryKey: ['analytics-cohorts'] });
      notify('Cohort created!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const createForecast = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/analytics/forecasts', {
        name: forecastForm.name,
        application_growth_pct: Number(forecastForm.application_growth_pct),
        yield_rate_delta_pct: Number(forecastForm.yield_rate_delta_pct),
        aid_budget_pct_of_tuition: Number(forecastForm.aid_budget_pct_of_tuition),
      });
      qc.invalidateQueries({ queryKey: ['analytics-forecasts'] });
      notify('Advisory enrollment forecast saved!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const saveReport = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/analytics/reports', {
        ...reportForm,
        filters: { dataset: exportDataset },
      });
      setReportForm({ name: '', report_type: 'EXECUTIVE', is_shared: true });
      qc.invalidateQueries({ queryKey: ['analytics-reports'] });
      notify('Saved report view created!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const deleteReport = async (id: number) => {
    await api.delete(`/analytics/reports/${id}`);
    qc.invalidateQueries({ queryKey: ['analytics-reports'] });
    qc.invalidateQueries({ queryKey: ['analytics-schedules'] });
    notify('Report removed.', 'info');
  };

  const createSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/analytics/schedules', {
        saved_report_id: Number(schedForm.saved_report_id),
        frequency: schedForm.frequency,
        export_format: schedForm.export_format,
        recipients: schedForm.recipients.split(',').map((s) => s.trim()).filter(Boolean),
      });
      setSchedForm({ saved_report_id: '', frequency: 'WEEKLY', export_format: 'PDF', recipients: '' });
      qc.invalidateQueries({ queryKey: ['analytics-schedules'] });
      notify('Report schedule saved!', 'success');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  if (opLoading) return <LoadingState message="Loading live PostgreSQL analytics..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics, Forecasting & Exports"
        subtitle="Stage A reporting suite powered strictly by live PostgreSQL data"
        action={
          <div className="flex flex-wrap items-center gap-2">
            <select
              className="input-field py-1.5 text-xs w-36"
              value={exportDataset}
              onChange={(e) => setExportDataset(e.target.value as typeof exportDataset)}
            >
              <option value="applications">Applications</option>
              <option value="programs">Programs</option>
              <option value="leads">Leads</option>
              <option value="financial_aid">Financial Aid</option>
            </select>
            <button onClick={() => handleExport('csv')} className="btn-secondary text-xs py-1.5 px-3">
              <Download className="h-3.5 w-3.5" /> CSV
            </button>
            <button onClick={() => handleExport('excel')} className="btn-secondary text-xs py-1.5 px-3">
              <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-700" /> Excel
            </button>
            <button onClick={() => handleExport('pdf')} className="btn-teal text-xs py-1.5 px-3">
              <FileText className="h-3.5 w-3.5" /> PDF
            </button>
          </div>
        }
      />

      <div className="flex flex-wrap gap-1 border-b border-slate-200">
        {(
          [
            ['operational', 'Operational KPIs'],
            ['funnel', 'Enrollment Funnel'],
            ['cohorts', 'Cohorts'],
            ['forecasts', 'Forecasts & Scenarios'],
            ['reports', 'Saved Reports & Schedules'],
          ] as const
        ).map(([k, label]) => (
          <button
            key={k}
            onClick={() => setTab(k)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition ${
              tab === k ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'operational' && operational && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard label="Pending Doc Verifications" value={operational.documents.pending_verification} sublabel={`${operational.documents.verified} verified`} accent="amber" />
          <StatCard label="Missing-Doc Applications" value={operational.documents.applications_missing_docs} accent="rose" />
          <StatCard label="Review Queue Backlog" value={operational.reviews.in_queue} sublabel={`Avg Score: ${operational.reviews.average_rubric_score}%`} accent="navy" />
          <StatCard label="COI Recusals" value={operational.reviews.recused_coi} sublabel={`${operational.reviews.completed} completed`} accent="blue" />
          <StatCard label="App Fees Paid" value={operational.fees_and_deposits.application_fees_paid} sublabel={`${operational.fees_and_deposits.application_fees_unpaid} unpaid`} accent="teal" />
          <StatCard label="Deposits Paid" value={operational.fees_and_deposits.enrollment_deposits_paid} sublabel={`${operational.fees_and_deposits.enrollment_deposits_pending} pending`} accent="teal" />
          <StatCard label="Aid Need Pending" value={operational.financial_aid.pending_need_verification} accent="amber" />
          <StatCard label="Total Aid Awarded" value={`$${Number(operational.financial_aid.total_amount_awarded).toLocaleString()}`} sublabel={`${operational.financial_aid.total_awards_issued} awards`} accent="navy" />
        </div>
      )}

      {tab === 'funnel' && funnel && (
        <div className="enterprise-card p-5 space-y-5">
          <h2 className="text-base font-semibold text-navy-900">Recruitment → Application → Enrollment Funnel</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnel.stages}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="stage" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="grid sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {funnel.stages.map((st: { stage: string; count: number; step_conversion_pct: number }) => (
              <div key={st.stage} className="rounded-lg border border-slate-200 p-3 text-xs">
                <div className="text-slate-500">{st.stage}</div>
                <div className="text-xl font-bold text-navy-900 mt-1">{st.count}</div>
                <div className="text-teal-700 font-medium">{st.step_conversion_pct}% conv.</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'cohorts' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button onClick={() => setCohortOpen(true)} className="btn-teal text-xs">
              <Plus className="h-4 w-4" /> New Cohort
            </button>
          </div>
          <div className="enterprise-card p-5 overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase text-slate-500 border-b">
                  <th className="py-2">Cohort</th>
                  <th>Year</th>
                  <th>Apps (Actual / Target)</th>
                  <th>Enrolled (Actual / Target)</th>
                  <th>Yield</th>
                  <th>Budget</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(cohorts || []).length === 0 ? (
                  <tr><td colSpan={6} className="py-6 text-center text-slate-400">No cohorts defined yet. Click “New Cohort” to track targets vs actuals.</td></tr>
                ) : (
                  (cohorts || []).map((c) => (
                    <tr key={String(c.id)}>
                      <td className="py-2.5 font-semibold text-navy-900">{String(c.name)} <span className="font-mono text-xs text-slate-400">({String(c.code)})</span></td>
                      <td>{String(c.academic_year)}</td>
                      <td>{String(c.actual_applications)} / {String(c.target_applications)}</td>
                      <td>{String(c.actual_enrolled)} / {String(c.target_enrollments)}</td>
                      <td className="font-semibold text-teal-700">{String(c.actual_yield_pct)}% <span className="text-xs text-slate-400">(tgt {String(c.target_yield_pct)}%)</span></td>
                      <td>${Number(c.budget_allocation).toLocaleString()}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'forecasts' && (
        <div className="space-y-6">
          <div className="grid lg:grid-cols-2 gap-6">
            <form onSubmit={createForecast} className="enterprise-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-teal-600" /> Save Enrollment Forecast (Advisory)
              </h2>
              <input required className="input-field" value={forecastForm.name} onChange={(e) => setForecastForm({ ...forecastForm, name: e.target.value })} placeholder="Forecast name" />
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="text-[11px] text-slate-500">App Growth %</label>
                  <input type="number" className="input-field" value={forecastForm.application_growth_pct} onChange={(e) => setForecastForm({ ...forecastForm, application_growth_pct: e.target.value })} />
                </div>
                <div>
                  <label className="text-[11px] text-slate-500">Yield Delta %</label>
                  <input type="number" className="input-field" value={forecastForm.yield_rate_delta_pct} onChange={(e) => setForecastForm({ ...forecastForm, yield_rate_delta_pct: e.target.value })} />
                </div>
                <div>
                  <label className="text-[11px] text-slate-500">Aid % Tuition</label>
                  <input type="number" className="input-field" value={forecastForm.aid_budget_pct_of_tuition} onChange={(e) => setForecastForm({ ...forecastForm, aid_budget_pct_of_tuition: e.target.value })} />
                </div>
              </div>
              <button type="submit" className="btn-teal text-xs w-full">Generate & Persist Forecast</button>
            </form>

            <div className="enterprise-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-2">
                <SlidersHorizontal className="h-4 w-4 text-blue-600" /> Capacity & Budget Scenario Simulator
              </h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                {(
                  [
                    ['tuition_change_pct', 'Tuition Change %'],
                    ['aid_budget_change_pct', 'Aid Budget Change %'],
                    ['yield_delta_pct', 'Yield Delta %'],
                    ['capacity_change_pct', 'Capacity Change %'],
                  ] as const
                ).map(([key, label]) => (
                  <label key={key} className="space-y-1">
                    <span className="flex justify-between"><span>{label}</span><strong>{scenario[key]}%</strong></span>
                    <input type="range" min="-30" max="50" value={scenario[key]} onChange={(e) => setScenario({ ...scenario, [key]: Number(e.target.value) })} className="w-full accent-teal-600" />
                  </label>
                ))}
              </div>
              {scenarioRes && (
                <div className="grid grid-cols-2 gap-2 pt-2 text-xs">
                  <div className="rounded bg-slate-50 p-2.5 border">Capacity: <strong>{scenarioRes.totals.baseline_capacity} → {scenarioRes.totals.scenario_capacity}</strong></div>
                  <div className="rounded bg-teal-50 p-2.5 border border-teal-200">Scenario Net Rev: <strong>${Number(scenarioRes.totals.scenario_net_revenue).toLocaleString()}</strong></div>
                </div>
              )}
              <button type="button" onClick={() => runScenario()} className="btn-secondary text-xs w-full">Recompute Scenario</button>
            </div>
          </div>

          <div className="enterprise-card p-5 overflow-x-auto">
            <h3 className="text-sm font-semibold text-navy-900 mb-3">Saved Advisory Forecasts</h3>
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs uppercase text-slate-500 border-b"><th className="py-2">Name</th><th>Apps</th><th>Accepted</th><th>Enrolled</th><th>Yield</th><th>Net Tuition</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {(forecasts || []).map((f) => (
                  <tr key={String(f.id)}>
                    <td className="py-2 font-medium">{String(f.name)}</td>
                    <td>{String(f.projected_applications)}</td>
                    <td>{String(f.projected_accepted)}</td>
                    <td className="font-semibold text-teal-700">{String(f.projected_enrolled)}</td>
                    <td>{String(f.projected_yield_pct)}%</td>
                    <td>${Number(f.projected_net_tuition).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'reports' && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="enterprise-card p-5 space-y-4">
            <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-2"><Bookmark className="h-4 w-4 text-teal-600" /> Saved Reports</h2>
            <form onSubmit={saveReport} className="space-y-2.5">
              <input required className="input-field" placeholder="Report title" value={reportForm.name} onChange={(e) => setReportForm({ ...reportForm, name: e.target.value })} />
              <div className="flex gap-2">
                <select className="input-field flex-1" value={reportForm.report_type} onChange={(e) => setReportForm({ ...reportForm, report_type: e.target.value })}>
                  {['EXECUTIVE', 'OPERATIONAL', 'FUNNEL', 'COHORT', 'FINANCIAL', 'RECRUITMENT'].map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
                <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={reportForm.is_shared} onChange={(e) => setReportForm({ ...reportForm, is_shared: e.target.checked })} /> Share</label>
                <button type="submit" className="btn-teal text-xs">Save</button>
              </div>
            </form>
            <div className="space-y-2">
              {(savedReports || []).map((r) => (
                <div key={String(r.id)} className="border rounded-lg p-3 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-semibold text-navy-900">{String(r.name)}</div>
                    <div className="text-slate-500">{String(r.report_type)} • {r.is_shared ? 'Shared' : 'Private'}</div>
                  </div>
                  <button onClick={() => deleteReport(Number(r.id))} className="text-slate-400 hover:text-rose-600"><Trash2 className="h-4 w-4" /></button>
                </div>
              ))}
            </div>
          </div>

          <div className="enterprise-card p-5 space-y-4">
            <h2 className="text-sm font-semibold text-navy-900 flex items-center gap-2"><CalendarClock className="h-4 w-4 text-blue-600" /> Scheduled Deliveries</h2>
            <form onSubmit={createSchedule} className="space-y-2.5">
              <select required className="input-field" value={schedForm.saved_report_id} onChange={(e) => setSchedForm({ ...schedForm, saved_report_id: e.target.value })}>
                <option value="">Select saved report...</option>
                {(savedReports || []).map((r) => <option key={String(r.id)} value={String(r.id)}>{String(r.name)}</option>)}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <select className="input-field" value={schedForm.frequency} onChange={(e) => setSchedForm({ ...schedForm, frequency: e.target.value })}>
                  <option value="DAILY">Daily</option>
                  <option value="WEEKLY">Weekly</option>
                  <option value="MONTHLY">Monthly</option>
                </select>
                <select className="input-field" value={schedForm.export_format} onChange={(e) => setSchedForm({ ...schedForm, export_format: e.target.value })}>
                  <option value="CSV">CSV</option>
                  <option value="EXCEL">Excel (.xlsx)</option>
                  <option value="PDF">PDF</option>
                </select>
              </div>
              <input required className="input-field" placeholder="Recipients (comma-separated emails)" value={schedForm.recipients} onChange={(e) => setSchedForm({ ...schedForm, recipients: e.target.value })} />
              <button type="submit" className="btn-primary text-xs w-full">Schedule Report</button>
            </form>
            <div className="space-y-2">
              {(schedules || []).map((s) => (
                <div key={String(s.id)} className="border rounded-lg p-3 text-xs flex justify-between items-center">
                  <div>
                    <div className="font-semibold text-navy-900">{String(s.saved_report_name || 'Report')} ({String(s.frequency)} • {String(s.export_format)})</div>
                    <div className="text-slate-500">{(s.recipients as string[]).join(', ')}</div>
                  </div>
                  <StatusBadge status={String(s.last_status)} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      <Modal open={cohortOpen} title="Create Admissions Cohort" onClose={() => setCohortOpen(false)}>
        <form onSubmit={createCohort} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input required className="input-field" placeholder="Cohort Name" value={cohortForm.name} onChange={(e) => setCohortForm({ ...cohortForm, name: e.target.value })} />
            <input required className="input-field" placeholder="Code (e.g. COH-2027)" value={cohortForm.code} onChange={(e) => setCohortForm({ ...cohortForm, code: e.target.value })} />
            <input required className="input-field" placeholder="Academic Year" value={cohortForm.academic_year} onChange={(e) => setCohortForm({ ...cohortForm, academic_year: e.target.value })} />
            <input type="number" className="input-field" placeholder="Target Apps" value={cohortForm.target_applications} onChange={(e) => setCohortForm({ ...cohortForm, target_applications: e.target.value })} />
            <input type="number" className="input-field" placeholder="Target Enrollments" value={cohortForm.target_enrollments} onChange={(e) => setCohortForm({ ...cohortForm, target_enrollments: e.target.value })} />
            <input type="number" className="input-field" placeholder="Aid Budget USD" value={cohortForm.budget_allocation} onChange={(e) => setCohortForm({ ...cohortForm, budget_allocation: e.target.value })} />
          </div>
          <button type="submit" className="btn-teal w-full"><Layers className="h-4 w-4" /> Save Cohort</button>
        </form>
      </Modal>
    </div>
  );
};
