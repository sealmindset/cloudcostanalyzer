"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { apiPost } from "@/lib/api";
import type { Comparison } from "@/lib/types";
import { Plus, Trash2, Loader2 } from "lucide-react";

interface ServiceRow {
  key: number;
  service_name: string;
  service_type: string;
  sku: string;
  region: string;
}

let nextKey = 1;

function emptyRow(): ServiceRow {
  return {
    key: nextKey++,
    service_name: "",
    service_type: "",
    sku: "",
    region: "",
  };
}

export default function NewComparisonPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [services, setServices] = useState<ServiceRow[]>([emptyRow(), emptyRow()]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const updateService = (key: number, field: keyof ServiceRow, value: string) => {
    setServices((prev) =>
      prev.map((s) => (s.key === key ? { ...s, [field]: value } : s)),
    );
  };

  const addService = () => {
    setServices((prev) => [...prev, emptyRow()]);
  };

  const removeService = (key: number) => {
    if (services.length <= 2) return; // keep at least 2
    setServices((prev) => prev.filter((s) => s.key !== key));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setError("Title is required.");
      return;
    }
    if (services.some((s) => !s.service_name.trim())) {
      setError("All services must have a name.");
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      const result = await apiPost<Comparison>("/comparisons", {
        title: title.trim(),
        description: description.trim() || null,
        items: services.map((s) => ({
          service_name: s.service_name,
          service_type: s.service_type,
          sku: s.sku,
          region: s.region,
        })),
      });
      router.push(`/comparisons/${result.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create comparison");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">New Comparison</h1>
        <p style={{ color: "var(--muted-foreground)" }}>
          Compare Azure services to identify cost savings.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Title */}
        <div>
          <label className="text-sm font-medium">Title</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., VM vs Container Instance comparison"
            className="mt-1 w-full rounded-md border px-3 py-2 text-sm"
            style={{
              borderColor: "var(--input)",
              backgroundColor: "var(--background)",
              color: "var(--foreground)",
            }}
          />
        </div>

        {/* Description */}
        <div>
          <label className="text-sm font-medium">Description</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe what you're comparing and why..."
            rows={3}
            className="mt-1 w-full rounded-md border px-3 py-2 text-sm"
            style={{
              borderColor: "var(--input)",
              backgroundColor: "var(--background)",
              color: "var(--foreground)",
            }}
          />
        </div>

        {/* Services to compare */}
        <div>
          <div className="flex items-center justify-between">
            <label className="text-sm font-medium">Services to Compare</label>
            <button
              type="button"
              onClick={addService}
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium transition-colors"
              style={{ color: "var(--primary)" }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor =
                  "color-mix(in oklch, var(--primary) 10%, transparent)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = "transparent";
              }}
            >
              <Plus className="h-3.5 w-3.5" />
              Add Service
            </button>
          </div>

          <div className="mt-2 space-y-3">
            {services.map((service, index) => (
              <div
                key={service.key}
                className="rounded-lg border p-4"
                style={{
                  backgroundColor: "var(--card)",
                  borderColor: "var(--border)",
                }}
              >
                <div className="mb-2 flex items-center justify-between">
                  <span
                    className="text-xs font-medium"
                    style={{ color: "var(--muted-foreground)" }}
                  >
                    Service {index + 1}
                  </span>
                  {services.length > 2 && (
                    <button
                      type="button"
                      onClick={() => removeService(service.key)}
                      className="rounded p-1 transition-colors"
                      style={{ color: "var(--muted-foreground)" }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.color = "var(--destructive)";
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.color = "var(--muted-foreground)";
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      Service Name
                    </label>
                    <input
                      type="text"
                      value={service.service_name}
                      onChange={(e) =>
                        updateService(service.key, "service_name", e.target.value)
                      }
                      placeholder="e.g., Virtual Machine"
                      className="mt-1 w-full rounded-md border px-3 py-1.5 text-sm"
                      style={{
                        borderColor: "var(--input)",
                        backgroundColor: "var(--background)",
                      }}
                    />
                  </div>
                  <div>
                    <label
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      Service Type
                    </label>
                    <input
                      type="text"
                      value={service.service_type}
                      onChange={(e) =>
                        updateService(service.key, "service_type", e.target.value)
                      }
                      placeholder="e.g., Compute"
                      className="mt-1 w-full rounded-md border px-3 py-1.5 text-sm"
                      style={{
                        borderColor: "var(--input)",
                        backgroundColor: "var(--background)",
                      }}
                    />
                  </div>
                  <div>
                    <label
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      SKU
                    </label>
                    <input
                      type="text"
                      value={service.sku}
                      onChange={(e) =>
                        updateService(service.key, "sku", e.target.value)
                      }
                      placeholder="e.g., Standard_D4s_v3"
                      className="mt-1 w-full rounded-md border px-3 py-1.5 text-sm"
                      style={{
                        borderColor: "var(--input)",
                        backgroundColor: "var(--background)",
                      }}
                    />
                  </div>
                  <div>
                    <label
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      Region
                    </label>
                    <input
                      type="text"
                      value={service.region}
                      onChange={(e) =>
                        updateService(service.key, "region", e.target.value)
                      }
                      placeholder="e.g., eastus"
                      className="mt-1 w-full rounded-md border px-3 py-1.5 text-sm"
                      style={{
                        borderColor: "var(--input)",
                        backgroundColor: "var(--background)",
                      }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-sm" style={{ color: "var(--destructive)" }}>
            {error}
          </p>
        )}

        {/* Actions */}
        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={() => router.back()}
            className="rounded-md border px-4 py-2 text-sm transition-colors"
            style={{
              borderColor: "var(--input)",
              backgroundColor: "var(--background)",
            }}
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium shadow-sm transition-colors disabled:opacity-50"
            style={{
              backgroundColor: "var(--primary)",
              color: "var(--primary-foreground)",
            }}
          >
            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
            {submitting ? "Creating..." : "Create Comparison"}
          </button>
        </div>
      </form>
    </div>
  );
}
