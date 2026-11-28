"use client";
import Link from "next/link";
import { useState } from "react";
import { api, fmtDate, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { Empty, ErrorBox, Gate, PageHead, Section, Skeleton, StatusBadge, TxLink, usePoll, wrap } from "@/components/ui";

export default function Admin() {
  return <Gate admin><Inner /></Gate>;
}

const TABS = ["overview", "jobs", "listings", "users", "reviews", "settings", "audit", "demo"] as const;

function Inner() {
  const { t } = useApp();
  const [tab, setTab] = useState<(typeof TABS)[number]>("overview");
  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_admin")} title={t("admin_title")} />
      <div className="num -mx-5 mb-10 flex gap-6 overflow-x-auto overflow-y-hidden border-b border-line px-5 text-[11px] uppercase tracking-[0.1em]">
        {TABS.map((k) => (
          <button key={k} onClick={() => setTab(k)} className={`-mb-px whitespace-nowrap border-b pb-3 transition ${tab === k ? "border-accent text-accent" : "border-transparent text-faint hover:text-fg"}`}>{t("tab_" + k)}</button>
        ))}
      </div>
      {tab === "overview" && <Overview />}
      {tab === "jobs" && <Jobs />}
      {tab === "listings" && <Listings />}
      {tab === "users" && <Users />}
      {tab === "reviews" && <Reviews />}
      {tab === "settings" && <Settings />}
      {tab === "audit" && <Audit />}
      {tab === "demo" && <Demo />}
    </div>
  );
}

function Overview() {
  const { t } = useApp();
  const { data: o } = usePoll<any>(() => api("/api/admin/overview"), 3000, []);
  if (!o) return <Skeleton lines={5} />;
  const max = Math.max(1, ...o.activity.map((a: any) => a.n));
  const figures: [string, string | number, string?][] = [
    [t("ov_users"), o.users], [t("ov_listings"), `${o.listings_active}/${o.listings_total}`], [t("ov_jobs"), o.jobs_total],
    [t("ov_success"), o.success_rate == null ? "-" : o.success_rate + "%"], [t("stat_volume"), fmtKas(o.volume_kas) + " KAS"],
    [t("ov_locked"), fmtKas(o.locked_kas) + " KAS"], [t("ov_flagged"), o.flagged_reviews, o.flagged_reviews ? "text-warn" : ""], [t("ov_errors"), o.settlement_errors, o.settlement_errors ? "text-bad" : ""],
  ];
  return (
    <div className="grid gap-14 md:grid-cols-12">
      <dl className="grid grid-cols-2 border-t border-line md:col-span-7">
        {figures.map(([k, v, c], i) => (
          <div key={k} className={`border-b border-line py-5 ${i % 2 ? "border-l pl-5" : ""}`}><dd className={`display text-4xl ${c || ""}`}>{v}</dd><dt className="eyebrow mt-1">{k}</dt></div>
        ))}
      </dl>
      <div className="space-y-12 md:col-span-5">
        <Section title={t("escrow_title")}>
          <div className="display text-6xl">{fmtKas(o.escrow_balance_kas)}<span className="num ml-2 text-sm text-muted">KAS</span></div>
          <div className="num mt-3 break-all text-xs text-muted">{o.escrow_address}</div>
          <p className="mt-4 border-l-2 border-warn pl-3 text-xs text-warn">{t("escrow_trust")}</p>
        </Section>
        <Section title={t("activity")}>
          {o.activity.length === 0 ? <p className="text-sm text-muted">{t("feed_empty")}</p> : (
            <div>
              <div className="flex h-28 items-end gap-1.5 border-b border-line2">
                {o.activity.map((a: any) => (
                  <div key={a.t} className="flex flex-1 flex-col items-center justify-end gap-1">
                    <span className="num text-[10px] text-muted">{a.n}</span>
                    <div className="w-full bg-accent" style={{ height: `${(a.n / max) * 80}%`, minHeight: 3 }} />
                  </div>
                ))}
              </div>
              <div className="mt-1 flex gap-1.5">{o.activity.map((a: any) => <span key={a.t} className="num flex-1 text-center text-[9px] text-faint">{a.t}</span>)}</div>
                          </div>
          )}
        </Section>
      </div>
    </div>
  );
}

