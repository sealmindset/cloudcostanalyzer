"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet } from "@/lib/api";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { SavingsSummary } from "@/lib/types";
import { PiggyBank } from "lucide-react";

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

export default function SavingsPage() {
  const router = useRouter();
  const [summaries, setSummaries] = useState<SavingsSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchSavings = useCallback(async () => {
    try {
      const data = await apiGet<SavingsSummary[]>("/savings");
      setSummaries(data);
    } catch (err) {
      console.error("Failed to load savings:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSavings();
  }, [fetchSavings]);

  const creatorOptions = Array.from(
    new Set(summaries.map((s) => s.created_by_name).filter(Boolean)),
  ).map((name) => ({ label: name as string, value: name as string }));

  const columns: ColumnDef<SavingsSummary, unknown>[] = [
    {
      accessorKey: "title",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Title" />
      ),
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <PiggyBank className="h-4 w-4 shrink-0" style={{ color: "var(--muted-foreground)" }} />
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
            style={{ backgroundColor: colors.bg, color: colors.fg }}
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
      accessorKey: "total_monthly_savings",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Monthly Savings" />
      ),
      cell: ({ row }) => (
        <span
          className="font-medium"
          style={{
            color:
              row.original.total_monthly_savings && row.original.total_monthly_savings > 0
                ? "var(--success)"
                : "var(--foreground)",
          }}
        >
          {formatCurrency(row.original.total_monthly_savings)}
        </span>
      ),
    },
    {
      accessorKey: "total_annual_savings",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Annual Savings" />
      ),
      cell: ({ row }) => (
        <span
          className="font-semibold"
          style={{
            color:
              row.original.total_annual_savings && row.original.total_annual_savings > 0
                ? "var(--success)"
                : "var(--foreground)",
          }}
        >
          {formatCurrency(row.original.total_annual_savings)}
        </span>
      ),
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
        <div className="h-8 w-48 animate-pulse rounded" style={{ backgroundColor: "var(--muted)" }} />
        <div
          className="h-64 animate-pulse rounded-xl border"
          style={{ backgroundColor: "var(--card)", borderColor: "var(--border)" }}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Savings Reports</h1>
          <p style={{ color: "var(--muted-foreground)" }}>
            AI-powered savings summaries extracted from cost analysis chats.
          </p>
        </div>
      </div>

      <DataTable
        columns={columns}
        data={summaries}
        storageKey="savings-table"
        searchKey="title"
        searchPlaceholder="Search savings reports..."
        filterableColumns={[
          { id: "status", title: "Status", options: statusOptions },
          { id: "created_by_name", title: "Created By", options: creatorOptions },
        ]}
        onRowClick={(row) => router.push(`/savings/${row.id}`)}
      />
    </div>
  );
}
