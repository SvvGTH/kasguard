"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { api, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import Receipt from "@/components/Timeline";
import { ErrorBox, Gate, Section, Skeleton, Spinner, StarInput, StatusBadge, usePoll, wrap } from "@/components/ui";
import { fmtDate } from "@/lib/api";

export default function JobPage() {
  return <Gate><Inner /></Gate>;
}

function Inner() {
  const { id } = useParams<{ id: string }>();
  const { t, user, lang } = useApp();
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { data: j, error: loadErr, reload } = usePoll<any>(() => api(`/api/jobs/${id}`), 1500, [id],
    (d) => ["paid_out", "refunded", "settlement_error"].includes(d.status));

  async function sendReview() {
    setBusy(true); setError(null);
    try { await api(`/api/jobs/${id}/review`, { body: { rating, comment } }); await reload(); }
    catch (e: any) { setError(e.message); }
    setBusy(false);
  }

  if (loadErr && !j) return <div className={`${wrap} py-16`}><ErrorBox error={loadErr} /></div>;
  if (!j) return <div className={`${wrap} py-16`}><Skeleton lines={5} /></div>;
  const finished = j.status === "paid_out" || j.status === "refunded";
  const isBuyer = user?.id === j.buyer_id;
  const ft = (f: any) => { const v = t("finding_" + f.id); return v === "finding_" + f.id ? f.title : v; };
  const report = (() => { try { return JSON.parse(j.result_text); } catch { return null; } })();
  const pretty = (() => { try { return JSON.stringify(JSON.parse(j.result_text), null, 2); } catch { return j.result_text; } })();

  return (
    <div className={`${wrap} pt-10`}>
      <Link href="/jobs" className="eyebrow transition hover:text-accent">← {t("nav_purchases")}</Link>
      <header className="mt-6 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-6">
        <div>
          <div className="eyebrow mb-2">{t("job")} #{j.id}</div>
          <h1 className="display text-5xl md:text-6xl">{j.listing_title}</h1>
        </div>
        <StatusBadge status={j.status} />
      </header>

      <div className="mt-8 grid gap-12 md:grid-cols-12">
        <div className="md:col-span-7">
          {j.status === "refunded" && <p className="mb-6 border-l-2 border-bad pl-4 text-bad">{t("refund_banner", { total: fmtKas(j.price_kas + j.bond_kas) })}</p>}
          {j.status === "paid_out" && <p className="mb-6 border-l-2 border-accent pl-4 text-accent">{t("paid_banner")}</p>}
          <div className="eyebrow mb-1">{t("job_timeline")}</div>
          <Receipt job={j} />
          {!finished && j.status !== "settlement_error" && <p className="num mt-4 flex items-center gap-2 text-xs text-muted"><Spinner /> {t("job_live")}</p>}
        </div>

        <div className="space-y-10 md:col-span-5">
          <Section title={t("summary")}>
            <dl className="num space-y-2 text-sm">
              <div className="flex justify-between"><dt className="font-sans text-muted">{t("price")}</dt><dd>{fmtKas(j.price_kas)} KAS</dd></div>
              <div className="flex justify-between"><dt className="font-sans text-muted">{t("bond")}</dt><dd>{fmtKas(j.bond_kas)} KAS</dd></div>
              <div className="flex justify-between gap-4"><dt className="font-sans text-muted">{t("target")}</dt><dd className="break-all text-right">{j.target}</dd></div>
              <div className="flex justify-between gap-4"><dt className="font-sans text-muted">{t("tests")}</dt><dd className="text-right">{(j.tests || []).join(", ")}</dd></div>
              {j.scope && <div className="flex justify-between gap-4"><dt className="font-sans text-muted">{t("authorized_until")}</dt><dd>{fmtDate(j.scope.ends_at, lang)}</dd></div>}
              <div className="flex justify-between"><dt className="font-sans text-muted">{t("agent")}</dt><dd><Link className="link font-sans" href={`/listing/${j.listing_id}`}>{j.listing_title}</Link></dd></div>
            </dl>
          </Section>

          {report && (
            <Section title={t("findings_title")}>
              {report.findings?.length === 0 && <p className="text-sm text-muted">{t("no_findings")}</p>}
              {(report.findings || []).map((f: any) => (
                <div key={f.id} className="border-b border-line py-3">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="text-sm font-medium">{ft(f)}</span>
                    <span className={`num text-[11px] uppercase tracking-[0.1em] ${f.severity === "critical" || f.severity === "high" ? "text-bad" : f.severity === "medium" ? "text-warn" : "text-muted"}`}>{t("sev_" + f.severity)}</span>
                  </div>
                  <div className="num mt-0.5 break-all text-[11px] text-muted">{f.id} · {f.evidence?.header}: {f.evidence?.observed ?? t("evidence_absent")}</div>
                </div>
              ))}
              <details className="mt-4">
                <summary className="eyebrow cursor-pointer">{t("raw_report")}</summary>
                <pre className="num mt-2 max-h-72 overflow-auto border border-line bg-wash p-3 text-xs whitespace-pre-wrap break-all">{pretty}</pre>
                <p className="num mt-2 break-all text-[11px] text-faint">blake2b-256 {j.computed_hash}</p>
              </details>
            </Section>
          )}

          {finished && isBuyer && (
            <Section title={t("leave_review")}>
              {j.review ? (
                <div><p className="text-warn">{"★".repeat(j.review.rating)}<span className="text-line2">{"★".repeat(5 - j.review.rating)}</span></p><p className="mt-1">{j.review.comment}</p><p className="mt-3 text-xs text-muted">{t("review_thanks")}</p></div>
              ) : (
                <div className="space-y-4">
                  <StarInput value={rating} onChange={setRating} />
                  <textarea className="area min-h-24" placeholder={t("review_placeholder")} value={comment} onChange={(e) => setComment(e.target.value)} />
                  <ErrorBox error={error} />
                  <button className="btn" onClick={sendReview} disabled={busy}>{busy ? <Spinner /> : t("publish_review")}</button>
                  <p className="text-xs text-muted">{t("review_rule")}</p>
                </div>
              )}
            </Section>
          )}
        </div>
      </div>
    </div>
  );
}
