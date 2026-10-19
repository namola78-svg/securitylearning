import { NextRequest } from "next/server";
import { getAttempt } from "@/lib/server/demo-assessment-http";
export const runtime = "nodejs";
export async function GET(request: NextRequest, context: { params: Promise<{ attemptId: string }> }) {
  return getAttempt(request, (await context.params).attemptId);
}
