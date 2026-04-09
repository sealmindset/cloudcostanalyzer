"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { apiGet, apiDelete } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/utils";
import type { SavingsSummary, SavingsSummaryItem } from "@/lib/types";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Sparkles,
  Trash2,
  ArrowLeft,
  MessageSquare,
  TrendingDown,
  Zap,
  Calendar,
  DollarSign,
} from "lucide-react";

const statusColors: Record<string, { bg: string; fg: string }> = {
  draft: {
    bg: "color-mix(in oklch, var(--muted-foreground) 15%, transparent)",
    fg: "var(--muted-foreground)",
  },
  published: {
    bg: "color-mix(in oklch, var(--success) 15%, transparent)",
    fg: "var(--success)",
  },
  archived: {
    bg: "color-mix(in oklch, var(--destructive) 15%, transparent)",
    fg: "var(--destructive)",
  },
};

const effortColors: Record<string, { bg: string; fg: string }> = {
  Low: {
    bg: "color-mix(in oklch, var(--success) 15%, transparent)",
    fg: "var(--success)",
  },
  Medium: {
    bg: "color-mix(in oklch, oklch(0.75 0.15 85) 20%, transparent)",
    fg: "oklch(0.65 0.15 85)",
  },
  High: {
    bg: "color-mix(in oklch, var(--destructive) 15%, transparent)",
    fg: "var(--destructive)",
  },
};

