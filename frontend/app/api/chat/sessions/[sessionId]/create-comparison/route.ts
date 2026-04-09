import { cookies } from "next/headers";

/**
 * Long-running proxy for comparison extraction — bypasses Next.js rewrite
 * proxy which has a short default timeout. The AI extraction can take
 * 2-3 minutes for large conversations.
 */
export const maxDuration = 300;

export async function POST(
  request: Request,
  { params }: { params: Promise<{ sessionId: string }> },
) {
  const { sessionId } = await params;

  const backendUrl =
    process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";
  const target = `${backendUrl}/api/chat/sessions/${sessionId}/create-comparison`;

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
    signal: AbortSignal.timeout(300_000),
  });

  const responseBody = await backendRes.text();

  return new Response(responseBody, {
    status: backendRes.status,
    headers: {
      "Content-Type": backendRes.headers.get("Content-Type") || "application/json",
    },
  });
}
