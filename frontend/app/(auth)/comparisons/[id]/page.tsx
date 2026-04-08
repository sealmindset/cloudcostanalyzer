"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet, apiPost, apiDelete } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { Comparison, ComparisonItem } from "@/lib/types";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Sparkles,
  FileText,
  Pencil,
  Trash2,
  Loader2,
  ArrowLeft,
  MessageSquare,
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

function formatCurrency(value: number | null | undefined): string {
  if (value == null) return "-";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export default function ComparisonDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { hasPermission } = useAuth();
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [exporting, setExporting] = useState(false);

  const id = params.id as string;
  const canEdit = hasPermission("comparisons", "update");
  const canDelete = hasPermission("comparisons", "delete");

  const fetchComparison = useCallback(async () => {
    try {
      const data = await apiGet<Comparison>(`/comparisons/${id}`);
      setComparison(data);
    } catch (err) {
      console.error("Failed to load comparison:", err);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchComparison();
  }, [fetchComparison]);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      await apiPost(`/comparisons/${id}/analyze`);
      await fetchComparison();
    } catch (err) {
      console.error("Analysis failed:", err);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      await apiPost(`/comparisons/${id}/export`);
    } catch (err) {
      console.error("Export failed:", err);
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this comparison?")) return;
    try {
      await apiDelete(`/comparisons/${id}`);
      router.push("/comparisons");
    } catch (err) {
      console.error("Failed to delete comparison:", err);
    }
  };

  const itemColumns: ColumnDef<ComparisonItem, unknown>[] = [
    {
      accessorKey: "service_name",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Service" />
      ),
      cell: ({ row }) => (
        <div>
          <span className="font-medium">{row.original.service_name}</span>
          <span
            className="ml-2 text-xs"
            style={{ color: "var(--muted-foreground)" }}
          >
            {row.original.service_type}
          </span>
        </div>
      ),
    },
    {
      accessorKey: "sku",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="SKU" />
      ),
    },
    {
      accessorKey: "region",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Region" />
      ),
    },
    {
      accessorKey: "monthly_cost",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Monthly Cost" />
      ),
      cell: ({ row }) => formatCurrency(row.original.monthly_cost),
    },
    {
      accessorKey: "annual_cost",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Annual Cost" />
      ),
      cell: ({ row }) => formatCurrency(row.original.annual_cost),
    },
    {
      accessorKey: "pricing_source",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Source" />
      ),
      cell: ({ row }) => (
        <span
          className="text-xs"
          style={{ color: "var(--muted-foreground)" }}
        >
          {row.original.pricing_source}
        </span>
      ),
    },
  ];

  if (loading) {
    return (
      <div className="space-y-4">
        <div
          className="h-8 w-64 animate-pulse rounded"
          style={{ backgroundColor: "var(--muted)" }}
        />
        <div
          className="h-48 animate-pulse rounded-xl border"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
          }}
        />
      </div>
    );
  }

  if (!comparison) {
    return (
      <div className="space-y-4">
        <p style={{ color: "var(--muted-foreground)" }}>
          Comparison not found.
        </p>
        <button
          onClick={() => router.push("/comparisons")}
          className="inline-flex items-center gap-1 text-sm"
          style={{ color: "var(--primary)" }}
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Comparisons
        </button>
      </div>
    );
  }

  const colors = statusColors[comparison.status] || statusColors.draft;

  return (
    <div className="space-y-6">
      {/* Back link */}
      <button
        onClick={() => router.push("/comparisons")}
        className="inline-flex items-center gap-1 text-sm transition-colors"
        style={{ color: "var(--muted-foreground)" }}
        onMouseEnter={(e) => {
          e.currentTarget.style.color = "var(--foreground)";
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.color = "var(--muted-foreground)";
        }}
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Comparisons
      </button>

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight">
              {comparison.title}
            </h1>
            <span
              className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize"
              style={{
                backgroundColor: colors.bg,
                color: colors.fg,
              }}
            >
              {comparison.status}
            </span>
          </div>
          {comparison.description && (
            <p
              className="mt-1 text-sm"
              style={{ color: "var(--muted-foreground)" }}
            >
              {comparison.description}
            </p>
          )}
          <p
            className="mt-1 text-xs"
            style={{ color: "var(--muted-foreground)" }}
          >
            Created by {comparison.created_by_name} on{" "}
            {formatDate(comparison.created_at)}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleAnalyze}
            disabled={analyzing}
            className="inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium shadow-sm transition-colors disabled:opacity-50"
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
            {analyzing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            {analyzing ? "Analyzing..." : "Analyze with AI"}
          </button>

          <button
            onClick={handleExport}
            disabled={exporting}
            className="inline-flex items-center gap-2 rounded-md border px-3 py-2 text-sm font-medium transition-colors disabled:opacity-50"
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
            <FileText className="h-4 w-4" />
            {exporting ? "Exporting..." : "Export Report"}
          </button>

          {canEdit && (
            <button
              onClick={() => {
                /* TODO: edit modal / page */
              }}
              className="rounded p-2 transition-colors"
              style={{ color: "var(--muted-foreground)" }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = "var(--accent)";
                e.currentTarget.style.color = "var(--accent-foreground)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = "transparent";
                e.currentTarget.style.color = "var(--muted-foreground)";
              }}
              title="Edit"
            >
              <Pencil className="h-4 w-4" />
            </button>
          )}

          {canDelete && (
            <button
              onClick={handleDelete}
              className="rounded p-2 transition-colors"
              style={{ color: "var(--muted-foreground)" }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor =
                  "color-mix(in oklch, var(--destructive) 10%, transparent)";
                e.currentTarget.style.color = "var(--destructive)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = "transparent";
                e.currentTarget.style.color = "var(--muted-foreground)";
              }}
              title="Delete"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Summary cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          <p
            className="text-sm font-medium"
            style={{ color: "var(--muted-foreground)" }}
          >
            Annual Savings
          </p>
          <p
            className="mt-2 text-2xl font-bold"
            style={{
              color:
                comparison.annual_savings && comparison.annual_savings > 0
                  ? "var(--success)"
                  : "var(--foreground)",
            }}
          >
            {formatCurrency(comparison.annual_savings)}
          </p>
        </div>

        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          <p
            className="text-sm font-medium"
            style={{ color: "var(--muted-foreground)" }}
          >
            ROI
          </p>
          <p className="mt-2 text-2xl font-bold">
            {comparison.roi_percentage != null
              ? `${Number(comparison.roi_percentage).toFixed(1)}%`
              : "-"}
          </p>
        </div>

        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          <p
            className="text-sm font-medium"
            style={{ color: "var(--muted-foreground)" }}
          >
            Services Compared
          </p>
          <p className="mt-2 text-2xl font-bold">
            {comparison.items?.length ?? 0}
          </p>
        </div>
      </div>

      {/* Items table */}
      <div>
        <h2 className="mb-3 text-lg font-semibold">Service Cost Breakdown</h2>
        <DataTable
          columns={itemColumns}
          data={comparison.items || []}
          storageKey={`comparison-${id}-items`}
          searchKey="service_name"
          searchPlaceholder="Search services..."
        />
      </div>

      {/* AI Recommendation */}
      {comparison.recommendation && (
        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "color-mix(in oklch, var(--primary) 5%, transparent)",
            borderColor: "color-mix(in oklch, var(--primary) 20%, transparent)",
          }}
        >
          <div className="mb-2 flex items-center gap-2">
            <Sparkles className="h-5 w-5" style={{ color: "var(--primary)" }} />
            <h2 className="text-lg font-semibold">AI Recommendation</h2>
          </div>
          <p className="text-sm leading-relaxed whitespace-pre-wrap">
            {comparison.recommendation}
          </p>
        </div>
      )}

      {/* Full AI Analysis */}
      {comparison.ai_analysis && (
        <div
          className="rounded-xl border p-6"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5" style={{ color: "var(--primary)" }} />
              <h2 className="text-lg font-semibold">AI Cost Analysis</h2>
            </div>
            {comparison.source_chat_session_id && (
              <button
                onClick={() =>
                  router.push(`/chat`)
                }
                className="inline-flex items-center gap-1.5 text-xs transition-colors"
                style={{ color: "var(--muted-foreground)" }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.color = "var(--foreground)";
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.color = "var(--muted-foreground)";
                }}
              >
                <MessageSquare className="h-3.5 w-3.5" />
                View source chat
              </button>
            )}
          </div>
          <div className="prose prose-sm dark:prose-invert max-w-none leading-relaxed [&_table]:text-sm [&_th]:px-3 [&_th]:py-1.5 [&_td]:px-3 [&_td]:py-1.5 [&_th]:text-left [&_table]:border-collapse [&_th]:border [&_td]:border [&_th]:border-border [&_td]:border-border [&_pre]:bg-black/10 [&_pre]:rounded-md [&_pre]:p-3 [&_code]:text-xs [&_h2]:text-base [&_h3]:text-sm [&_h2]:mt-6 [&_h3]:mt-4">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {comparison.ai_analysis}
            </ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
