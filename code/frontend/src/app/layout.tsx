import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "OrchestrateAI — AI Marketing Decision Strategist",
  description:
    "Multimodal AI Marketing Strategist & Budget Allocation Engine for HackerRank Orchestrate",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#07090E] text-slate-100 antialiased">
        <Sidebar />
        <main className="lg:pl-64">
          <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-8 sm:py-8">
            {children}
          </div>
        </main>
      </body>
    </html>
  );
}
