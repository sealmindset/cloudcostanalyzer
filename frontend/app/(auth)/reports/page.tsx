"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { Report } from "@/lib/types";
import { FileText, Plus } from "lucide-react";

const typeOptions = [
  { label: "Comparison", value: "comparison" },
  { label: "ROI", value: "roi" },
  { label: "Custom", value: "custom" },
];

const typeColors: Record<string, { bg: string; fg: string }> = {
  comparison: {
    bg: "color-mix(in oklch, var(--primary) 15%, transparent)",
    fg: "var(--primary)",
  },
  roi: {
    bg: "color-mix(in oklch, var(--success) 15%, transparent)",
    fg: "var(--success)",
  },
  custom: {
    bg: "color-mix(in oklch, var(--muted-foreground) 15%, transparent)",
    fg: "var(--muted-foreground)",
  },
};

export default function ReportsPage() {
  const { hasPermission } = useAuth();
  const router = useRouter();
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);

  const canCreate = hasPermission("reports", "create");

  const fetchReports = useCallback(async () => {
    try {
      const data = await apiGet<Report[]>("/reports");
      setReports(data);
    } catch (err) {
      console.error("Failed to load reports:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchReports();
  }, [fetchReports]);

  const columns: ColumnDef<Report, unknown>[] = [
    {
      accessorKey: "title",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Title" />
      ),
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <FileText
            className="h-4 w-4 shrink-0"
            style={{ color: "var(--muted-foreground)" }}
          />
          <span className="font-medium">{row.original.title}</span>
        </div>
      ),
    },
    {
      accessorKey: "report_type",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Type" />
      ),
      cell: ({ row }) => {
        const type = row.original.report_type;
        const colors = typeColors[type] || typeColors.custom;
        return (
          <span
            className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium capitalize"
            style={{
              backgroundColor: colors.bg,
              color: colors.fg,
            }}
          >
            {type}
          </span>
        );
      },
      filterFn: (row, id, value: string[]) => {
        return value.includes(String(row.getValue(id)));
      },
    },
    {
      accessorKey: "created_by_name",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Created By" />
      ),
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
          <h1 className="text-2xl font-bold tracking-tight">Reports</h1>
          <p style={{ color: "var(--muted-foreground)" }}>
            Generated cost analysis and comparison reports.
          </p>
        </div>
        {canCreate && (
          <button
            onClick={() => {
              /* TODO: New Report page / modal */
            }}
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
            New Report
          </button>
        )}
      </div>

      {/* Reports data table */}
      <DataTable
        columns={columns}
        data={reports}
        storageKey="reports-table"
        searchKey="title"
        searchPlaceholder="Search reports..."
        filterableColumns={[
          { id: "report_type", title: "Type", options: typeOptions },
        ]}
        onRowClick={(row) => {
          /* TODO: navigate to report detail */
          console.log("View report:", row.id);
        }}
      />
    </div>
  );
}