function formatCurrency(value: number | null | undefined): string {
  if (value == null || value === 0) return "-";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export default function SavingsDetailPage() {
  const { hasPermission } = useAuth();
  const router = useRouter();
  const params = useParams();
  const summaryId = params.id as string;

  const [summary, setSummary] = useState<SavingsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const canDelete = hasPermission("savings", "delete");

  const fetchSummary = useCallback(async () => {
    try {
      const data = await apiGet<SavingsSummary>(`/savings/${summaryId}`);
      setSummary(data);
    } catch (err) {
      console.error("Failed to load savings summary:", err);
    } finally {
      setLoading(false);
    }
  }, [summaryId]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  const handleDelete = async () => {
    if (!confirm("Delete this savings report? This cannot be undone.")) return;
    setDeleting(true);
    try {
      await apiDelete(`/savings/${summaryId}`);
      router.push("/savings");
    } catch (err) {
      console.error("Failed to delete:", err);
      alert("Failed to delete savings report.");
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-64 animate-pulse rounded" style={{ backgroundColor: "var(--muted)" }} />
        <div className="h-96 animate-pulse rounded-xl border" style={{ backgroundColor: "var(--card)", borderColor: "var(--border)" }} />
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="text-center py-12">
        <p style={{ color: "var(--muted-foreground)" }}>Savings report not found.</p>
        <button onClick={() => router.push("/savings")} className="mt-4 text-sm underline" style={{ color: "var(--primary)" }}>
          Back to Savings
        </button>
      </div>
    );
  }

  const items = summary.items || [];
  const totals = {
    current: items.reduce((s, i) => s + Number(i.current_monthly_cost || 0), 0),
    monthly: items.reduce((s, i) => s + Number(i.savings_monthly || 0), 0),
    immediate: items.reduce((s, i) => s + Number(i.savings_immediate || 0), 0),
    thirtyDay: items.reduce((s, i) => s + Number(i.savings_30_day || 0), 0),
    annual: items.reduce((s, i) => s + Number(i.savings_annual || 0), 0),
  };

  const colors = statusColors[summary.status] || statusColors.draft;

  return (
    <div className="space-y-6">
      {/* Back link */}
      <button
        onClick={() => router.push("/savings")}
        className="inline-flex items-center gap-1 text-sm transition-colors"
        style={{ color: "var(--muted-foreground)" }}
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Savings
      </button>

      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight">{summary.title}</h1>
            <span
              className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize"
              style={{ backgroundColor: colors.bg, color: colors.fg }}
            >
              {summary.status}
            </span>
          </div>
          {summary.description && (
            <p className="text-sm" style={{ color: "var(--muted-foreground)" }}>
              {summary.description}
            </p>
          )}
          <p className="text-xs" style={{ color: "var(--muted-foreground)" }}>
            Created by {summary.created_by_name || "Unknown"} on {formatDate(summary.created_at)}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {summary.source_chat_session_id && (
            <button
              onClick={() => router.push("/chat")}
              className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-medium transition-colors"
              style={{ borderColor: "var(--input)", backgroundColor: "var(--background)", color: "var(--foreground)" }}
            >
              <MessageSquare className="h-4 w-4" />
              View Source Chat
            </button>
          )}
          {canDelete && (
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-medium transition-colors disabled:opacity-50"
              style={{ borderColor: "var(--destructive)", color: "var(--destructive)", backgroundColor: "var(--background)" }}
            >
              <Trash2 className="h-4 w-4" />
              {deleting ? "Deleting..." : "Delete"}
            </button>
          )}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { label: "Immediate Savings", value: summary.total_immediate_savings, icon: Zap },
          { label: "Monthly Savings", value: summary.total_monthly_savings, icon: Calendar },
          { label: "Annual Savings", value: summary.total_annual_savings, icon: TrendingDown },
        ].map(({ label, value, icon: Icon }) => (
          <div
            key={label}
            className="rounded-xl border p-5"
            style={{ backgroundColor: "var(--card)", borderColor: "var(--border)" }}
          >
            <div className="flex items-center gap-2 text-sm" style={{ color: "var(--muted-foreground)" }}>
              <Icon className="h-4 w-4" />
              {label}
            </div>
            <div
              className="mt-1 text-2xl font-bold"
              style={{ color: value && Number(value) > 0 ? "var(--success)" : "var(--foreground)" }}
            >
              {formatCurrency(value != null ? Number(value) : null)}
            </div>
          </div>
        ))}
      </div>

      {/* Savings Items Table */}
      {items.length > 0 && (
        <div className="rounded-xl border overflow-hidden" style={{ borderColor: "var(--border)" }}>
          <div className="flex items-center gap-2 border-b px-6 py-4" style={{ borderColor: "var(--border)", backgroundColor: "var(--card)" }}>
            <DollarSign className="h-5 w-5" style={{ color: "var(--success)" }} />
            <h2 className="text-lg font-semibold">Savings Breakdown</h2>
            <span className="text-sm" style={{ color: "var(--muted-foreground)" }}>
              ({items.length} {items.length === 1 ? "item" : "items"})
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr style={{ backgroundColor: "var(--muted)" }}>
                  <th className="px-4 py-3 text-left font-medium" style={{ color: "var(--muted-foreground)" }}>Component</th>
                  <th className="px-4 py-3 text-left font-medium" style={{ color: "var(--muted-foreground)" }}>Action</th>
                  <th className="px-4 py-3 text-center font-medium" style={{ color: "var(--muted-foreground)" }}>Effort</th>
                  <th className="px-4 py-3 text-right font-medium" style={{ color: "var(--muted-foreground)" }}>Current/mo</th>
                  <th className="px-4 py-3 text-right font-medium" style={{ color: "var(--muted-foreground)" }}>Savings/mo</th>
                  <th className="px-4 py-3 text-right font-medium" style={{ color: "var(--muted-foreground)" }}>Immediate</th>
                  <th className="px-4 py-3 text-right font-medium" style={{ color: "var(--muted-foreground)" }}>30-Day</th>
                  <th className="px-4 py-3 text-right font-medium" style={{ color: "var(--muted-foreground)" }}>Annual</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item, idx) => {
                  const eff = effortColors[item.effort] || effortColors.Medium;
                  return (
                    <tr
                      key={item.id}
                      className="border-t transition-colors"
                      style={{ borderColor: "var(--border)" }}
                      onMouseEnter={(e) => { e.currentTarget.style.backgroundColor = "var(--muted)"; }}
                      onMouseLeave={(e) => { e.currentTarget.style.backgroundColor = "transparent"; }}
                    >
                      <td className="px-4 py-3">
                        <div className="font-medium">{item.component}</div>
                        <div className="text-xs" style={{ color: "var(--muted-foreground)" }}>{item.service_type}</div>
                      </td>
                      <td className="px-4 py-3">
                        <div>{item.action}</div>
                        {item.details && (
                          <div className="text-xs mt-0.5" style={{ color: "var(--muted-foreground)" }}>{item.details}</div>
                        )}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span
                          className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium"
                          style={{ backgroundColor: eff.bg, color: eff.fg }}
                        >
                          {item.effort}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(item.current_monthly_cost)}</td>
                      <td className="px-4 py-3 text-right tabular-nums font-medium" style={{ color: "var(--success)" }}>
                        {formatCurrency(item.savings_monthly)}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums" style={{ color: "var(--success)" }}>
                        {formatCurrency(item.savings_immediate)}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums" style={{ color: "var(--success)" }}>
                        {formatCurrency(item.savings_30_day)}
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums font-semibold" style={{ color: "var(--success)" }}>
                        {formatCurrency(item.savings_annual)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot>
                <tr className="border-t-2 font-semibold" style={{ borderColor: "var(--border)", backgroundColor: "var(--muted)" }}>
                  <td className="px-4 py-3" colSpan={3}>TOTAL</td>
                  <td className="px-4 py-3 text-right tabular-nums">{formatCurrency(totals.current)}</td>
                  <td className="px-4 py-3 text-right tabular-nums" style={{ color: "var(--success)" }}>{formatCurrency(totals.monthly)}</td>
                  <td className="px-4 py-3 text-right tabular-nums" style={{ color: "var(--success)" }}>{formatCurrency(totals.immediate)}</td>
                  <td className="px-4 py-3 text-right tabular-nums" style={{ color: "var(--success)" }}>{formatCurrency(totals.thirtyDay)}</td>
                  <td className="px-4 py-3 text-right tabular-nums font-bold" style={{ color: "var(--success)" }}>{formatCurrency(totals.annual)}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}

      {/* Recommendation */}
      {summary.recommendation && (
        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "color-mix(in oklch, var(--primary) 5%, var(--card))",
            borderColor: "color-mix(in oklch, var(--primary) 20%, var(--border))",
          }}
        >
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-5 w-5" style={{ color: "var(--primary)" }} />
            <h2 className="text-lg font-semibold">Recommendation</h2>
          </div>
          <p className="whitespace-pre-wrap leading-relaxed" style={{ color: "var(--foreground)" }}>
            {summary.recommendation}
          </p>
        </div>
      )}

      {/* AI Analysis */}
      {summary.ai_analysis && (
        <div className="rounded-xl border p-6" style={{ backgroundColor: "var(--card)", borderColor: "var(--border)" }}>
          <div className="mb-4 flex items-center gap-2">
            <Sparkles className="h-5 w-5" style={{ color: "var(--primary)" }} />
            <h2 className="text-lg font-semibold">AI Savings Analysis</h2>
          </div>
          <div
            className="prose prose-sm dark:prose-invert max-w-none leading-relaxed
              [&_table]:text-sm [&_th]:px-3 [&_th]:py-1.5 [&_td]:px-3 [&_td]:py-1.5
              [&_th]:text-left [&_table]:border-collapse [&_th]:border [&_td]:border
              [&_th]:border-border [&_td]:border-border [&_pre]:bg-black/10
              [&_pre]:rounded-md [&_pre]:p-3 [&_code]:text-xs [&_h2]:text-base
              [&_h3]:text-sm [&_h2]:mt-6 [&_h3]:mt-4"
          >
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {summary.ai_analysis}
            </ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
