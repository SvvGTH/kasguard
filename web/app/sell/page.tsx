"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, fmtDate, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { Empty, ErrorBox, Gate, PageHead, RecordBar, Section, Skeleton, Spinner, StatusBadge, TxLink, mmss, useCountdown, usePoll, wrap } from "@/components/ui";

export default function Sell() {
  return <Gate><Inner /></Gate>;
}

const TESTS_BY_CATEGORY: Record<string, string[]> = {
  "Web headers": ["http-headers"], "Cookies & sessions": ["cookie-flags"], "Information exposure": ["server-banner"],
  "Full audit": ["http-headers", "cookie-flags", "server-banner"],
};

function Inner() {
  const { t, cfg, lang } = useApp();
  const mine = usePoll<any[]>(() => api("/api/my/listings"), 5000, []);
  const received = usePoll<any[]>(() => api("/api/jobs?role=seller"), 3000, []);
  const [form, setForm] = useState({ title: "", description: "", category: "Web headers", price_kas: "0.4", agent_url: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState(false);

  async function create(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(null); setOk(false);
    try {
      await api("/api/listings", { body: { title: form.title, description: form.description, category: form.category, price_kas: Number(form.price_kas), agent_url: form.agent_url.trim() || null } });
      setOk(true); setForm({ ...form, title: "", description: "" }); mine.reload();
    } catch (e: any) { setError(e.message); }
    setBusy(false);
  }
  async function withdraw(id: number) {
    try { await api(`/api/listings/${id}`, { method: "DELETE" }); mine.reload(); } catch (e: any) { alert(e.message); }
  }
  const auto = new Map((mine.data || []).map((l) => [l.id, l.automatic]));

  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_sell")} title={t("sell_title")} />
      <div className="grid gap-14 md:grid-cols-12">
        <form onSubmit={create} className="space-y-8 md:col-span-5">
          <Section title={`01 · ${t("new_listing")}`}>
            <div className="space-y-6">
              <div><label className="label" htmlFor="t">{t("title")}</label><input id="t" className="field" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
              <div><label className="label" htmlFor="d">{t("description")}</label><textarea id="d" className="area min-h-24" required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
              <div className="grid grid-cols-2 gap-6">
                <div><label className="label" htmlFor="c">{t("category")}</label><select id="c" className="field" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{(cfg?.categories || ["Web headers"]).map((c) => <option key={c} value={c}>{c}</option>)}</select></div>
                <div><label className="label" htmlFor="pr">{t("price")} (KAS)</label><input id="pr" className="field num" type="number" step="0.1" min={cfg?.min_price_kas ?? 0.2} required value={form.price_kas} onChange={(e) => setForm({ ...form, price_kas: e.target.value })} /></div>
              </div>
            </div>
          </Section>

          <Section title={`02 · ${t("tests_included")}`}>
            <ul className="space-y-2">
              {(TESTS_BY_CATEGORY[form.category] || []).map((id) => <li key={id} className="grid grid-cols-[1.2rem_1fr] text-sm"><span className="text-accent">✓</span><span>{t("test_" + id)}</span></li>)}
            </ul>
          </Section>

          <Section title={`03 · ${t("agent_url_title")}`}>
            <label className="label" htmlFor="u">{t("agent_url")}</label>
            <input id="u" className="field num text-sm" placeholder="http://127.0.0.1:9001/work" value={form.agent_url} onChange={(e) => setForm({ ...form, agent_url: e.target.value })} />
            <p className="mt-2 text-xs text-faint">{form.agent_url ? t("agent_url_auto") : t("agent_url_manual", { min: cfg?.delivery_timeout_min ?? 5 })}</p>
          </Section>

          <p className="border-l-2 border-line2 pl-3 text-xs text-muted">{t("bond_notice", { kas: cfg?.min_bond_kas ?? 0.5, min: cfg?.min_price_kas ?? 0.2 })}</p>
          <ErrorBox error={error} />
          {ok && <p className="border-l-2 border-accent pl-3 text-sm text-accent">{t("listing_created")}</p>}
          <button className="btn w-full" disabled={busy}>{busy ? <Spinner /> : t("publish_listing")}</button>
        </form>

        <div className="space-y-12 md:col-span-7">
          <Section title={t("my_listings")}>
            {!mine.data ? <Skeleton lines={3} /> : mine.data.length === 0 ? <Empty>{t("no_my_listings")}</Empty> : mine.data.map((l) => (
              <div key={l.id} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 border-b border-line py-3">
                <div className="min-w-0"><Link className="display text-xl hover:text-accent" href={`/listing/${l.id}`}>{l.title}</Link><div className="num text-xs text-muted">{fmtKas(l.price_kas)} KAS · {t("bond_locked")} {fmtKas(l.bond_kas)}{l.automatic && <> · <span className="text-accent">{t("auto_agent")}</span></>}</div></div>
                <div className="flex items-center gap-4"><StatusBadge status={l.status} /><RecordBar ok={l.jobs_ok} fail={l.jobs_fail} />{l.status === "active" && <button className="btn-line !py-1 !text-xs" onClick={() => withdraw(l.id)}>{t("withdraw")}</button>}</div>
              </div>
            ))}
          </Section>

          <Section title={t("jobs_received")}>
            {!received.data ? <Skeleton lines={3} /> : received.data.length === 0 ? <Empty>{t("no_jobs_received")}</Empty> : received.data.map((j) => (
              <div key={j.id} className="border-b border-line py-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div><span className="num text-sm text-muted">#{j.id}</span> <span className="display text-xl">{j.listing_title}</span> <span className="text-xs text-muted">· {j.buyer_name} · {fmtDate(j.created, lang)}</span></div>
                  <StatusBadge status={j.status} />
                </div>
                <div className="num mt-1 break-all text-xs text-muted">{j.target} · {fmtKas(j.price_kas)} KAS · <TxLink tx={j.payout_tx || j.refund_tx || j.pay_tx} /></div>
                {j.status === "paid" && !auto.get(j.listing_id) && <ReportForm job={j} onDone={() => received.reload()} />}
                {j.status === "paid" && auto.get(j.listing_id) && <p className="mt-2 text-xs text-muted">{t("auto_working")}</p>}
              </div>
            ))}
          </Section>

          <ReviewsReceived listings={mine.data || []} />
        </div>
      </div>
    </div>
  );
}

/** A publisher without an agent URL submits the report by hand. The platform anchors its hash, then verifies it. */
function ReportForm({ job, onDone }: { job: any; onDone: () => void }) {
  const { t } = useApp();
  const left = useCountdown(job.deadline, true);
  const [text, setText] = useState(JSON.stringify({
    agent: job.listing_title, target: job.target, test: (job.tests || []).join(","), scope_digest: job.scope_digest, findings: [], summary: "",
  }, null, 2));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { setError(null); }, [text]);
  async function send() {
    setBusy(true); setError(null);
    try { await api(`/api/jobs/${job.id}/deliver`, { body: { report: JSON.parse(text) } }); onDone(); }
    catch (e: any) { setError(e instanceof SyntaxError ? "The report is not valid JSON." : e.message); }
    setBusy(false);
  }
  return (
    <div className="mt-4 space-y-3 border-l-2 border-warn pl-4">
      <div className="flex items-baseline justify-between"><label className="label" htmlFor={`r${job.id}`}>{t("result_json")}</label>{left != null && <span className="num text-xs text-warn">{left > 0 ? t("deadline_in", { t: mmss(left) }) : t("deadline_passed")}</span>}</div>
      <p className="num break-all text-[11px] text-muted">{t("scope_to_respect")}: {job.target} · {(job.tests || []).join(", ")} · {job.scope_digest?.slice(0, 16)}…</p>
      <textarea id={`r${job.id}`} className="area num min-h-44 text-xs" value={text} onChange={(e) => setText(e.target.value)} />
      <ErrorBox error={error} />
      <button className="btn" onClick={send} disabled={busy}>{busy ? <Spinner /> : t("deliver")}</button>
    </div>
  );
}

