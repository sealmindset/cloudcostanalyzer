"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Bell, X, ExternalLink } from "lucide-react";
import { apiGet, apiPost } from "@/lib/api";
import type { Notification } from "@/lib/types";
import { cn } from "@/lib/utils";
import { formatRelative } from "@/lib/utils";

const typeColors: Record<string, string> = {
  COMPARISON_COMPLETE: "var(--primary)",
  KNOWLEDGE_ADDED: "var(--success)",
  REPORT_READY: "oklch(0.6 0.2 300)", // purple via oklch
  SYSTEM_ALERT: "var(--destructive)",
};

function getEntityHref(notification: Notification): string | null {
  if (!notification.related_entity_type) return null;
  switch (notification.related_entity_type) {
    case "Comparison":
      return notification.related_entity_id
        ? `/comparisons/${notification.related_entity_id}`
        : "/comparisons";
    case "KnowledgeEntry":
      return "/knowledge";
    case "Report":
      return "/reports";
    default:
      return null;
  }
}

export function NotificationBell() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [selectedNotification, setSelectedNotification] =
    useState<Notification | null>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  const fetchCount = useCallback(async () => {
    try {
      const data = await apiGet<{ count: number }>("/notifications/count");
      setUnreadCount(data.count);
    } catch {
      // Silently fail -- notifications are non-critical
    }
  }, []);

  const fetchNotifications = useCallback(async () => {
    try {
      const data = await apiGet<Notification[]>("/notifications");
      setNotifications(data);
    } catch {
      // Silently fail
    }
  }, []);

  // Poll unread count every 30s
  useEffect(() => {
    fetchCount();
    const interval = setInterval(fetchCount, 30_000);
    return () => clearInterval(interval);
  }, [fetchCount]);

  // Load notifications when panel opens
  useEffect(() => {
    if (open) {
      fetchNotifications();
    }
  }, [open, fetchNotifications]);

  // Close panel on outside click
  useEffect(() => {
    if (!open) return;
    const handleClick = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) {
        setOpen(false);
        setSelectedNotification(null);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [open]);

  const handleMarkAllRead = async () => {
    try {
      await apiPost("/notifications/mark-all-read");
      setUnreadCount(0);
      setNotifications((prev) =>
        prev.map((n) => ({ ...n, read_at: new Date().toISOString() })),
      );
    } catch {
      // Silently fail
    }
  };

  const handleGoTo = (notification: Notification) => {
    const href = getEntityHref(notification);
    if (href) {
      setOpen(false);
      setSelectedNotification(null);
      router.push(href);
    }
  };

  return (
    <div className="relative" ref={panelRef}>
      {/* Bell button */}
      <button
        onClick={() => {
          setOpen(!open);
          setSelectedNotification(null);
        }}
        className="relative inline-flex h-9 w-9 items-center justify-center rounded-md border border-input bg-background text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
      >
        <Bell className="h-4 w-4" />
        {unreadCount > 0 && (
          <span
            className="absolute -right-1 -top-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full px-1 text-[10px] font-bold leading-none"
            style={{
              backgroundColor: "var(--destructive)",
              color: "var(--destructive-foreground)",
            }}
          >
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown panel */}
      {open && !selectedNotification && (
        <div
          className="absolute right-0 top-full z-50 mt-2 w-96 rounded-xl border shadow-lg"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b px-4 py-3" style={{ borderColor: "var(--border)" }}>
            <h3 className="text-sm font-semibold">Notifications</h3>
            {unreadCount > 0 && (
              <button
                onClick={handleMarkAllRead}
                className="text-xs transition-colors"
                style={{ color: "var(--primary)" }}
                onMouseEnter={(e) => { e.currentTarget.style.opacity = "0.8"; }}
                onMouseLeave={(e) => { e.currentTarget.style.opacity = "1"; }}
              >
                Mark all read
              </button>
            )}
          </div>

          {/* Notification list */}
          <div className="max-h-80 overflow-y-auto">
            {notifications.length === 0 ? (
              <div className="px-4 py-8 text-center text-sm" style={{ color: "var(--muted-foreground)" }}>
                No notifications
              </div>
            ) : (
              notifications.map((notification) => {
                const borderColor =
                  typeColors[notification.notification_type] || "var(--border)";
                const isUnread = !notification.read_at;
                return (
                  <button
                    key={notification.id}
                    onClick={() => setSelectedNotification(notification)}
                    className={cn(
                      "flex w-full flex-col gap-1 border-l-2 px-4 py-3 text-left text-sm transition-colors",
                      isUnread ? "font-medium" : "opacity-75",
                    )}
                    style={{
                      borderLeftColor: borderColor,
                      backgroundColor: isUnread
                        ? "color-mix(in oklch, var(--primary) 5%, transparent)"
                        : "transparent",
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.backgroundColor = "var(--accent)";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.backgroundColor = isUnread
                        ? "color-mix(in oklch, var(--primary) 5%, transparent)"
                        : "transparent";
                    }}
                  >
                    <span className="line-clamp-1">{notification.title}</span>
                    <span
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      {formatRelative(notification.created_at)}
                    </span>
                  </button>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* Detail dialog */}
      {open && selectedNotification && (
        <div
          className="absolute right-0 top-full z-50 mt-2 w-96 rounded-xl border shadow-lg"
          style={{
            backgroundColor: "var(--card)",
            borderColor: "var(--border)",
            color: "var(--card-foreground)",
          }}
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b px-4 py-3" style={{ borderColor: "var(--border)" }}>
            <h3 className="text-sm font-semibold line-clamp-1">
              {selectedNotification.title}
            </h3>
            <button
              onClick={() => setSelectedNotification(null)}
              className="rounded p-0.5 text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Body */}
          <div className="px-4 py-4 space-y-3">
            <p className="text-sm" style={{ color: "var(--foreground)" }}>
              {selectedNotification.message || "No additional details."}
            </p>
            <p
              className="text-xs"
              style={{ color: "var(--muted-foreground)" }}
            >
              {formatRelative(selectedNotification.created_at)}
            </p>

            {getEntityHref(selectedNotification) && (
              <button
                onClick={() => handleGoTo(selectedNotification)}
                className="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors"
                style={{
                  backgroundColor: "var(--primary)",
                  color: "var(--primary-foreground)",
                }}
                onMouseEnter={(e) => { e.currentTarget.style.opacity = "0.9"; }}
                onMouseLeave={(e) => { e.currentTarget.style.opacity = "1"; }}
              >
                <ExternalLink className="h-3.5 w-3.5" />
                Go to{" "}
                {selectedNotification.related_entity_type === "Comparison"
                  ? "Comparison"
                  : selectedNotification.related_entity_type === "KnowledgeEntry"
                    ? "Knowledge Library"
                    : "Reports"}
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