function Jobs() {
  const { t, lang } = useApp();
  const [status, setStatus] = useState("");
  const { data, reload } = usePoll<any[]>(() => api("/api/admin/jobs" + (status ? `?status=${status}` : "")), 3000, [status]);
  const [err, setErr] = useState<string | null>(null);
  async function resolve(id: number, action: string) {
    setErr(null);
    try { await api(`/api/admin/jobs/${id}/resolve?action=${action}`, { method: "POST", body: {} }); reload(); } catch (e: any) { setErr(e.message); }
  }
  return (
    <div>
      <div className="num mb-4 flex flex-wrap gap-x-5 gap-y-1 text-[11px] uppercase tracking-[0.1em]">
        {["", "paid", "verifying", "paid_out", "refunded", "settlement_error"].map((s) => (
          <button key={s} onClick={() => setStatus(s)} className={`pb-0.5 transition ${status === s ? "border-b border-accent text-accent" : "text-faint hover:text-fg"}`}>{s ? t("status_" + s) : t("all")}</button>
        ))}
      </div>
      <ErrorBox error={err} />
      {!data ? <Skeleton lines={4} /> : data.length === 0 ? <Empty>{t("feed_empty")}</Empty> : data.map((j) => (
        <div key={j.id} className="grid items-start gap-x-4 gap-y-1 border-b border-line py-3.5 md:grid-cols-[6rem_minmax(0,1fr)_9rem_7rem_11rem_auto]">
          <span><Link className="num link text-sm" href={`/jobs/${j.id}`}>#{j.id}</Link><div className="num text-[11px] text-faint">{fmtDate(j.created, lang)}</div></span>
          <span className="min-w-0"><span className="display text-xl">{j.listing_title}</span><div className="text-xs text-muted">{j.buyer_name}</div></span>
          <span><StatusBadge status={j.status} />{j.checks.filter((c: any) => !c.ok).map((c: any) => <div key={c.name} className="text-[11px] text-bad">✗ {t("check_" + c.name)}</div>)}</span>
          <span className="num text-sm md:text-right">{fmtKas(j.price_kas)} KAS</span>
          <TxLink tx={j.payout_tx || j.refund_tx || j.pay_tx} />
          <span className="flex gap-2 md:justify-end">
            {["paid", "verifying", "settlement_error"].includes(j.status) && (<><button className="btn-line !px-2 !py-1 !text-xs" onClick={() => resolve(j.id, "pay")}>{t("force_pay")}</button><button className="btn-bad !px-2 !py-1 !text-xs" onClick={() => resolve(j.id, "refund")}>{t("force_refund")}</button></>)}
          </span>
        </div>
      ))}
    </div>
  );
}

function Listings() {
  const { t } = useApp();
  const { data, reload } = usePoll<any[]>(() => api("/api/listings?status=all&sort=newest"), 4000, []);
  const [err, setErr] = useState<string | null>(null);
  async function close(id: number) {
    setErr(null);
    try { await api(`/api/admin/listings/${id}/suspend`, { method: "POST", body: {} }); reload(); } catch (e: any) { setErr(e.message); }
  }
  if (!data) return <Skeleton lines={4} />;
  return (
    <div><ErrorBox error={err} />
      {data.map((l) => (
        <div key={l.id} className="grid items-center gap-4 border-b border-line py-3 md:grid-cols-[minmax(0,1fr)_8rem_6rem_auto]">
          <div><Link className="display text-xl hover:text-accent" href={`/listing/${l.id}`}>{l.title}</Link><div className="num text-xs text-muted">{l.seller.name} · {fmtKas(l.price_kas)} KAS</div></div>
          <StatusBadge status={l.status} />
          <span className="num text-xs text-muted">✓ {l.jobs_ok} · ✗ {l.jobs_fail}</span>
          <span className="md:text-right">{l.status === "active" && <button className="btn-bad" onClick={() => close(l.id)}>{t("close_listing")}</button>}</span>
        </div>
      ))}
    </div>
  );
}