function ReviewsReceived({ listings }: { listings: any[] }) {
  const { t } = useApp();
  const [items, setItems] = useState<any[]>([]);
  const [reply, setReply] = useState<Record<number, string>>({});
  const key = listings.map((l) => l.id).join(",");
  async function load() {
    const all: any[] = [];
    for (const l of listings) {
      try { const d = await api(`/api/listings/${l.id}`); d.review_list.forEach((r: any) => all.push({ ...r, listing_title: l.title })); } catch {}
    }
    setItems(all);
  }
  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [key]);
  async function send(id: number) { await api(`/api/reviews/${id}/reply`, { body: { reply: reply[id] || "" } }); load(); }
  return (
    <Section title={t("reviews_received")}>
      {items.length === 0 && <Empty>{t("no_reviews")}</Empty>}
      {items.map((r) => (
        <div key={r.id} className="border-b border-line py-4">
          <div className="flex items-baseline gap-3"><span className="num text-warn">{"★".repeat(r.rating)}</span><span className="text-sm font-medium">{r.buyer_name}</span><span className="text-xs text-muted">· {r.listing_title}</span></div>
          <p className="mt-1 text-sm">{r.comment}</p>
          {r.reply ? <p className="mt-2 border-l-2 border-accent pl-3 text-sm"><span className="eyebrow !text-accent">{t("seller_reply")} </span>{r.reply}</p> : !r.is_sample && (
            <div className="mt-3 flex items-end gap-3">
              <input className="field text-sm" placeholder={t("reply_placeholder")} aria-label={t("reply")} value={reply[r.id] || ""} onChange={(e) => setReply({ ...reply, [r.id]: e.target.value })} />
              <button className="btn-line !py-1.5" onClick={() => send(r.id)} disabled={!reply[r.id]}>{t("reply")}</button>
            </div>
          )}
        </div>
      ))}
    </Section>
  );
}
