import { cookies } from "next/headers";

/**
 * Streaming proxy for chat SSE — bypasses Next.js rewrite proxy which
 * buffers chunked responses and breaks Server-Sent Events.
 */
export async function POST(
  request: Request,
  { params }: { params: Promise<{ sessionId: string }> },
) {
  const { sessionId } = await params;
  const url = new URL(request.url);
  const stream = url.searchParams.get("stream");

  const backendUrl =
    process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";
  const target = `${backendUrl}/api/chat/sessions/${sessionId}/messages${stream === "true" ? "?stream=true" : ""}`;

  // Forward cookies for auth
  const cookieStore = await cookies();
  const cookieHeader = cookieStore
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");

  const body = await request.text();

  const backendRes = await fetch(target, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Cookie: cookieHeader,
    },
    body,
  });

  if (!backendRes.ok) {
    const text = await backendRes.text().catch(() => "");
    return new Response(text, {
      status: backendRes.status,
      headers: { "Content-Type": "application/json" },
    });
  }

  // For non-streaming, just return the JSON
  if (stream !== "true") {
    const json = await backendRes.text();
    return new Response(json, {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }

  // For streaming, pipe the SSE body through directly
  return new Response(backendRes.body, {
    status: 200,
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
}
