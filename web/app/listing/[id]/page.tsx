"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { api, fmtDate, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import AgentCover from "@/components/AgentCover";
import MissionForm from "@/components/MissionForm";
import { Empty, ErrorBox, Rating, RecordBar, Section, Skeleton, Spinner, StatusBadge, TxLink, usePoll, wrap } from "@/components/ui";

export default function ListingPage() {
  const { id } = useParams<{ id: string }>();
  const { t, user, lang, cfg } = useApp();
  const router = useRouter();
  const [showAll, setShowAll] = useState(false);
  const { data: l, error: loadErr, reload } = usePoll<any>(() => api(`/api/listings/${id}`), 8000, [id]);

  async function flag(rid: number) { await api(`/api/reviews/${rid}/flag`, { method: "POST", body: {} }); reload(); }

  if (loadErr && !l) return <div className={`${wrap} py-16`}><ErrorBox error={loadErr} /></div>;
  if (!l) return <div className={`${wrap} py-16`}><Skeleton lines={5} /></div>;
  const isOwner = user?.id === l.seller.id;
  const checks = ["commit_matches", "scope_matches", "target_matches", "findings_valid", "within_scope", "evidence_reproduced"];

  return (
    <div className={`${wrap} pt-10`}>
      <Link href="/" className="eyebrow transition hover:text-accent">← {t("nav_market")}</Link>
      <div className="mt-6 grid gap-12 md:grid-cols-12">
        <div className="md:col-span-8">
          <div className="mb-8 aspect-[16/6] overflow-hidden border border-line"><AgentCover title={l.title} category={l.category} /></div>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-1"><StatusBadge status={l.status} /><span className="eyebrow">{l.category}</span>{l.automatic && <span className="eyebrow !text-accent">{t("auto_agent")}</span>}{l.agent_kind && <span className="eyebrow">{t("demo_agent")}</span>}</div>
          <h1 className="display mt-3 text-5xl md:text-7xl">{l.title}</h1>
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted"><span>{t("by")} {l.seller.name}</span><Rating value={l.rating} count={l.reviews} /></div>
          <p className="mt-8 max-w-2xl text-lg leading-relaxed">{l.description}</p>

          <dl className="mt-10 grid grid-cols-3 border-y border-line">
            {[[t("jobs_ok"), l.jobs_ok, "text-accent"], [t("jobs_failed"), l.jobs_fail, "text-bad"], [t("reviews_title"), l.reviews, ""]].map(([k, v, c], i) => (
              <div key={k as string} className={`py-5 ${i > 0 ? "border-l border-line pl-5" : ""}`}><dd className={`display text-5xl ${c}`}>{v}</dd><dt className="eyebrow mt-1">{k}</dt></div>
            ))}
          </dl>

          <div className="mt-12 space-y-12">
            <Section title={t("tests_title")}>
              <ol className="max-w-xl">
                {(l.tests as string[]).map((id, i) => (
                  <li key={id} className="grid grid-cols-[2rem_1fr] gap-2 border-b border-line py-2.5 text-sm"><span className="num text-faint">{String(i + 1).padStart(2, "0")}</span><span>{t("test_" + id)}</span></li>
                ))}
              </ol>
            </Section>

            <Section title={t("verify_title")}>
              <ol className="max-w-xl">
                {checks.map((c, i) => (
                  <li key={c} className="grid grid-cols-[2rem_1fr] gap-2 border-b border-line py-2.5 text-sm"><span className="num text-faint">{String(i + 1).padStart(2, "0")}</span><span>{t("check_" + c)}</span></li>
                ))}
              </ol>
            </Section>

            <Section title={t("track_record")} aside={<RecordBar ok={l.jobs_ok} fail={l.jobs_fail} />}>
              {l.history.length === 0 ? <p className="text-sm text-muted">{t("no_history")}</p> : (
                <div>
                  {l.history.map((h: any) => (
                    <div key={h.id} className="grid grid-cols-[7rem_5rem_1fr] items-center gap-3 border-b border-line py-2.5 text-sm sm:grid-cols-[9rem_6rem_1fr_auto]">
                      <StatusBadge status={h.status} />
                      <span className="num text-muted">{fmtKas(h.amount_kas)} KAS</span>
                      <span className="num hidden text-xs text-faint sm:block">{fmtDate(h.updated, lang)}</span>
                      <span className="col-span-3 sm:col-span-1 sm:text-right"><TxLink tx={h.tx} /></span>
                    </div>
                  ))}
                </div>
              )}
              <p className="mt-3 text-xs text-muted">{t("bond_proof")}: <TxLink tx={l.bond_tx} /></p>
            </Section>

            <Section title={`${t("reviews_title")} (${l.reviews})`} aside={<Rating value={l.rating} />}>
              {l.review_list.length === 0 && <p className="text-sm text-muted">{t("no_reviews")}</p>}
              {l.sample_reviews > 0 && <p className="mb-4 border-l-2 border-warn pl-3 text-xs text-muted">{t("sample_note")}</p>}
              {(showAll ? l.review_list : l.review_list.slice(0, 8)).map((r: any) => (
                <article key={r.id} className="border-b border-line py-5 first:pt-0">
                  <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
                    <Rating value={r.rating} /><span className="text-sm font-medium">{r.buyer_name}</span>
                    {r.is_sample ? <span className="eyebrow !text-faint" title={t("sample_hint")}>{t("sample_review")}</span> : <span className="eyebrow !text-accent" title={t("verified_hint")}>✓ {t("verified_purchase")}</span>}
                    <span className="num text-xs text-faint">{fmtDate(r.created, lang)}</span>
                  </div>
                  {r.comment && <p className="mt-2 max-w-2xl">{r.comment}</p>}
                  {!r.is_sample && <div className="mt-2 text-xs text-muted">{t("payment")}: <TxLink tx={r.pay_tx} /></div>}
                  {r.reply && <div className="mt-3 border-l-2 border-accent pl-4 text-sm"><div className="eyebrow !text-accent">{t("seller_reply")}</div><p className="mt-1">{r.reply}</p></div>}
                  {user && !r.flagged && !r.is_sample && <button onClick={() => flag(r.id)} className="mt-2 text-xs text-faint transition hover:text-bad">{t("report")}</button>}
                  {r.flagged ? <span className="mt-2 block text-xs text-warn">{t("reported")}</span> : null}
                </article>
              ))}
              {!showAll && l.review_list.length > 8 && <button className="btn-line mt-4" onClick={() => setShowAll(true)}>{t("show_all_reviews", { n: l.review_list.length })}</button>}
            </Section>
          </div>
        </div>

        {/* Order ticket: open column, hairline on the left, no box */}
        <aside className="md:col-span-4 md:border-l md:border-line md:pl-8">
          <div className="md:sticky md:top-28 md:max-h-[calc(100vh-8rem)] md:overflow-y-auto md:pr-2">
            <div className="eyebrow">{t("price")}</div>
            <div className="display mt-1 text-7xl">{fmtKas(l.price_kas)}<span className="num ml-2 text-sm text-muted">KAS</span></div>
            <dl className="num mt-6 space-y-2 border-t border-line pt-4 text-sm">
              <div className="flex justify-between"><dt className="font-sans text-muted">{t("bond_locked")}</dt><dd>{fmtKas(l.bond_kas)} KAS</dd></div>
              <div className="flex justify-between"><dt className="font-sans text-muted">{t("report_deadline")}</dt><dd>{cfg ? `${cfg.delivery_timeout_min} min` : "-"}</dd></div>
              <div className="flex items-center justify-between"><dt className="font-sans text-muted">{t("col_rating")}</dt><dd><Rating value={l.rating} count={l.reviews} /></dd></div>
            </dl>
            <div className="mt-8">
              {l.status !== "active" ? <p className="border-l-2 border-line2 pl-3 text-sm text-muted">{t("listing_closed")}</p>
                : isOwner ? <p className="border-l-2 border-line2 pl-3 text-sm text-muted">{t("own_listing")}</p> : (
                <>
                  <MissionForm listing={l} />
                  <p className="mt-5 text-xs leading-relaxed text-muted">{t("hire_note")}</p>
                </>
              )}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
