"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { Comparison } from "@/lib/types";
import { GitCompareArrows, Plus } from "lucide-react";

const statusOptions = [
  { label: "Draft", value: "draft" },
  { label: "Published", value: "published" },
  { label: "Archived", value: "archived" },
];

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

function formatCurrency(value: number | null): string {
  if (value == null) return "-";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export default function ComparisonsPage() {
  const { hasPermission } = useAuth();
  const router = useRouter();
  const [comparisons, setComparisons] = useState<Comparison[]>([]);
  const [loading, setLoading] = useState(true);

  const canCreate = hasPermission("comparisons", "create");

  const fetchComparisons = useCallback(async () => {
    try {
      const data = await apiGet<Comparison[]>("/comparisons");
      setComparisons(data);
    } catch (err) {
      console.error("Failed to load comparisons:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchComparisons();
  }, [fetchComparisons]);

  // Build unique creator options for filter
  const creatorOptions = Array.from(
    new Set(comparisons.map((c) => c.created_by_name)),
  ).map((name) => ({ label: name, value: name }));

  const columns: ColumnDef<Comparison, unknown>[] = [
    {
      accessorKey: "title",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Title" />
      ),
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <GitCompareArrows className="h-4 w-4 shrink-0" style={{ color: "var(--muted-foreground)" }} />
          <span className="font-medium">{row.original.title}</span>
        </div>
      ),
    },
    {
      accessorKey: "status",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Status" />
      ),
      cell: ({ row }) => {
        const status = row.original.status;
        const colors = statusColors[status] || statusColors.draft;
        return (
          <span
            className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize"
            style={{
              backgroundColor: colors.bg,
              color: colors.fg,
            }}
          >
            {status}
          </span>
        );
      },
      filterFn: (row, id, value: string[]) => {
        return value.includes(String(row.getValue(id)));
      },
    },
    {
      accessorKey: "annual_savings",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Annual Savings" />
      ),
      cell: ({ row }) => (
        <span
          className="font-medium"
          style={{
            color:
              row.original.annual_savings && row.original.annual_savings > 0
                ? "var(--success)"
                : "var(--foreground)",
          }}
        >
          {formatCurrency(row.original.annual_savings)}
        </span>
      ),
    },
    {
      accessorKey: "roi_percentage",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="ROI %" />
      ),
      cell: ({ row }) => {
        const roi = row.original.roi_percentage;
        return roi != null ? `${Number(roi).toFixed(1)}%` : "-";
      },
    },
    {
      accessorKey: "created_by_name",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Created By" />
      ),
      filterFn: (row, id, value: string[]) => {
        return value.includes(String(row.getValue(id)));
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

  if (loading) {
    return (
      <div className="space-y-4">
        <div
          className="h-8 w-48 animate-pulse rounded"
          style={{ backgroundColor: "var(--muted)" }}
        />
        <div
          className="h-64 animate-pulse rounded-xl border"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
          }}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Cost Comparisons
          </h1>
          <p style={{ color: "var(--muted-foreground)" }}>
            Compare Azure service costs and identify savings opportunities.
          </p>
        </div>
        {canCreate && (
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
        )}
      </div>

      {/* Comparisons data table */}
      <DataTable
        columns={columns}
        data={comparisons}
        storageKey="comparisons-table"
        searchKey="title"
        searchPlaceholder="Search comparisons..."
        filterableColumns={[
          { id: "status", title: "Status", options: statusOptions },
          { id: "created_by_name", title: "Created By", options: creatorOptions },
        ]}
        onRowClick={(row) => router.push(`/comparisons/${row.id}`)}
      />
    </div>
  );
}