function Users() {
  const { t, user: me } = useApp();
  const { data, reload } = usePoll<any[]>(() => api("/api/admin/users"), 5000, []);
  async function toggle(u: any) { await api(`/api/admin/users/${u.id}/suspend?suspended=${!u.suspended}`, { method: "POST", body: {} }); reload(); }
  if (!data) return <Skeleton lines={4} />;
  return (
    <div>
      {data.map((u) => (
        <div key={u.id} className="grid items-center gap-x-4 gap-y-1 border-b border-line py-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_5rem_9rem_auto]">
          <span className="font-medium">{u.name} {u.demo && <span className="eyebrow ml-1">{t("demo_agent")}</span>}</span>
          <span className="num text-xs text-muted">{u.email}{u.google && " · google"}</span>
          <span className="eyebrow">{u.role}</span>
          <span className="num text-xs text-muted">{u.jobs_bought} {t("purchases_short")} · {u.listings} {t("listings_short")}</span>
          <span className="md:text-right">{u.id !== me?.id && <button className={u.suspended ? "btn-line" : "btn-bad"} onClick={() => toggle(u)}>{u.suspended ? t("restore") : t("suspend")}</button>}</span>
        </div>
      ))}
    </div>
  );
}

function Reviews() {
  const { t } = useApp();
  const { data, reload } = usePoll<any[]>(() => api("/api/admin/reviews"), 5000, []);
  async function del(id: number) { await api(`/api/admin/reviews/${id}/delete`, { method: "POST", body: {} }); reload(); }
  if (!data) return <Skeleton lines={3} />;
  if (data.length === 0) return <Empty>{t("no_reviews")}</Empty>;
  return (
    <div>
      {data.map((r) => (
        <div key={r.id} className={`flex items-start justify-between gap-4 border-b border-line py-4 ${r.flagged ? "border-l-2 !border-l-warn pl-4" : ""}`}>
          <div><div className="text-sm"><span className="display text-xl">{r.listing_title}</span> <span className="num ml-2 text-warn">{"★".repeat(r.rating)}</span>{r.flagged ? <span className="eyebrow ml-3 !text-warn">{t("reported")}</span> : null}</div><p className="mt-1 text-sm text-muted">{r.comment || "-"}</p></div>
          <button className="btn-bad" onClick={() => del(r.id)}>{t("delete")}</button>
        </div>
      ))}
    </div>
  );
}

function Settings() {
  const { t } = useApp();
  const { data } = usePoll<any>(() => api("/api/admin/settings"), 60000, []);
  const [v, setV] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  async function save() {
    setErr(null); setMsg(null);
    try {
      await api("/api/admin/settings", { body: { min_bond_kas: Number(v.bond ?? data.min_bond_kas), min_price_kas: Number(v.price ?? data.min_price_kas), delivery_timeout_min: Number(v.timeout ?? data.delivery_timeout_min) } });
      setMsg(t("saved"));
    } catch (e: any) { setErr(e.message); }
  }
  if (!data) return <Skeleton lines={3} />;
  return (
    <div className="max-w-md space-y-7">
      <div><label className="label" htmlFor="b">{t("min_bond")} (KAS)</label><input id="b" className="field num" type="number" step="0.1" value={v.bond ?? data.min_bond_kas} onChange={(e) => setV({ ...v, bond: e.target.value })} /></div>
      <div><label className="label" htmlFor="p">{t("min_price")} (KAS)</label><input id="p" className="field num" type="number" step="0.1" value={v.price ?? data.min_price_kas} onChange={(e) => setV({ ...v, price: e.target.value })} /><p className="mt-1 text-xs text-faint">{t("min_price_hint")}</p></div>
      <div><label className="label" htmlFor="to">{t("delivery_timeout")}</label><input id="to" className="field num" type="number" step="0.1" min="0.1" value={v.timeout ?? data.delivery_timeout_min} onChange={(e) => setV({ ...v, timeout: e.target.value })} /><p className="mt-1 text-xs text-faint">{t("delivery_timeout_hint")}</p></div>
      <ErrorBox error={err} />{msg && <p className="border-l-2 border-accent pl-3 text-sm text-accent">{msg}</p>}
      <button className="btn" onClick={save}>{t("save")}</button>
    </div>
  );
}

