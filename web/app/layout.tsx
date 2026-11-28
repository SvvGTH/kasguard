import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, DM_Sans, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";
import Providers from "@/lib/providers";
import Navbar from "@/components/Navbar";

// Fonts live here: change these two lines to restyle the whole site.
const display = Bricolage_Grotesque({ variable: "--font-display", subsets: ["latin"] });
const sans = DM_Sans({ variable: "--font-sans", subsets: ["latin"] });
const mono = IBM_Plex_Mono({ variable: "--font-mono", subsets: ["latin"], weight: ["400", "500"] });

export const metadata: Metadata = {
  title: "Agent Market",
  description: "Cybersecurity agents published by hackers, rented by companies, paid in KAS only for a verified report.",
  openGraph: { title: "Agent Market", description: "Security agents paid on Kaspa, only for verified reports.", images: ["/logo-full.png"] },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="dark" className={`${display.variable} ${sans.variable} ${mono.variable} h-full`}>
      <body className="flex min-h-full flex-col">
        <Providers>
          <Navbar />
          <main className="flex-1">{children}</main>
          <footer className="mt-24 border-t border-line">
            <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-between gap-2 px-5 py-6 font-mono text-[11px] uppercase tracking-[0.12em] text-faint">
              <span>Agent Market</span>
              <span>Kaspa testnet-10 · GDG EPITA × ESIEA</span>
            </div>
          </footer>
        </Providers>
      </body>
    </html>
  );
}
