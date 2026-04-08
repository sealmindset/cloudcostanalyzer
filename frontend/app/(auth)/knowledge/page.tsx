"use client";

import { useEffect, useState, useCallback } from "react";
import { type ColumnDef } from "@tanstack/react-table";
import { apiGet } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DataTable } from "@/components/data-table";
import { DataTableColumnHeader } from "@/components/data-table-column-header";
import { formatDate } from "@/lib/utils";
import type { KnowledgeEntry } from "@/lib/types";
import { BookOpen, Plus, CheckCircle, Eye } from "lucide-react";

export default function KnowledgePage() {
  const { hasPermission } = useAuth();
  const [entries, setEntries] = useState<KnowledgeEntry[]>([]);
  const [loading, setLoading] = useState(true);

  const canCreate = hasPermission("knowledge", "create");

  const fetchEntries = useCallback(async () => {
    try {
      const data = await apiGet<KnowledgeEntry[]>("/knowledge");
      setEntries(data);
    } catch (err) {
      console.error("Failed to load knowledge entries:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchEntries();
  }, [fetchEntries]);

  // Build category options for filter
  const categoryOptions = Array.from(
    new Set(entries.map((e) => e.category)),
  ).map((cat) => ({ label: cat, value: cat }));

  const columns: ColumnDef<KnowledgeEntry, unknown>[] = [
    {
      accessorKey: "title",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Title" />
      ),
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <BookOpen
            className="h-4 w-4 shrink-0"
            style={{ color: "var(--muted-foreground)" }}
          />
          <span className="font-medium">{row.original.title}</span>
        </div>
      ),
    },
    {
      accessorKey: "category",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Category" />
      ),
      cell: ({ row }) => (
        <span
          className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium"
          style={{
            backgroundColor:
              "color-mix(in oklch, var(--primary) 15%, transparent)",
            color: "var(--primary)",
          }}
        >
          {row.original.category}
        </span>
      ),
      filterFn: (row, id, value: string[]) => {
        return value.includes(String(row.getValue(id)));
      },
    },
    {
      accessorKey: "services_compared",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Services" />
      ),
      cell: ({ row }) => {
        const services = row.original.services_compared;
        if (!services || services.length === 0) return "-";
        return (
          <div className="flex flex-wrap gap-1">
            {services.map((s) => (
              <span
                key={s}
                className="inline-flex items-center rounded-md px-1.5 py-0.5 text-xs"
                style={{
                  backgroundColor:
                    "color-mix(in oklch, var(--muted-foreground) 15%, transparent)",
                  color: "var(--muted-foreground)",
                }}
              >
                {s}
              </span>
            ))}
          </div>
        );
      },
    },
    {
      accessorKey: "annual_impact",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Annual Impact" />
      ),
      cell: ({ row }) => {
        const impact = row.original.annual_impact;
        if (impact == null) return "-";
        return new Intl.NumberFormat("en-US", {
          style: "currency",
          currency: "USD",
          minimumFractionDigits: 0,
          maximumFractionDigits: 0,
        }).format(impact);
      },
    },
    {
      accessorKey: "view_count",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Views" />
      ),
      cell: ({ row }) => (
        <div className="flex items-center gap-1" style={{ color: "var(--muted-foreground)" }}>
          <Eye className="h-3.5 w-3.5" />
          <span className="text-sm">{row.original.view_count}</span>
        </div>
      ),
    },
    {
      accessorKey: "is_verified",
      header: ({ column }) => (
        <DataTableColumnHeader column={column} title="Verified" />
      ),
      cell: ({ row }) =>
        row.original.is_verified ? (
          <CheckCircle
            className="h-4 w-4"
            style={{ color: "var(--success)" }}
          />
        ) : (
          <span style={{ color: "var(--muted-foreground)" }}>-</span>
        ),
      filterFn: (row, id, value: string[]) => {
        const v = row.getValue(id) ? "Verified" : "Unverified";
        return value.includes(v);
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
            Knowledge Library
          </h1>
          <p style={{ color: "var(--muted-foreground)" }}>
            Azure cost optimization knowledge base and best practices.
          </p>
        </div>
        {canCreate && (
          <button
            onClick={() => {
              /* TODO: Add Entry modal */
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
            Add Entry
          </button>
        )}
      </div>

      {/* Knowledge data table */}
      <DataTable
        columns={columns}
        data={entries}
        storageKey="knowledge-table"
        searchKey="title"
        searchPlaceholder="Search knowledge base..."
        filterableColumns={[
          { id: "category", title: "Category", options: categoryOptions },
          {
            id: "is_verified",
            title: "Verified",
            options: [
              { label: "Verified", value: "Verified" },
              { label: "Unverified", value: "Unverified" },
            ],
          },
        ]}
      />
    </div>
  );
}