function Audit() {
  const { t, lang } = useApp();
  const { data } = usePoll<any[]>(() => api("/api/admin/audit"), 5000, []);
  if (!data) return <Skeleton lines={3} />;
  if (data.length === 0) return <Empty>{t("audit_empty")}</Empty>;
  return (
    <div>
      {data.map((a) => (
        <div key={a.id} className="grid gap-1 border-b border-line py-3 text-sm sm:grid-cols-[1fr_auto]">
          <span><span className="num text-accent">{a.action}</span> <span className="text-muted">· {a.target}</span></span>
          <span className="num text-xs text-faint">{a.admin_email} · {fmtDate(a.time, lang)}</span>
        </div>
      ))}
    </div>
  );
}

function Demo() {
  const { t } = useApp();
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function run(scn: string) {
    setBusy(true); setErr(null); setMsg(null);
    try { const j = await api(`/api/admin/demo/run?scenario=${scn}`, { method: "POST", body: {} }); setMsg(`${t("job")} #${j.id}`); }
    catch (e: any) { setErr(e.message); }
    setBusy(false);
  }
  async function reset() {
    if (!confirm(t("reset_confirm"))) return;
    setBusy(true); setErr(null);
    try { await api("/api/admin/demo/reset", { method: "POST", body: {} }); setMsg(t("reset_done")); } catch (e: any) { setErr(e.message); }
    setBusy(false);
  }
  const traffic = usePoll<any>(() => api("/api/admin/demo/traffic"), 4000, []);
  async function setTraffic(on: boolean) {
    setErr(null);
    try { await api(`/api/admin/demo/traffic?on=${on}`, { method: "POST", body: {} }); traffic.reload(); } catch (e: any) { setErr(e.message); }
  }
  return (
    <div>
      <div className="mb-2 grid items-center gap-x-6 gap-y-2 border-y border-line py-5 md:grid-cols-[14rem_1fr_auto]">
        <h3 className="display text-2xl">{t("demo_traffic_title")}</h3>
        <p className="text-sm text-muted">{traffic.data && !traffic.data.available ? t("traffic_unavailable") : t("demo_traffic_text")}</p>
        <button className={traffic.data?.on ? "btn-line" : "btn"} disabled={!traffic.data?.available} onClick={() => setTraffic(!traffic.data?.on)}>{traffic.data?.on ? t("traffic_off") : t("traffic_on")}</button>
      </div>
      {[["honest", "demo_honest"], ["cheat", "demo_cheat"], ["tamper", "demo_tamper"]].map(([scn, key], i) => (
        <div key={scn} className="grid items-center gap-x-6 gap-y-2 border-b border-line py-5 md:grid-cols-[2rem_14rem_1fr_auto]">
          <span className="num text-sm text-accent">{String(i + 1).padStart(2, "0")}</span>
          <h3 className="display text-2xl">{t(key)}</h3>
          <p className="text-sm text-muted">{t(key + "_text")}</p>
          <button className="btn" disabled={busy} onClick={() => run(scn)}>{t("run_scenario")}</button>
        </div>
      ))}
      <div className="mt-8 space-y-4">
        <ErrorBox error={err} />
        {msg && <p className="border-l-2 border-accent pl-3 text-sm text-accent">{msg} · <Link className="link" href="/feed">{t("nav_feed")}</Link></p>}
        <button className="btn-bad" disabled={busy} onClick={reset}>{t("reset_demo")}</button>
      </div>
    </div>
  );
}
