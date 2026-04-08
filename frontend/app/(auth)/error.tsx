"use client";

import { useEffect } from "react";

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Page error:", error);
  }, [error]);

  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-4 p-8">
      <h2 className="text-xl font-bold" style={{ color: "var(--destructive)" }}>
        Something went wrong
      </h2>
      <pre
        className="max-w-2xl overflow-auto rounded-md border p-4 text-sm"
        style={{
          backgroundColor: "var(--muted)",
          borderColor: "var(--border)",
          color: "var(--foreground)",
        }}
      >
        {error.message}
        {"\n\n"}
        {error.stack}
      </pre>
      <button
        onClick={reset}
        className="rounded-md px-4 py-2 text-sm font-medium"
        style={{
          backgroundColor: "var(--primary)",
          color: "var(--primary-foreground)",
        }}
      >
        Try again
      </button>
    </div>
  );
}
