"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { api, downloadCsv, fmtDate, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { Empty, Gate, PageHead, Skeleton, StatusBadge, TxLink, usePoll, wrap } from "@/components/ui";

export default function Purchases() {
  return <Gate><Inner /></Gate>;
}

const COLS = "md:grid-cols-[9rem_minmax(0,1fr)_9rem_8rem_12rem_5rem]";

function Inner() {
  const { t, lang } = useApp();
  const router = useRouter();
  const [status, setStatus] = useState("");
  const { data } = usePoll<any[]>(() => api("/api/jobs?role=buyer"), 4000, []);
  const rows = useMemo(() => (data || []).filter((j) => !status || j.status === status), [data, status]);
  const all = data || [];
  const spent = all.filter((j) => j.status === "paid_out").reduce((a, j) => a + j.price_kas, 0);
  const back = all.filter((j) => j.status === "refunded").reduce((a, j) => a + j.price_kas + j.bond_kas, 0);
  const count = (s: string) => all.filter((j) => !s || j.status === s).length;

  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_purchases")} title={t("purchases_title")}
        actions={<button className="btn-line" onClick={downloadCsv}>{t("export_csv")}</button>} />

      <dl className="mb-10 grid grid-cols-2 gap-y-6 sm:grid-cols-4">
        {[[t("total_spent"), fmtKas(spent) + " KAS"], [t("total_refunded"), fmtKas(back) + " KAS"], [t("jobs_ok"), count("paid_out")], [t("jobs_total"), count("")]].map(([k, v], i) => (
          <div key={k as string} className={i > 0 ? "sm:border-l sm:border-line sm:pl-5" : ""}><dd className="display text-4xl">{v}</dd><dt className="eyebrow mt-1">{k}</dt></div>
        ))}
      </dl>

      <div className="num mb-3 flex flex-wrap gap-x-5 gap-y-1 text-[11px] uppercase tracking-[0.1em]">
        {["", "paid", "paid_out", "refunded"].map((s) => (
          <button key={s} onClick={() => setStatus(s)} className={`pb-0.5 transition ${status === s ? "border-b border-accent text-accent" : "text-faint hover:text-fg"}`}>{s ? t("status_" + s) : t("all")} {count(s)}</button>
        ))}
      </div>

      <div className={`eyebrow hidden gap-4 border-b border-line2 px-3 py-2 md:grid ${COLS}`}>
        <span>{t("date")}</span><span>{t("agent")}</span><span>{t("status")}</span><span className="text-right">{t("amount")}</span><span>{t("transaction")}</span><span />
      </div>
      {!data ? <div className="py-8"><Skeleton lines={4} /></div> : rows.length === 0 ? (
        <Empty>{t("no_purchases")} <Link href="/" className="link">{t("browse_market")}</Link></Empty>
      ) : rows.map((j) => (
        <div key={j.id} onClick={() => router.push(`/jobs/${j.id}`)} className={`row-hover grid cursor-pointer items-center gap-x-4 gap-y-1 border-b border-line px-3 py-3.5 ${COLS}`}>
          <span className="num text-xs text-muted">{fmtDate(j.created, lang)}</span>
          <Link href={`/jobs/${j.id}`} className="display text-xl leading-tight">{j.listing_title}</Link>
          <StatusBadge status={j.status} />
          <span className="num md:text-right">{fmtKas(j.price_kas)} KAS</span>
          <span onClick={(e) => e.stopPropagation()}><TxLink tx={j.payout_tx || j.refund_tx || j.pay_tx} /></span>
          <span className="hidden text-right text-sm text-faint md:block">{t("details")} →</span>
        </div>
      ))}
    </div>
  );
}
