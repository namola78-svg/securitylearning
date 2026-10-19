import { NextRequest } from "next/server";
import { submitAttempt } from "@/lib/server/demo-assessment-http";
export const runtime = "nodejs";
export async function POST(request: NextRequest, context: { params: Promise<{ attemptId: string }> }) {
  return submitAttempt(request, (await context.params).attemptId);
}
