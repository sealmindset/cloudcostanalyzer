"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { apiGet, apiPost, apiPostStream, apiDelete } from "@/lib/api";
import type { ChatSession, ChatSessionDetail, ChatMessage, Comparison, ResourceScanResult } from "@/lib/types";
import { formatRelative } from "@/lib/utils";
import { cn } from "@/lib/utils";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Plus,
  Send,
  Loader2,
  MessageSquare,
  Trash2,
  ArrowRightLeft,
  Flame,
  Shield,
  Target,
  Banknote,
  AlertTriangle,
  TrendingDown,
  FolderGit2,
  X,
  Github,
  FolderOpen,
} from "lucide-react";

interface AnalysisMode {
  id: string;
  label: string;
  shortLabel: string;
  icon: typeof Flame;
  color: string;
  description: string;
  prompt: string;
}

const ANALYSIS_MODES: AnalysisMode[] = [
  {
    id: "crisis",
    label: "Save-Now-or-Die",
    shortLabel: "Crisis",
    icon: Flame,
    color: "var(--destructive)",
    description: "Maximum urgency. Every dollar counts. Cut costs immediately regardless of long-term TCO.",
    prompt:
      "[ANALYSIS MODE: SAVE-NOW-OR-DIE]\n" +
      "The organization is in immediate financial danger. Runway is critically short. " +
      "Frame ALL analysis through survival economics:\n" +
      "- Prioritize immediate monthly cost reduction above everything else\n" +
      "- Calculate runway extension in months for every recommendation\n" +
      "- Ignore long-term TCO -- survival to next quarter is the only metric\n" +
      "- Show the 'dead companies have zero TCO' calculus\n" +
      "- Recommend the cheapest option even if it creates operational overhead later\n" +
      "- Include emergency triage phases (what to cut THIS WEEK vs this month)\n\n",
  },
  {
    id: "survive-to-profit",
    label: "Survive to Profitability",
    shortLabel: "Survive",
    icon: Shield,
    color: "var(--warning)",
    description: "Cut hard now but keep a path to sustainable operations. 6-12 month horizon.",
    prompt:
      "[ANALYSIS MODE: SURVIVE TO PROFITABILITY]\n" +
      "The organization needs to reach profitability within 6-12 months. " +
      "Frame ALL analysis through survival-to-profitability economics:\n" +
      "- Prioritize cost cuts that preserve core revenue-generating capabilities\n" +
      "- Calculate how each savings extends runway toward profitability\n" +
      "- Accept operational overhead NOW if it saves significant cash\n" +
      "- Show phased migration: emergency cuts first, then stabilize\n" +
      "- Future TCO problems are SUCCESS problems -- flag them but don't optimize for them\n" +
      "- Include the 'poker analogy': staying in the game > optimal plays\n\n",
  },
  {
    id: "optimize-survival",
    label: "Optimize for Survival",
    shortLabel: "Optimize",
    icon: Target,
    color: "oklch(0.65 0.2 145)",
    description: "Strategic cost reduction. Balance immediate savings with manageable technical debt.",
    prompt:
      "[ANALYSIS MODE: OPTIMIZE FOR SURVIVAL]\n" +
      "The organization is cost-conscious with 12-18 months of runway. " +
      "Frame ALL analysis through strategic survival optimization:\n" +
      "- Recommend the option that maximizes savings while limiting technical debt\n" +
      "- Show a real options framework: Option A (save now) vs Option B (optimize future)\n" +
      "- Calculate annual savings AND migration costs for each path\n" +
      "- Include 'when to revisit' checkpoints based on revenue milestones\n" +
      "- Phase migrations to reduce risk while capturing savings quickly\n\n",
  },
  {
    id: "cash-preservation",
    label: "Immediate Cash Preservation",
    shortLabel: "Preserve Cash",
    icon: Banknote,
    color: "oklch(0.65 0.2 250)",
    description: "Maximize cash reserves. Focus on monthly burn rate reduction across all services.",
    prompt:
      "[ANALYSIS MODE: IMMEDIATE CASH PRESERVATION]\n" +
      "The organization is focused on maximizing cash reserves and reducing monthly burn. " +
      "Frame ALL analysis through cash preservation strategy:\n" +
      "- Lead with monthly cost delta for every comparison\n" +
      "- Show cumulative cash preserved over 3, 6, and 12 months\n" +
      "- Identify ALL services that can be downgraded, consolidated, or eliminated\n" +
      "- Provide a complete burn rate reduction table across the entire stack\n" +
      "- Calculate compound savings (multiple cuts stacking up)\n" +
      "- Show the CFO math: runway extension from combined cuts\n\n",
  },
  {
    id: "crisis-optimize-later",
    label: "Crisis Mode: Optimize Later",
    shortLabel: "Crisis/Later",
    icon: AlertTriangle,
    color: "oklch(0.7 0.15 60)",
    description: "Cut everything now. Accept all technical debt. Optimize only after survival is secured.",
    prompt:
      "[ANALYSIS MODE: CRISIS - SURVIVE NOW, OPTIMIZE LATER]\n" +
      "The organization is in crisis. The ONLY question is: what reduces costs fastest? " +
      "Frame ALL analysis through crisis triage:\n" +
      "- Rank every option by speed-to-savings (days, not months)\n" +
      "- Accept ALL technical debt -- it's a success problem for later\n" +
      "- Show emergency triage: Phase 1 (this week), Phase 2 (this month), Phase 3 (this quarter)\n" +
      "- Don't waste time on migration risk analysis -- speed > perfection\n" +
      "- Include the survival calculus: 'Future you will thank present you for being alive'\n" +
      "- Calculate exact dollar amount saved per day of faster migration\n\n",
  },
  {
    id: "immediate-survival",
    label: "Immediate Survival Economics",
    shortLabel: "Survival Econ",
    icon: TrendingDown,
    color: "oklch(0.55 0.25 310)",
    description: "Pure economics. No sentiment. What keeps the lights on longest?",
    prompt:
      "[ANALYSIS MODE: IMMEDIATE SURVIVAL ECONOMICS]\n" +
      "Apply pure survival economics to every recommendation. No sentiment, no 'best practices'. " +
      "Frame ALL analysis through cold financial math:\n" +
      "- For each option: cost/month, cost/year, migration cost, time-to-savings\n" +
      "- Calculate NPV of each path assuming 12-month survival horizon\n" +
      "- Show break-even analysis: when does the cheaper option pay for its migration?\n" +
      "- Include opportunity cost of engineer time spent on migration vs product work\n" +
      "- Provide a decision matrix: if runway < X months, choose A; if > X, choose B\n" +
      "- End with the one number that matters: net cash impact over next 12 months\n\n",
  },
];

