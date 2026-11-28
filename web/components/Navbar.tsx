"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { usePoll, wrap } from "./ui";

/** The symbol on a transparent background; a deeper-teal variant is shown in the light theme. */
function LogoMark({ priority }: { priority?: boolean }) {
  return (
    <>
      <Image src="/logo-mark-dark.png" alt="" width={560} height={350} priority={priority} className="logo-dark h-8 w-auto" />
      <Image src="/logo-mark-light.png" alt="" width={560} height={350} priority={priority} className="logo-light h-8 w-auto" />
    </>
  );
}

function Ticker() {
  const { t } = useApp();
  const { data } = usePoll<any[]>(() => api("/api/feed?limit=16"), 4000, []);
  const items = (data || []).map((e) => ({
    id: e.id, href: e.job_id ? `/jobs/${e.job_id}` : "/feed",
    bad: e.kind === "refunded" || e.kind === "timeout_refund" || e.kind === "settlement_error",
    text: `${t("ev_" + e.kind)}${e.agent ? " · " + e.agent.title : ""}${e.payload.amount_kas != null ? " · " + e.payload.amount_kas + " KAS" : ""}${e.job_id ? " · #" + e.job_id : ""}`,
  }));
  const row = items.length ? [...items, ...items] : [];
  return (
    <div className="ticker overflow-hidden border-b border-line bg-wash" aria-label="live settlements">
      <div className={`${wrap} flex h-8 items-center gap-4`}>
        <span className="num flex shrink-0 items-center gap-2 text-[10px] uppercase tracking-[0.14em] text-muted"><span className="live-dot inline-block h-1.5 w-1.5 bg-accent" />live</span>
        <div className="relative flex-1 overflow-hidden">
          {row.length === 0 ? <span className="num text-[11px] text-faint">{t("ticker_empty")}</span> : (
            <div className="ticker-track flex w-max gap-10 whitespace-nowrap">
              {row.map((it, i) => (
                <Link key={i} href={it.href} className={`num text-[11px] uppercase tracking-[0.08em] ${it.bad ? "text-bad" : "text-muted"} hover:text-fg`}>{it.text}</Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function Navbar() {
  const { t, lang, setLang, theme, toggleTheme, user, signOut } = useApp();
  const path = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  useEffect(() => { document.body.style.overflow = open ? "hidden" : ""; }, [open]);

  const links = [
    { href: "/", label: t("nav_market") },
    ...(user ? [{ href: "/jobs", label: t("nav_purchases") }, { href: "/sell", label: t("nav_sell") }, { href: "/wallet", label: t("nav_wallet") }] : []),
    { href: "/feed", label: t("nav_feed") },
    { href: "/about", label: t("nav_about") },
    ...(user?.role === "admin" ? [{ href: "/admin", label: t("nav_admin") }] : []),
  ];
  const active = (h: string) => (h === "/" ? path === "/" : path.startsWith(h));

  const utilities = (
    <>
      <div className="num flex text-[11px] uppercase tracking-[0.1em]">
        {(["en", "fr"] as const).map((l, i) => (
          <button key={l} onClick={() => setLang(l)} className={`px-1.5 transition ${i === 0 ? "border-r border-line2" : ""} ${lang === l ? "text-accent" : "text-faint hover:text-fg"}`}>{l}</button>
        ))}
      </div>
      <button onClick={toggleTheme} className="num text-[11px] uppercase tracking-[0.1em] text-faint transition hover:text-fg" aria-label={t("theme")}>{theme === "dark" ? t("light") : t("dark")}</button>
    </>
  );

  return (
    <header className="sticky top-0 z-30 bg-bg">
      <div className={`${wrap} flex h-14 items-center gap-8`}>
        <Link href="/" className="flex items-center gap-2.5" aria-label="Agent Market">
          <LogoMark priority />
          <span className="display text-[1.35rem]">Kas<span className="text-accent">Guard</span></span>
        </Link>
        <nav className="hidden items-center gap-5 whitespace-nowrap md:flex">
          {links.map((l) => (
            <Link key={l.href} href={l.href} className={`relative py-1 text-sm transition ${active(l.href) ? "text-fg" : "text-muted hover:text-fg"}`}>
              {l.label}
              {active(l.href) && <span className="absolute -bottom-[15px] left-0 right-0 h-px bg-accent" />}
            </Link>
          ))}
        </nav>
        <div className="ml-auto hidden items-center gap-4 whitespace-nowrap md:flex">
          {utilities}
          {user ? (
            <button className="btn-line !py-1.5" title={user.name} onClick={() => { signOut(); router.push("/"); }}>{t("sign_out")}</button>
          ) : (
            <Link href="/login" className="btn !py-1.5">{t("sign_in")}</Link>
          )}
        </div>
        <button className="num ml-auto text-xs uppercase tracking-[0.12em] md:hidden" onClick={() => setOpen(true)} aria-label="menu">{t("menu")}</button>
      </div>
      <Ticker />

      {open && (
        <div className="fixed inset-0 z-40 flex flex-col bg-bg md:hidden">
          <div className={`${wrap} flex h-14 items-center justify-between`}>
            <span className="flex items-center gap-2.5"><LogoMark /><span className="display text-[1.35rem]">Kas<span className="text-accent">Guard</span></span></span>
            <button className="num text-xs uppercase tracking-[0.12em]" onClick={() => setOpen(false)}>{t("close")}</button>
          </div>
          <nav className={`${wrap} flex flex-1 flex-col justify-center gap-1`}>
            {links.map((l) => (
              <Link key={l.href} href={l.href} className={`display border-b border-line py-3 text-4xl ${active(l.href) ? "text-accent" : ""}`}>{l.label}</Link>
            ))}
          </nav>
          <div className={`${wrap} flex flex-wrap items-center gap-5 pb-8`}>
            {utilities}
            {user ? <button className="btn-line ml-auto" onClick={() => { signOut(); router.push("/"); }}>{t("sign_out")}</button> : <Link href="/login" className="btn ml-auto">{t("sign_in")}</Link>}
          </div>
        </div>
      )}
      <div className="border-b border-line" />
    </header>
  );
}
