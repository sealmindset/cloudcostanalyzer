"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { DashboardStats, Comparison } from "@/lib/types";
import {
  GitCompareArrows,
  DollarSign,
  BookOpen,
  MessageSquare,
  Plus,
  ArrowRight,
  TrendingUp,
} from "lucide-react";

function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

const recentColumns: ColumnDef<Comparison, unknown>[] = [
  {
    accessorKey: "title",
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Title" />
    ),
    cell: ({ row }) => (
      <span className="font-medium">{row.original.title}</span>
    ),
  },
  {
    accessorKey: "status",
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Status" />
    ),
    cell: ({ row }) => {
      const status = row.original.status;
      const colors: Record<string, { bg: string; fg: string }> = {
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
      const c = colors[status] || colors.draft;
      return (
        <span
          className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize"
          style={{ backgroundColor: c.bg, color: c.fg }}
        >
          {status}
        </span>
      );
    },
  },
  {
    accessorKey: "annual_savings",
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Savings" />
    ),
    cell: ({ row }) => {
      const v = row.original.annual_savings;
      if (v == null) return "-";
      return (
        <span style={{ color: v > 0 ? "var(--success)" : "var(--foreground)" }}>
          {formatCurrency(v)}
        </span>
      );
    },
  },
  {
    accessorKey: "created_at",
    header: ({ column }) => (
      <DataTableColumnHeader column={column} title="Date" />
    ),
    cell: ({ row }) => formatDate(row.original.created_at),
  },
];

export default function DashboardPage() {
  const { authMe } = useAuth();
  const router = useRouter();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiGet<DashboardStats>("/dashboard/stats")
      .then(setStats)
      .catch((err) => console.error("Failed to load dashboard:", err))
      .finally(() => setLoading(false));
  }, []);

  const statCards = stats
    ? [
        {
          label: "Total Comparisons",
          value: stats.total_comparisons,
          icon: GitCompareArrows,
          format: (v: number) => String(v),
        },
        {
          label: "Annual Savings Identified",
          value: stats.total_savings,
          icon: DollarSign,
          format: (v: number) => formatCurrency(v),
          color: "var(--success)",
        },
        {
          label: "Knowledge Entries",
          value: stats.knowledge_entries,
          icon: BookOpen,
          format: (v: number) => String(v),
        },
        {
          label: "Active Chat Sessions",
          value: stats.active_sessions,
          icon: MessageSquare,
          format: (v: number) => String(v),
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <p style={{ color: "var(--muted-foreground)" }}>
          Welcome to CloudCostAnalyzer{authMe?.name ? `, ${authMe.name}` : ""}.
        </p>
      </div>

      {/* Stats grid */}
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div
              key={i}
              className="h-28 animate-pulse rounded-xl border"
              style={{
                backgroundColor: "var(--card)",
                borderColor: "var(--border)",
              }}
            />
          ))}
        </div>
      ) : stats ? (
        <>
          {/* Stat cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {statCards.map((card) => (
              <div
                key={card.label}
                className="rounded-xl border p-6"
                style={{
                  backgroundColor: "var(--card)",
                  borderColor: "var(--border)",
                  color: "var(--card-foreground)",
                }}
              >
                <div className="flex items-center justify-between">
                  <p
                    className="text-sm font-medium"
                    style={{ color: "var(--muted-foreground)" }}
                  >
                    {card.label}
                  </p>
                  <card.icon
                    className="h-4 w-4"
                    style={{ color: "var(--muted-foreground)" }}
                  />
                </div>
                <p
                  className="mt-2 text-2xl font-bold"
                  style={{ color: card.color || "var(--foreground)" }}
                >
                  {card.format(card.value)}
                </p>
              </div>
            ))}
          </div>

          {/* Quick actions */}
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => router.push("/comparisons/new")}
              className="inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium shadow-sm transition-colors"
              style={{
                backgroundColor: "var(--primary)",
                color: "var(--primary-foreground)",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.opacity = "0.9";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.opacity = "1";
              }}
            >
              <Plus className="h-4 w-4" />
              New Comparison
            </button>
            <button
              onClick={() => router.push("/chat")}
              className="inline-flex items-center gap-2 rounded-md border px-4 py-2 text-sm font-medium transition-colors"
              style={{
                borderColor: "var(--input)",
                backgroundColor: "var(--background)",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = "var(--accent)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = "var(--background)";
              }}
            >
              <MessageSquare className="h-4 w-4" />
              Start Chat
            </button>
            <button
              onClick={() => router.push("/knowledge")}
              className="inline-flex items-center gap-2 rounded-md border px-4 py-2 text-sm font-medium transition-colors"
              style={{
                borderColor: "var(--input)",
                backgroundColor: "var(--background)",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = "var(--accent)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = "var(--background)";
              }}
            >
              <BookOpen className="h-4 w-4" />
              Browse Knowledge
            </button>
          </div>

          {/* Recent comparisons */}
          <div>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-lg font-semibold">Recent Comparisons</h2>
              <button
                onClick={() => router.push("/comparisons")}
                className="inline-flex items-center gap-1 text-sm transition-colors"
                style={{ color: "var(--primary)" }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.opacity = "0.8";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.opacity = "1";
                }}
              >
                View all
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <DataTable
              columns={recentColumns}
              data={stats.recent_comparisons || []}
              storageKey="dashboard-recent"
              onRowClick={(row) => router.push(`/comparisons/${row.id}`)}
            />
          </div>

          {/* Top savings opportunities */}
          {stats.recent_comparisons &&
            stats.recent_comparisons.some(
              (c) => c.annual_savings && c.annual_savings > 0,
            ) && (
              <div>
                <h2 className="mb-3 text-lg font-semibold flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" style={{ color: "var(--success)" }} />
                  Top Savings Opportunities
                </h2>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {stats.recent_comparisons
                    .filter((c) => c.annual_savings && c.annual_savings > 0)
                    .sort(
                      (a, b) =>
                        (b.annual_savings || 0) - (a.annual_savings || 0),
                    )
                    .slice(0, 3)
                    .map((comp) => (
                      <button
                        key={comp.id}
                        onClick={() => router.push(`/comparisons/${comp.id}`)}
                        className="rounded-xl border p-4 text-left transition-colors"
                        style={{
                          backgroundColor: "var(--card)",
                          borderColor: "var(--border)",
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.borderColor =
                            "var(--primary)";
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.borderColor =
                            "var(--border)";
                        }}
                      >
                        <p className="text-sm font-medium truncate">
                          {comp.title}
                        </p>
                        <p
                          className="mt-1 text-lg font-bold"
                          style={{ color: "var(--success)" }}
                        >
                          {formatCurrency(comp.annual_savings || 0)}
                        </p>
                        <p
                          className="mt-0.5 text-xs"
                          style={{ color: "var(--muted-foreground)" }}
                        >
                          annual savings
                          {comp.roi_percentage != null &&
                            ` - ${Number(comp.roi_percentage).toFixed(0)}% ROI`}
                        </p>
                      </button>
                    ))}
                </div>
              </div>
            )}
        </>
      ) : (
        <p style={{ color: "var(--muted-foreground)" }}>
          Failed to load dashboard data.
        </p>
      )}
    </div>
  );
}
