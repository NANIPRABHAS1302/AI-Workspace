import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Workspace v0.1 — Multi-Workspace AI & Deterministic Analytics",
  description:
    "Production-style multi-workspace AI platform powered by Next.js 15, FastAPI, deterministic Pandas analytics, and Gemini 3.5 Flash Lite.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0B0D12] text-gray-100 antialiased selection:bg-[#E11D48]/30 selection:text-white">
        {children}
      </body>
    </html>
  );
}