export default function ChatPage() {
  const router = useRouter();
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [creatingComparison, setCreatingComparison] = useState(false);
  const [sessionDetail, setSessionDetail] = useState<ChatSessionDetail | null>(
    null,
  );
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadingSessions, setLoadingSessions] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [activeModes, setActiveModes] = useState<Set<string>>(new Set());
  const [modesLocked, setModesLocked] = useState(false);
  const [attachedResources, setAttachedResources] = useState<ResourceScanResult[]>([]);
  const [resourceInput, setResourceInput] = useState("");
  const [scanningResource, setScanningResource] = useState(false);
  const [showResourceInput, setShowResourceInput] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  const fetchSessions = useCallback(async () => {
    try {
      const data = await apiGet<ChatSession[]>("/chat/sessions");
      setSessions(data);
    } catch (err) {
      console.error("Failed to load sessions:", err);
    } finally {
      setLoadingSessions(false);
    }
  }, []);

  const fetchSession = useCallback(
    async (sessionId: string) => {
      setLoadingMessages(true);
      try {
        const data = await apiGet<ChatSessionDetail>(
          `/chat/sessions/${sessionId}`,
        );
        setSessionDetail(data);
      } catch (err) {
        console.error("Failed to load session:", err);
      } finally {
        setLoadingMessages(false);
      }
    },
    [],
  );

  useEffect(() => {
    fetchSessions();
  }, [fetchSessions]);

  useEffect(() => {
    if (activeSessionId) {
      fetchSession(activeSessionId);
    } else {
      setSessionDetail(null);
      setModesLocked(false);
    }
  }, [activeSessionId, fetchSession]);

  // Lock modes once a session has messages (can't change after first send)
  useEffect(() => {
    if (sessionDetail && sessionDetail.messages.length > 0) {
      setModesLocked(true);
    }
  }, [sessionDetail]);

  // Scroll on new messages
  useEffect(() => {
    scrollToBottom();
  }, [sessionDetail?.messages, scrollToBottom]);

  const handleNewChat = async () => {
    try {
      const session = await apiPost<ChatSession>("/chat/sessions", {});
      setSessions((prev) => [session, ...prev]);
      setActiveSessionId(session.id);
      setActiveModes(new Set());
      setModesLocked(false);
      setAttachedResources([]);
      setShowResourceInput(false);
    } catch (err) {
      console.error("Failed to create session:", err);
    }
  };

  const handleScanResource = async () => {
    if (!resourceInput.trim() || scanningResource) return;
    setScanningResource(true);
    try {
      const result = await apiPost<ResourceScanResult>(
        "/chat/resources/scan",
        { resource: resourceInput.trim() },
      );
      setAttachedResources((prev) => {
        // Don't add duplicates
        if (prev.some((r) => r.name === result.name)) return prev;
        return [...prev, result];
      });
      setResourceInput("");
      setShowResourceInput(false);
    } catch (err) {
      console.error("Failed to scan resource:", err);
      alert("Could not scan resource. Check the path or URL and try again.");
    } finally {
      setScanningResource(false);
    }
  };

  const removeResource = (name: string) => {
    setAttachedResources((prev) => prev.filter((r) => r.name !== name));
  };

  const toggleMode = (modeId: string) => {
    if (modesLocked) return;
    setActiveModes((prev) => {
      const next = new Set(prev);
      if (next.has(modeId)) {
        next.delete(modeId);
      } else {
        next.add(modeId);
      }
      return next;
    });
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      await apiDelete(`/chat/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSessionId === sessionId) {
        setActiveSessionId(null);
        setSessionDetail(null);
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || !activeSessionId || sending) return;

    const userMessage = input.trim();
    setInput("");
    setSending(true);

    // On first message in session, build context prefix for AI (not stored in DB)
    const isFirstMessage =
      !sessionDetail?.messages || sessionDetail.messages.length === 0;
    let prefix = "";
    if (isFirstMessage) {
      if (activeModes.size > 0) {
        prefix += ANALYSIS_MODES
          .filter((m) => activeModes.has(m.id))
          .map((m) => m.prompt)
          .join("");
      }
      if (attachedResources.length > 0) {
        prefix += "[ATTACHED RESOURCES FOR ANALYSIS]\n";
        prefix += "The following repository/project infrastructure has been scanned. ";
        prefix += "Use this information to provide specific, data-backed cost analysis ";
        prefix += "based on the ACTUAL infrastructure in use.\n\n";
        for (const r of attachedResources) {
          prefix += r.context + "\n\n";
        }
        prefix += "[END ATTACHED RESOURCES]\n\n";
      }
      if (prefix) {
        setModesLocked(true);
      }
    }

    // Show user message immediately
    const userMsgId = `user-${Date.now()}`;
    const streamingMsgId = `streaming-${Date.now()}`;

    setSessionDetail((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        messages: [
          ...prev.messages,
          {
            id: userMsgId,
            role: "user",
            content: userMessage,
            tokens_used: null,
            model_used: null,
            created_at: new Date().toISOString(),
          },
          {
            id: streamingMsgId,
            role: "assistant",
            content: "",
            tokens_used: null,
            model_used: null,
            created_at: new Date().toISOString(),
          },
        ],
      };
    });

    // Accumulate streamed text outside React state for performance
    let streamedText = "";

    try {
      await apiPostStream(
        `/chat/sessions/${activeSessionId}/messages?stream=true`,
        { content: userMessage, context_prefix: prefix || undefined },
        // onDelta — append text chunk
        (text) => {
          streamedText += text;
          const currentText = streamedText; // capture for closure
          setSending(false); // hide "Analyzing..." on first chunk
          setSessionDetail((prev) => {
            if (!prev) return prev;
            return {
              ...prev,
              messages: prev.messages.map((m) =>
                m.id === streamingMsgId ? { ...m, content: currentText } : m,
              ),
            };
          });
        },
        // onDone — replace streaming message with final persisted message
        (finalMsg) => {
          setSessionDetail((prev) => {
            if (!prev) return prev;
            return {
              ...prev,
              messages: prev.messages.map((m) =>
                m.id === streamingMsgId ? (finalMsg as unknown as ChatMessage) : m,
              ),
            };
          });
          fetchSessions();
        },
        // onError
        (error) => {
          setSessionDetail((prev) => {
            if (!prev) return prev;
            return {
              ...prev,
              messages: prev.messages.map((m) =>
                m.id === streamingMsgId
                  ? { ...m, content: `Error: ${error}`, model_used: "error" }
                  : m,
              ),
            };
          });
        },
      );
    } catch (err) {
      console.error("Stream connection failed:", err);
      setSessionDetail((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          messages: prev.messages.map((m) =>
            m.id === streamingMsgId
              ? { ...m, content: "Connection error. Please try again.", model_used: "error" }
              : m,
          ),
        };
      });
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCreateComparison = async () => {
    if (!activeSessionId || creatingComparison) return;
    setCreatingComparison(true);
    try {
      // Use a long timeout — AI extraction can take 60-90 seconds
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 180000); // 3 minutes
      const response = await fetch(`/api/chat/sessions/${activeSessionId}/create-comparison`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
        signal: controller.signal,
      });
      clearTimeout(timeoutId);

      if (response.ok) {
        const comparison = await response.json() as Comparison;
        router.push(`/comparisons/${comparison.id}`);
      } else {
        const body = await response.text().catch(() => "");
        console.error("Comparison creation failed:", response.status, body);
        alert("Could not create comparison. Make sure the conversation includes cost data for at least two services.");
      }
    } catch (err) {
      // Network/timeout error — the backend may still be processing
      // Navigate to comparisons list so the user can find it
      console.error("Comparison request error (may still complete):", err);
      router.push("/comparisons");
    } finally {
      setCreatingComparison(false);
    }
  };

  return (
    <div
      className="flex h-[calc(100vh-7rem)] gap-0 rounded-xl border overflow-hidden"
      style={{
        backgroundColor: "var(--card)",
        borderColor: "var(--border)",
      }}
    >
      {/* Sessions sidebar */}
      <div
        className="flex w-64 shrink-0 flex-col border-r"
        style={{ borderColor: "var(--border)" }}
      >
        {/* New chat button */}
        <div className="p-3">
          <button
            onClick={handleNewChat}
            className="flex w-full items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors"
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
            New Chat
          </button>
        </div>

        {/* Session list */}
        <div className="flex-1 overflow-y-auto p-2">
          {loadingSessions ? (
            <div className="flex items-center justify-center py-8">
              <Loader2
                className="h-5 w-5 animate-spin"
                style={{ color: "var(--muted-foreground)" }}
              />
            </div>
          ) : sessions.length === 0 ? (
            <p
              className="px-3 py-8 text-center text-sm"
              style={{ color: "var(--muted-foreground)" }}
            >
              No conversations yet
            </p>
          ) : (
            <ul className="space-y-1">
              {sessions.map((session) => (
                <li key={session.id} className="group relative">
                  <button
                    onClick={() => setActiveSessionId(session.id)}
                    className={cn(
                      "flex w-full flex-col rounded-md px-3 py-2 text-left text-sm transition-colors",
                      activeSessionId === session.id
                        ? "bg-accent text-accent-foreground"
                        : "text-foreground hover:bg-accent/50",
                    )}
                  >
                    <span className="truncate font-medium">
                      {session.title || "New Chat"}
                    </span>
                    <span
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      {session.message_count} messages -{" "}
                      {formatRelative(session.updated_at)}
                    </span>
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteSession(session.id);
                    }}
                    className="absolute right-2 top-2 hidden rounded p-1 transition-colors group-hover:block"
                    style={{ color: "var(--muted-foreground)" }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.color = "var(--destructive)";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.color = "var(--muted-foreground)";
                    }}
                    title="Delete session"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex flex-1 flex-col">
        {!activeSessionId ? (
          /* Empty state */
          <div className="flex flex-1 flex-col items-center justify-center gap-4">
            <MessageSquare
              className="h-12 w-12"
              style={{ color: "var(--muted-foreground)" }}
            />
            <div className="text-center">
              <h2 className="text-lg font-semibold">AI Cost Assistant</h2>
              <p
                className="mt-1 text-sm"
                style={{ color: "var(--muted-foreground)" }}
              >
                Start a new chat to get Azure cost optimization advice.
              </p>
            </div>
            <button
              onClick={handleNewChat}
              className="inline-flex items-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition-colors"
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
              Start a Chat
            </button>
          </div>
        ) : (
          <>
            {/* Session title + actions */}
            <div
              className="flex h-12 shrink-0 items-center justify-between border-b px-4"
              style={{ borderColor: "var(--border)" }}
            >
              <h2 className="truncate text-sm font-semibold">
                {sessionDetail?.title || "New Chat"}
              </h2>
              {sessionDetail && sessionDetail.messages.length >= 2 && (
                <button
                  onClick={handleCreateComparison}
                  disabled={creatingComparison}
                  className="inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-medium transition-colors disabled:opacity-50"
                  style={{
                    borderColor: "var(--input)",
                    backgroundColor: "var(--background)",
                    color: "var(--foreground)",
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundColor = "var(--accent)";
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundColor = "var(--background)";
                  }}
                  title="Extract a structured comparison from this conversation"
                >
                  {creatingComparison ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <ArrowRightLeft className="h-3.5 w-3.5" />
                  )}
                  {creatingComparison ? "Extracting..." : "Create Comparison"}
                </button>
              )}
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {loadingMessages ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2
                    className="h-5 w-5 animate-spin"
                    style={{ color: "var(--muted-foreground)" }}
                  />
                </div>
              ) : sessionDetail?.messages.length === 0 ? (
                <div
                  className="py-12 text-center text-sm"
                  style={{ color: "var(--muted-foreground)" }}
                >
                  Send a message to start the conversation.
                </div>
              ) : (
                <>
                  {sessionDetail?.messages.map((msg) => (
                    <div
                      key={msg.id}
                      className={cn(
                        "flex",
                        msg.role === "user" ? "justify-end" : "justify-start",
                      )}
                    >
                      <div
                        className={cn(
                          "max-w-[75%] rounded-xl px-4 py-3 text-sm",
                          msg.role === "user" ? "rounded-br-sm" : "rounded-bl-sm",
                        )}
                        style={
                          msg.role === "user"
                            ? {
                                backgroundColor: "var(--primary)",
                                color: "var(--primary-foreground)",
                              }
                            : {
                                backgroundColor:
                                  "color-mix(in oklch, var(--muted) 80%, transparent)",
                                color: "var(--foreground)",
                              }
                        }
                      >
                        {msg.role === "user" ? (
                          <p className="whitespace-pre-wrap leading-relaxed">
                            {msg.content}
                          </p>
                        ) : (
                          <div className="prose prose-sm dark:prose-invert max-w-none leading-relaxed [&_table]:text-sm [&_th]:px-3 [&_th]:py-1.5 [&_td]:px-3 [&_td]:py-1.5 [&_th]:text-left [&_table]:border-collapse [&_th]:border [&_td]:border [&_th]:border-border [&_td]:border-border [&_pre]:bg-black/10 [&_pre]:rounded-md [&_pre]:p-3 [&_code]:text-xs">
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                              {msg.content}
                            </ReactMarkdown>
                          </div>
                        )}
                        {msg.model_used && msg.model_used !== "error" && (
                          <p className="mt-1 text-xs opacity-60">
                            {msg.model_used} | {msg.tokens_used} tokens
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                  {sending && (
                    <div className="flex justify-start">
                      <div
                        className="rounded-xl rounded-bl-sm px-4 py-3 text-sm"
                        style={{
                          backgroundColor:
                            "color-mix(in oklch, var(--muted) 80%, transparent)",
                          color: "var(--muted-foreground)",
                        }}
                      >
                        <div className="flex items-center gap-2">
                          <Loader2 className="h-4 w-4 animate-spin" />
                          Analyzing...
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Resource Attachments */}
            {!modesLocked && (
              <div
                className="shrink-0 border-t px-4 py-2"
                style={{ borderColor: "var(--border)" }}
              >
                {/* Attached resources badges */}
                {attachedResources.length > 0 && (
                  <div className="mb-2 flex flex-wrap items-center gap-1.5">
                    <span
                      className="text-xs"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      Resources:
                    </span>
                    {attachedResources.map((r) => (
                      <span
                        key={r.name}
                        className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium"
                        style={{
                          borderColor: "color-mix(in oklch, var(--primary) 40%, transparent)",
                          backgroundColor: "color-mix(in oklch, var(--primary) 8%, transparent)",
                          color: "var(--primary)",
                        }}
                      >
                        {r.source === "github" ? (
                          <Github className="h-3 w-3" />
                        ) : (
                          <FolderOpen className="h-3 w-3" />
                        )}
                        {r.name}
                        <span
                          className="opacity-60"
                        >
                          ({r.total_files} files)
                        </span>
                        <button
                          onClick={() => removeResource(r.name)}
                          className="ml-0.5 rounded-full p-0.5 transition-colors hover:bg-black/10"
                        >
                          <X className="h-2.5 w-2.5" />
                        </button>
                      </span>
                    ))}
                  </div>
                )}

                {/* Add resource input */}
                {showResourceInput ? (
                  <div className="flex items-center gap-2">
                    <div
                      className="flex flex-1 items-center gap-2 rounded-md border px-2.5 py-1.5"
                      style={{
                        borderColor: "var(--input)",
                        backgroundColor: "var(--background)",
                      }}
                    >
                      <FolderGit2
                        className="h-3.5 w-3.5 shrink-0"
                        style={{ color: "var(--muted-foreground)" }}
                      />
                      <input
                        type="text"
                        value={resourceInput}
                        onChange={(e) => setResourceInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") handleScanResource();
                          if (e.key === "Escape") {
                            setShowResourceInput(false);
                            setResourceInput("");
                          }
                        }}
                        placeholder="Local path (api-gateway) or GitHub URL (org/repo)"
                        className="flex-1 bg-transparent text-xs outline-none placeholder:text-muted-foreground"
                        style={{ color: "var(--foreground)" }}
                        autoFocus
                        disabled={scanningResource}
                      />
                      {scanningResource && (
                        <Loader2
                          className="h-3.5 w-3.5 shrink-0 animate-spin"
                          style={{ color: "var(--muted-foreground)" }}
                        />
                      )}
                    </div>
                    <button
                      onClick={handleScanResource}
                      disabled={!resourceInput.trim() || scanningResource}
                      className="rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors disabled:opacity-40"
                      style={{
                        backgroundColor: "var(--primary)",
                        color: "var(--primary-foreground)",
                      }}
                    >
                      {scanningResource ? "Scanning..." : "Scan"}
                    </button>
                    <button
                      onClick={() => {
                        setShowResourceInput(false);
                        setResourceInput("");
                      }}
                      className="rounded p-1 transition-colors"
                      style={{ color: "var(--muted-foreground)" }}
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setShowResourceInput(true)}
                    className="inline-flex items-center gap-1.5 text-xs transition-colors"
                    style={{ color: "var(--muted-foreground)" }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.color = "var(--foreground)";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.color = "var(--muted-foreground)";
                    }}
                  >
                    <FolderGit2 className="h-3.5 w-3.5" />
                    Attach repo for analysis
                  </button>
                )}
              </div>
            )}

            {/* Locked resource badges (after first message) */}
            {modesLocked && attachedResources.length > 0 && (
              <div
                className="shrink-0 border-t px-4 py-2"
                style={{ borderColor: "var(--border)" }}
              >
                <div className="flex items-center gap-1.5">
                  <span
                    className="text-xs"
                    style={{ color: "var(--muted-foreground)" }}
                  >
                    Resources:
                  </span>
                  {attachedResources.map((r) => (
                    <span
                      key={r.name}
                      className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium"
                      style={{
                        borderColor: "color-mix(in oklch, var(--primary) 40%, transparent)",
                        backgroundColor: "color-mix(in oklch, var(--primary) 8%, transparent)",
                        color: "var(--primary)",
                      }}
                    >
                      {r.source === "github" ? (
                        <Github className="h-3 w-3" />
                      ) : (
                        <FolderOpen className="h-3 w-3" />
                      )}
                      {r.name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Analysis Mode Toggles */}
            <div
              className="shrink-0 border-t px-4 py-2"
              style={{ borderColor: "var(--border)" }}
            >
              {!modesLocked ? (
                <div>
                  <p
                    className="mb-2 text-xs font-medium"
                    style={{ color: "var(--muted-foreground)" }}
                  >
                    Analysis Mode — frame how the AI evaluates costs:
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {ANALYSIS_MODES.map((mode) => {
                      const active = activeModes.has(mode.id);
                      const Icon = mode.icon;
                      return (
                        <button
                          key={mode.id}
                          onClick={() => toggleMode(mode.id)}
                          className={cn(
                            "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-all",
                            active ? "shadow-sm" : "opacity-60 hover:opacity-100",
                          )}
                          style={{
                            borderColor: active ? mode.color : "var(--input)",
                            backgroundColor: active
                              ? `color-mix(in oklch, ${mode.color} 12%, transparent)`
                              : "transparent",
                            color: active ? mode.color : "var(--muted-foreground)",
                          }}
                          title={mode.description}
                        >
                          <Icon className="h-3 w-3" />
                          {mode.shortLabel}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ) : activeModes.size > 0 ? (
                <div className="flex items-center gap-1.5">
                  <span
                    className="text-xs"
                    style={{ color: "var(--muted-foreground)" }}
                  >
                    Mode:
                  </span>
                  {ANALYSIS_MODES.filter((m) => activeModes.has(m.id)).map(
                    (mode) => {
                      const Icon = mode.icon;
                      return (
                        <span
                          key={mode.id}
                          className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium"
                          style={{
                            borderColor: mode.color,
                            backgroundColor: `color-mix(in oklch, ${mode.color} 12%, transparent)`,
                            color: mode.color,
                          }}
                        >
                          <Icon className="h-3 w-3" />
                          {mode.shortLabel}
                        </span>
                      );
                    },
                  )}
                </div>
              ) : null}
            </div>

            {/* Input */}
            <div
              className="shrink-0 border-t p-4"
              style={{ borderColor: "var(--border)" }}
            >
              <div
                className="flex items-end gap-2 rounded-lg border px-3 py-2"
                style={{
                  borderColor: "var(--input)",
                  backgroundColor: "var(--background)",
                }}
              >
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder={
                    activeModes.size > 0
                      ? "Ask about Azure costs (analysis modes active)..."
                      : "Ask about Azure costs..."
                  }
                  rows={1}
                  className="flex-1 resize-none bg-transparent text-sm outline-none placeholder:text-muted-foreground"
                  style={{
                    minHeight: "1.5rem",
                    maxHeight: "8rem",
                    color: "var(--foreground)",
                  }}
                />
                <button
                  onClick={handleSend}
                  disabled={!input.trim() || sending}
                  className="shrink-0 rounded-md p-1.5 transition-colors disabled:opacity-40"
                  style={{
                    backgroundColor: "var(--primary)",
                    color: "var(--primary-foreground)",
                  }}
                >
                  {sending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Send className="h-4 w-4" />
                  )}
                </button>
              </div>
              <p
                className="mt-1 text-xs"
                style={{ color: "var(--muted-foreground)" }}
              >
                Press Enter to send, Shift+Enter for a new line
              </p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
