"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { API_BASE_URL } from "@/lib/api-config";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import Link from "next/link";
import { ThemeToggle } from "@/components/theme/ThemeToggle";
import { PageHeader } from "@/components/ui/Workspace";
import { ResearchPreferences } from "@/components/market/ResearchPreferences";
import { User as UserIcon, ShieldCheck, Save, CheckCircle2, AlertCircle } from "lucide-react";

function ProfileContent() {
  const { user, accessToken } = useAuth();

  const [phoneNumber, setPhoneNumber] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("beginner");
  const [preferredMarket, setPreferredMarket] = useState("NSE");
  const [bio, setBio] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [consents, setConsents] = useState<Record<string, boolean | null>>({});
  const [loadFailed, setLoadFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!accessToken) {
      queueMicrotask(() => setLoading(false));
      return;
    }

    Promise.all([fetch(`${API_BASE_URL}/api/v1/users/me/profile`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    })
      .then((res) => {
        if (res.ok) return res.json();
        throw new Error("Failed to load profile");
      })
      , fetch(`${API_BASE_URL}/api/v1/users/me/consents`).then(response => { if (!response.ok) throw new Error("Consent records unavailable"); return response.json(); })]).then(([data, records]) => {
        setConsents(records); setLoadFailed(false);
        if (data.phone_number) setPhoneNumber(data.phone_number);
        if (data.experience_level) setExperienceLevel(data.experience_level);
        if (data.preferred_market) setPreferredMarket(data.preferred_market);
        if (data.bio) setBio(data.bio);
      })
      .catch(() => { setLoadFailed(true); setError("Profile or consent records could not be loaded. Retry before saving."); })
      .finally(() => setLoading(false));
  }, [accessToken, attempt]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;

    setSaving(true);
    setMessage(null);
    setError(null);

    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/users/me/profile`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify({
          phone_number: phoneNumber,
          experience_level: experienceLevel,
          preferred_market: preferredMarket,
          bio,
        }),
      });

      if (!res.ok) throw new Error("Failed to save profile changes");

      setMessage("Profile details saved successfully.");
    } catch (err: any) {
      setError(err.message || "Failed to update profile");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <PageHeader title="Settings" description="Manage your profile, workspace preferences and account records." />
      {loadFailed && <button onClick={() => { setError(null); setLoading(true); setAttempt(value => value + 1); }} className="rounded-md border border-border px-3 py-2 text-sm">Retry profile</button>}
      
      {/* Header Banner */}
      <div className="p-8 rounded-xl bg-surface-card border border-border flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 ">
        <div className="flex min-w-0 items-center gap-4">
          <div className="w-16 h-16 shrink-0 rounded-xl bg-brand-primary text-white flex items-center justify-center font-semibold text-2xl ">
            {user?.full_name?.[0]?.toUpperCase() || "U"}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="section-heading">{user?.full_name}</h2>
              {user?.is_verified ? (
                <span className="px-2 py-0.5 rounded bg-financial-profit/20 text-financial-profit text-xs font-bold flex items-center gap-1">
                  <CheckCircle2 className="w-3 h-3" /> VERIFIED
                </span>
              ) : (
                <a href="/verify-email" className="px-2 py-0.5 rounded border border-border bg-surface-elevated text-txt-primary text-xs font-bold">
                  UNVERIFIED (Verify Now)
                </a>
              )}
            </div>
            <p className="break-all text-xs text-txt-muted font-mono">{user?.email}</p>
          </div>
        </div>

        <Link href="/wallet" className="secondary-button">View cash &amp; activity</Link>
      </div>

      {message && (
        <div className="p-4 rounded-lg bg-financial-profit/10 border border-financial-profit/30 text-financial-profit text-xs flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-lg bg-financial-loss/10 border border-financial-loss/30 text-financial-loss text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Form Grid */}
      <form onSubmit={handleSave} className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Main Details */}
        <div className="md:col-span-2 p-6 rounded-xl bg-surface-card border border-border space-y-4">
          <h2 className="text-base font-bold text-txt-primary mb-2 flex items-center gap-2">
            <UserIcon className="w-5 h-5 text-brand-bright" /> Profile Information
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="profile-field-1" className="block text-xs font-semibold text-txt-secondary mb-1">Phone Number (Optional)</label>
              <input id="profile-field-1"
                type="text"
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="+91 98765 43210"
                className="w-full px-3.5 py-2.5 rounded-lg bg-surface-main border border-border text-txt-primary text-xs focus:outline-none focus:border-brand-primary"
              />
            </div>

            <div>
              <label htmlFor="profile-field-2" className="block text-xs font-semibold text-txt-secondary mb-1">Preferred Stock Market</label>
              <select id="profile-field-2"
                value={preferredMarket}
                onChange={(e) => setPreferredMarket(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-lg bg-surface-main border border-border text-txt-primary text-xs focus:outline-none focus:border-brand-primary"
              >
                <option value="NSE">NSE (National Stock Exchange of India)</option>
                <option value="BSE">BSE (Bombay Stock Exchange)</option>
                <option value="US">US Markets (NASDAQ / NYSE)</option>
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="profile-field-3" className="block text-xs font-semibold text-txt-secondary mb-1">Market Experience Level</label>
            <select id="profile-field-3"
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-lg bg-surface-main border border-border text-txt-primary text-xs focus:outline-none focus:border-brand-primary"
            >
              <option value="beginner">Beginner — Learning Basics</option>
              <option value="intermediate">Intermediate — Chart & Trend Analysis</option>
              <option value="advanced">Advanced — Indicators & Algorithmic Backtests</option>
            </select>
          </div>

          <div>
            <label htmlFor="profile-field-4" className="block text-xs font-semibold text-txt-secondary mb-1">Bio / Investment Focus</label>
            <textarea id="profile-field-4"
              rows={3}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              placeholder="Tell us about your trading strategy or learning goals..."
              className="w-full px-3.5 py-2.5 rounded-lg bg-surface-main border border-border text-txt-primary text-xs focus:outline-none focus:border-brand-primary"
            />
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={saving || loading || loadFailed}
              className="px-6 py-2.5 rounded-xl bg-brand-primary hover:bg-brand-deep text-white font-bold text-xs flex items-center gap-2  disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              {saving ? "Saving Changes..." : "Save Profile Details"}
            </button>
          </div>
        </div>

        {/* Legal Consent Audit Sidebar */}
        <div className="p-6 rounded-xl bg-surface-card border border-border space-y-4">
          <h2 className="text-base font-bold text-txt-primary flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-financial-profit" /> Consent & Audit Status
          </h2>

          <div className="space-y-3 text-xs">
            <div className="p-3 rounded-lg bg-surface-elevated border border-border flex items-center justify-between">
              <span className="text-txt-secondary">Terms of Service</span>
              <span className="font-bold text-financial-profit flex items-center gap-1">
                {consents.terms_of_service === true ? "Recorded acceptance" : consents.terms_of_service === false ? "Not accepted" : "Unavailable"}
              </span>
            </div>

            <div className="p-3 rounded-lg bg-surface-elevated border border-border flex items-center justify-between">
              <span className="text-txt-secondary">Privacy Policy</span>
              <span className="font-bold text-financial-profit flex items-center gap-1">
                {consents.privacy_policy === true ? "Recorded acceptance" : consents.privacy_policy === false ? "Not accepted" : "Unavailable"}
              </span>
            </div>

            <div className="p-3 rounded-lg bg-surface-elevated border border-border flex items-center justify-between">
              <span className="text-txt-secondary">Risk Disclaimer</span>
              <span className="font-bold text-financial-profit flex items-center gap-1">
                {consents.risk_disclaimer === true ? "Recorded acknowledgement" : consents.risk_disclaimer === false ? "Not accepted" : "Unavailable"}
              </span>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-brand-primary/10 border border-brand-primary/20 text-xs text-txt-muted leading-relaxed">
            These are the consent choices recorded for your account. They do not establish regulatory certification or investment suitability.
          </div>
        </div>

      </form>
      <section className="workspace-panel flex flex-wrap items-center justify-between gap-4 p-5 sm:p-6"><div><h2 className="section-heading">Appearance</h2><p className="mt-1 text-sm text-txt-muted">Choose the light or graphite workspace theme.</p></div><ThemeToggle /></section>
      <ResearchPreferences />
      <section className="workspace-panel p-5 sm:p-6"><h2 className="section-heading">Security &amp; notifications</h2><p className="mt-2 text-sm text-txt-secondary">Manage your password through account recovery and review your alert delivery preferences.</p><div className="mt-4 flex flex-wrap gap-3"><Link href="/forgot-password" className="secondary-button">Reset password</Link><Link href="/alerts" className="secondary-button">Notification preferences</Link></div></section>

    </div>
  );
}

export default function ProfilePage() {
  return (
    <ProtectedRoute>
      <ProfileContent />
    </ProtectedRoute>
  );
}
