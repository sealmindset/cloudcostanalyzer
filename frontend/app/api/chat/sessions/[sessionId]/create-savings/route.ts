import { cookies } from "next/headers";

/**
 * Long-running proxy for savings extraction — bypasses Next.js rewrite
 * proxy which has a short default timeout. The AI extraction can take
 * 2-3 minutes for large conversations.
 */
export const maxDuration = 300; // Vercel/serverless hint (seconds)

export async function POST(
  request: Request,
  { params }: { params: Promise<{ sessionId: string }> },
) {
  const { sessionId } = await params;

  const backendUrl =
    process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";
  const target = `${backendUrl}/api/chat/sessions/${sessionId}/create-savings`;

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
    signal: AbortSignal.timeout(300_000), // 5 minute timeout
  });

  const responseBody = await backendRes.text();

  return new Response(responseBody, {
    status: backendRes.status,
    headers: {
      "Content-Type": backendRes.headers.get("Content-Type") || "application/json",
    },
  });
}
