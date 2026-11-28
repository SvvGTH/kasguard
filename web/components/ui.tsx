"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { translateError } from "@/lib/errors";
import { useApp } from "@/lib/providers";

export const wrap = "mx-auto w-full max-w-[1180px] px-5";

export function TxLink({ tx, label }: { tx: string | null | undefined; label?: string }) {
  const { cfg, t } = useApp();
  const [copied, setCopied] = useState(false);
  if (!tx) return <span className="num text-faint">-</span>;
  const short = tx.slice(0, 8) + "…" + tx.slice(-6);
  const copy = () => { navigator.clipboard?.writeText(tx); setCopied(true); setTimeout(() => setCopied(false), 1200); };
  return (
    <span className="num inline-flex items-center gap-2 text-xs">
      {label && <span className="font-sans text-muted">{label}</span>}
      {cfg?.explorer_tx_url ? (
        <a className="text-accent underline decoration-line2 underline-offset-4 hover:decoration-accent" target="_blank" rel="noreferrer" href={cfg.explorer_tx_url.replace("{tx}", tx)}>{short}</a>
      ) : (
        <span title={t("simulated_tx")}>{short}</span>
      )}
      <button onClick={copy} className="text-faint transition hover:text-accent" aria-label="copy">{copied ? "✓" : "copy"}</button>
    </span>
  );
}

const STATUS_COLOR: Record<string, string> = {
  paid: "bg-warn", verifying: "bg-warn", paid_out: "bg-accent", refunded: "bg-bad", settlement_error: "bg-bad",
  active: "bg-accent", closed: "bg-faint",
};
export function StatusBadge({ status }: { status: string }) {
  const { t } = useApp();
  const live = status === "paid" || status === "verifying";
  return (
    <span className="num inline-flex items-center gap-2 text-[11px] uppercase tracking-[0.1em]">
      <span className={`inline-block h-1.5 w-1.5 ${STATUS_COLOR[status] || "bg-faint"} ${live ? "live-dot" : ""}`} />
      {t("status_" + status)}
    </span>
  );
}

export function Rating({ value, count }: { value: number | null; count?: number }) {
  if (value == null) return <span className="num text-xs text-faint">-</span>;
  return (
    <span className="num inline-flex items-baseline gap-1 text-sm">
      <span className="text-warn">★</span>{value.toFixed(1)}{count != null && <span className="text-xs text-faint">({count})</span>}
    </span>
  );
}

export function StarInput({ value, onChange }: { value: number; onChange: (n: number) => void }) {
  return (
    <span className="inline-flex gap-1 text-2xl">
      {[1, 2, 3, 4, 5].map((n) => (
        <button key={n} type="button" onClick={() => onChange(n)} aria-label={`${n}`} className={`transition ${n <= value ? "text-warn" : "text-line2 hover:text-warn"}`}>★</button>
      ))}
    </span>
  );
}

/** Track record: share of successful jobs as a thin segmented bar. */
/** Neutral initials chip shown before a seller's name (one place to restyle all of them). */
export function SellerAvatar({ name }: { name: string }) {
  const initials = (name || "?").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase() || "?";
  return <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full border border-line2 text-[10px] font-medium tracking-wide text-muted">{initials}</span>;
}

export function RecordBar({ ok, fail }: { ok: number; fail: number }) {
  const { t } = useApp();
  const total = ok + fail;
  return (
    <span className="inline-flex items-center gap-2" title={t("record_hint")}>
      <span className="flex h-[5px] w-16 overflow-hidden bg-line">
        {total > 0 && <><span className="bg-accent" style={{ width: `${(ok / total) * 100}%` }} /><span className="bg-bad" style={{ width: `${(fail / total) * 100}%` }} /></>}
      </span>
      <span className="num text-xs text-muted">{total ? `${ok}–${fail}` : "new"}</span>
    </span>
  );
}

export function ErrorBox({ error }: { error: string | null }) {
  const { t } = useApp();
  if (!error) return null;
  return <p role="alert" className="border-l-2 border-bad py-0.5 pl-3 text-sm text-bad">{translateError(error, t)}</p>;
}

export function Skeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: lines }).map((_, i) => <div key={i} className="skeleton h-4" style={{ width: `${90 - i * 14}%` }} />)}
    </div>
  );
}
export const Spinner = () => <span className="num live-dot inline-block tracking-[0.25em]" aria-label="loading">···</span>;

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="border-y border-dashed border-line2 py-10 text-center text-sm text-muted">{children}</div>;
}

export function PageHead({ eyebrow, title, sub, actions }: { eyebrow?: string; title: string; sub?: string; actions?: React.ReactNode }) {
  return (
    <header className="mb-10 grid gap-6 border-b border-line pb-8 md:grid-cols-12 md:items-end">
      <div className="md:col-span-8">
        {eyebrow && <div className="eyebrow mb-3">{eyebrow}</div>}
        <h1 className="display text-[2.6rem] md:text-6xl">{title}</h1>
      </div>
      <div className="flex flex-col items-start gap-4 md:col-span-4 md:items-end md:text-right">
        {sub && <p className="max-w-sm text-sm text-muted">{sub}</p>}
        {actions}
      </div>
    </header>
  );
}

export function Section({ title, aside, children }: { title: string; aside?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="border-t border-line pt-5">
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <h2 className="eyebrow !text-fg">{title}</h2>{aside}
      </div>
      {children}
    </section>
  );
}

export function Gate({ admin, children }: { admin?: boolean; children: React.ReactNode }) {
  const { user, loading, t } = useApp();
  const router = useRouter();
  useEffect(() => { if (!loading && !user) router.replace("/login"); }, [loading, user, router]);
  if (loading || !user) return <div className={`${wrap} py-20`}><Skeleton lines={4} /></div>;
  if (admin && user.role !== "admin") return <div className={`${wrap} py-20 text-bad`}>{t("admin_only")}</div>;
  return <>{children}</>;
}

export function usePoll<T>(fn: () => Promise<T>, ms: number, deps: unknown[] = [], stop?: (d: T) => boolean) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const d = await fn();
        if (!alive) return;
        setData(d); setError(null);
        if (stop && stop(d)) return;
      } catch (e: any) { if (alive) setError(e.message); }
      if (alive) timer = setTimeout(tick, ms);
    };
    tick();
    return () => { alive = false; clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data, error, reload: async () => { try { setData(await fn()); } catch (e: any) { setError(e.message); } } };
}

/** Seconds left until a unix timestamp, ticking every second. */
export function useCountdown(deadline: number | null | undefined, active: boolean) {
  const [now, setNow] = useState(() => Date.now() / 1000);
  useEffect(() => {
    if (!active || !deadline) return;
    const i = setInterval(() => setNow(Date.now() / 1000), 1000);
    return () => clearInterval(i);
  }, [deadline, active]);
  return deadline ? Math.max(0, Math.ceil(deadline - now)) : null;
}
export const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
