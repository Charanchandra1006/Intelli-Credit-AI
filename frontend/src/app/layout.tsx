import Link from "next/link";
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Providers from "./providers";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Intelli-Credit Dashboard",
  description: "AI-Powered Corporate Credit Decisioning Engine",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Providers>
          <div className="min-h-screen flex flex-col">
            <header className="bg-slate-900 border-b border-slate-800 text-white px-6 py-4 flex items-center justify-between shadow-sm">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 bg-blue-600 rounded flex items-center justify-center font-bold text-lg">
                  IC
                </div>
                <h1 className="text-xl font-semibold tracking-tight">
                  Intelli-Credit
                </h1>
              </div>
              <nav className="flex items-center gap-5 text-sm font-medium text-slate-300">
                <Link href="/upload" className="hover:text-white transition-colors">
                  New Analysis
                </Link>
                <Link href="/history" className="hover:text-white transition-colors">
                  History
                </Link>
                <Link href="/analysis" className="hover:text-white transition-colors">
                  Report
                </Link>
              </nav>
            </header>
            <main className="flex-1 overflow-x-hidden">{children}</main>
          </div>
        </Providers>
      </body>
    </html>
  );
}
