import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { GraduationCap, ArrowLeft } from 'lucide-react';
import { api, getApiErrorMessage } from '../api/client';
import { resolveHomeForRoles, useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

const registerSchema = z.object({
  first_name: z.string().min(1, 'First name is required'),
  last_name: z.string().min(1, 'Last name is required'),
  email: z.string().email('Enter a valid email address'),
  phone: z.string().optional(),
  password: z
    .string()
    .min(8, 'Minimum 8 characters')
    .regex(/[A-Z]/, 'Must include an uppercase letter')
    .regex(/[a-z]/, 'Must include a lowercase letter')
    .regex(/[0-9]/, 'Must include a digit'),
});

const DEMO_ACCOUNTS = [
  { label: 'Student', email: 'student@edusage.edu', role: 'Student Portal' },
  { label: 'Admin', email: 'admin@edusage.edu', role: 'Admission Admin' },
  { label: 'Reviewer', email: 'reviewer@edusage.edu', role: 'Faculty Reviewer' },
  { label: 'Counselor', email: 'counselor@edusage.edu', role: 'Counselor CRM' },
  { label: 'FinAid', email: 'finaid@edusage.edu', role: 'Financial Aid' },
  { label: 'Recruiter', email: 'recruiter@edusage.edu', role: 'Recruitment' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: z.infer<typeof loginSchema>) => {
    setSubmitting(true);
    try {
      const u = await login(values.email, values.password);
      notify(`Welcome back, ${u.first_name}!`, 'success');
      navigate(resolveHomeForRoles(u.roles));
    } catch (err) {
      notify(getApiErrorMessage(err, 'Invalid credentials'), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-2 text-navy-900 font-bold text-xl">
            <div className="h-10 w-10 rounded-xl bg-navy-900 text-white flex items-center justify-center">
              <GraduationCap className="h-6 w-6" />
            </div>
            Nexgile–EduSage
          </Link>
          <p className="text-sm text-slate-500 mt-1">Sign in to your admission & enrollment portal</p>
        </div>

        <div className="enterprise-card p-6 space-y-5">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email Address</label>
              <input type="email" {...register('email')} className="input-field" placeholder="you@edusage.edu" />
              {errors.email && <p className="text-xs text-rose-600 mt-1">{errors.email.message}</p>}
            </div>
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-xs font-medium text-slate-700">Password</label>
                <Link to="/reset-password" className="text-xs text-teal-700 hover:underline">Forgot password?</Link>
              </div>
              <input type="password" {...register('password')} className="input-field" placeholder="••••••••" />
              {errors.password && <p className="text-xs text-rose-600 mt-1">{errors.password.message}</p>}
            </div>
            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="pt-4 border-t border-slate-100">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
              Quick Demo Access (password: DemoPassword123!)
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {DEMO_ACCOUNTS.map((d) => (
                <button
                  key={d.email}
                  type="button"
                  onClick={() => {
                    setValue('email', d.email);
                    setValue('password', 'DemoPassword123!');
                  }}
                  className="text-left rounded-lg border border-slate-200 hover:border-teal-500 hover:bg-teal-50/40 px-2.5 py-2 transition"
                >
                  <div className="text-xs font-semibold text-navy-900">{d.label}</div>
                  <div className="text-[10px] text-slate-500 truncate">{d.role}</div>
                </button>
              ))}
            </div>
          </div>

          <p className="text-center text-xs text-slate-500">
            New student applicant?{' '}
            <Link to="/register" className="font-semibold text-teal-700 hover:underline">
              Create an account
            </Link>
          </p>
        </div>
        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-navy-900">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to portal home
          </Link>
        </div>
      </div>
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const { register: registerUser } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: z.infer<typeof registerSchema>) => {
    setSubmitting(true);
    try {
      await registerUser(values);
      notify('Account created! Welcome to Nexgile–EduSage.', 'success');
      navigate('/student');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-2 text-navy-900 font-bold text-xl">
            <div className="h-10 w-10 rounded-xl bg-navy-900 text-white flex items-center justify-center">
              <GraduationCap className="h-6 w-6" />
            </div>
            Nexgile–EduSage
          </Link>
          <p className="text-sm text-slate-500 mt-1">Create your prospective student account</p>
        </div>

        <div className="enterprise-card p-6">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">First Name</label>
                <input {...register('first_name')} className="input-field" />
                {errors.first_name && <p className="text-xs text-rose-600 mt-1">{errors.first_name.message}</p>}
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Last Name</label>
                <input {...register('last_name')} className="input-field" />
                {errors.last_name && <p className="text-xs text-rose-600 mt-1">{errors.last_name.message}</p>}
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email Address</label>
              <input type="email" {...register('email')} className="input-field" />
              {errors.email && <p className="text-xs text-rose-600 mt-1">{errors.email.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Phone (optional)</label>
              <input {...register('phone')} className="input-field" placeholder="+1-555-0199" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Password</label>
              <input type="password" {...register('password')} className="input-field" placeholder="8+ chars, upper, lower, digit" />
              {errors.password && <p className="text-xs text-rose-600 mt-1">{errors.password.message}</p>}
            </div>
            <button type="submit" disabled={submitting} className="btn-teal w-full py-2.5">
              {submitting ? 'Creating account...' : 'Create Student Account'}
            </button>
          </form>
          <p className="text-center text-xs text-slate-500 mt-4">
            Already registered? <Link to="/login" className="font-semibold text-teal-700 hover:underline">Sign In</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export const ResetPasswordPage: React.FC = () => {
  const { notify } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'confirm'>('request');

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const { data } = await api.post('/auth/password-reset/request', { email });
      if (data.reset_token_dev) setToken(data.reset_token_dev);
      notify(data.message, 'info');
      setStep('confirm');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/auth/password-reset/confirm', { token, new_password: newPassword });
      notify('Password updated! Please sign in.', 'success');
      navigate('/login');
    } catch (err) {
      notify(getApiErrorMessage(err), 'error');
    }
  };

  return (
    <div className="min-h-screen bg-[#f4f6f9] flex justify-center items-center px-4">
      <div className="enterprise-card p-6 w-full max-w-md space-y-4">
        <h2 className="text-lg font-bold text-navy-900">Reset Password</h2>
        {step === 'request' ? (
          <form onSubmit={requestReset} className="space-y-3">
            <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" placeholder="Enter your account email" />
            <button className="btn-primary w-full" type="submit">Request Reset Token</button>
          </form>
        ) : (
          <form onSubmit={confirmReset} className="space-y-3">
            <input required value={token} onChange={(e) => setToken(e.target.value)} className="input-field" placeholder="Reset token" />
            <input required type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="input-field" placeholder="New password (8+ chars, upper, lower, digit)" />
            <button className="btn-teal w-full" type="submit">Update Password</button>
          </form>
        )}
        <Link to="/login" className="block text-center text-xs text-slate-500 hover:text-navy-900">Back to Sign In</Link>
      </div>
    </div>
  );
};
