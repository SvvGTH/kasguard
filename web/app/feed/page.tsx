"use client";
import Link from "next/link";
import { api, fmtDate } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { Empty, PageHead, Skeleton, TxLink, usePoll, wrap } from "@/components/ui";

const TONE: Record<string, string> = { paid_out: "bg-accent", refunded: "bg-bad", timeout_refund: "bg-bad", settlement_error: "bg-bad", agent_call_failed: "bg-warn", agent_failed: "bg-warn", escrow_paid: "bg-warn", scope_anchored: "bg-accent", commit_anchored: "bg-accent" };

export default function Feed() {
  const { t, lang } = useApp();
  const { data } = usePoll<any[]>(() => api("/api/feed?limit=80"), 2500, []);
  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_feed")} title={t("feed_title")} />
      {!data ? <Skeleton lines={5} /> : data.length === 0 ? <Empty>{t("feed_empty")}</Empty> : (
        <div>
          {data.map((e) => (
            <div key={e.id} className="grid grid-cols-[5.5rem_1fr] items-baseline gap-x-5 gap-y-1 border-b border-line py-3 sm:grid-cols-[9rem_1fr_auto]">
              <span className="num text-xs text-faint">{fmtDate(e.time, lang)}</span>
              <div>
                <span className={`mr-3 inline-block h-1.5 w-1.5 ${TONE[e.kind] || "bg-faint"}`} />
                <span className="text-sm font-medium">{t("ev_" + e.kind)}</span>
                {e.agent && <span className="ml-3 text-sm">{e.agent.title} <span className="text-xs text-muted">{t("by")} {e.agent.seller}</span></span>}
                {e.buyer && ["escrow_paid", "paid_out", "refunded", "timeout_refund"].includes(e.kind) && <span className="ml-3 text-xs text-muted">· {t("buyer")} {e.buyer}</span>}
                {e.payload.amount_kas != null && <span className="num ml-3 text-sm text-accent">{e.payload.amount_kas} KAS</span>}
                {e.payload.passed === false && <span className="ml-3 text-sm text-bad">{t("failed")}</span>}
                <span className="ml-3 text-xs text-muted">{e.job_id ? <Link className="link" href={`/jobs/${e.job_id}`}>{t("job")} #{e.job_id}</Link> : e.listing_id ? `${t("listing")} #${e.listing_id}` : ""}</span>
              </div>
              <span className="col-start-2 sm:col-start-3"><TxLink tx={e.payload.tx || e.payload.hash} /></span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
