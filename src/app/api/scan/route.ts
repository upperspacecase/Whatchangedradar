import { NextRequest, NextResponse } from "next/server";
import { scan } from "@/lib/engine";
import type { RadarConfig } from "@/lib/types";
import { DEFAULT_CONFIG } from "@/lib/types";

export const maxDuration = 60; // Vercel function timeout

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const config: RadarConfig = {
      context: body.context ?? DEFAULT_CONFIG.context,
      feeds: body.feeds?.length ? body.feeds : DEFAULT_CONFIG.feeds,
      lookbackHours: body.lookbackHours ?? DEFAULT_CONFIG.lookbackHours,
      minScore: body.minScore ?? DEFAULT_CONFIG.minScore,
      maxItems: body.maxItems ?? DEFAULT_CONFIG.maxItems,
    };

    const apiKey = process.env.ANTHROPIC_API_KEY;
    const result = await scan(config, apiKey);

    return NextResponse.json(result);
  } catch (error) {
    console.error("Scan error:", error);
    return NextResponse.json(
      { error: "Scan failed" },
      { status: 500 }
    );
  }
}
