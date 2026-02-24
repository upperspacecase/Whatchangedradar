import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "What Changed Radar",
  description: "Signal, not noise. Monitors regulatory shifts, AI capability jumps, market disruptions, and geopolitical moves.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
