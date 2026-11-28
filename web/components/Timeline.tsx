"use client";
import { useApp } from "@/lib/providers";
import { fmtKas } from "@/lib/api";
import { mmss, TxLink, useCountdown } from "./ui";

/** The mission receipt: six numbered lines, each with its proof on the right. */
export default function Receipt({ job }: { job: any }) {
  const { t } = useApp();
  const finished = job.status === "paid_out" || job.status === "refunded";
  const waiting = job.status === "paid";
  const left = useCountdown(job.deadline, waiting);
  const timedOut = (job.checks || []).some((c: any) => c.name === "delivered_in_time" && !c.ok);
  const reported = !!job.commit_tx;

  type Line = { key: string; state: "done" | "live" | "wait" | "bad"; text?: React.ReactNode; proof?: React.ReactNode; extra?: React.ReactNode };
  const lines: Line[] = [
    { key: "bond", state: "done", text: t("step_bond_text", { kas: fmtKas(job.bond_kas) }), proof: <TxLink tx={job.bond_tx} /> },
    {
      key: "scope", state: "done", text: t("step_scope_text", { n: job.tests?.length ?? 0, target: job.target ?? "" }),
      extra: job.scope_digest ? <p className="num mt-1 break-all text-[11px] text-muted">blake2b-256 {job.scope_digest.slice(0, 24)}…</p> : undefined,
      proof: <TxLink tx={job.anchor_tx} />,
    },
    { key: "escrow", state: "done", text: t("step_escrow_text", { kas: fmtKas(job.price_kas) }), proof: <TxLink tx={job.pay_tx} /> },
    {
      key: "report", state: timedOut ? "bad" : reported ? "done" : "live",
      text: timedOut ? t("step_timeout_text") : reported ? t("step_report_text") : t("step_report_wait"),
      extra: reported ? <p className="num mt-1 break-all text-[11px] text-muted">blake2b-256 {job.claimed_hash?.slice(0, 24)}…</p>
        : waiting && left != null ? <p className="num mt-1 text-xs text-warn">{left > 0 ? t("deadline_in", { t: mmss(left) }) : t("deadline_passed")}</p> : undefined,
      proof: <TxLink tx={job.commit_tx} />,
    },
    {
      key: "verify", state: finished ? (job.status === "refunded" ? "bad" : "done") : job.status === "verifying" ? "live" : "wait",
      text: job.checks.length && !timedOut ? undefined : timedOut ? t("check_delivered_in_time") : t("step_verify_text"),
      extra: job.checks.length && !timedOut ? (
        <ul className="mt-1 space-y-1">
          {job.checks.map((c: any) => (
            <li key={c.name} className="flex items-baseline gap-2 text-sm">
              <span className={`num w-3 ${c.ok ? "text-accent" : "text-bad"}`}>{c.ok ? "✓" : "✗"}</span>
              <span>{t("check_" + c.name)} <span className="num text-xs text-muted">{c.detail}</span></span>
            </li>
          ))}
        </ul>
      ) : undefined,
    },
    {
      key: "outcome", state: job.status === "paid_out" ? "done" : job.status === "refunded" || job.status === "settlement_error" ? "bad" : "wait",
      text: job.status === "paid_out" ? t("step_paid_text", { kas: fmtKas(job.price_kas) })
        : job.status === "refunded" ? t("step_refund_text", { kas: fmtKas(job.price_kas), bond: fmtKas(job.bond_kas) })
        : job.status === "settlement_error" ? t("step_error_text") : t("step_outcome_wait"),
      proof: job.status === "paid_out" ? <TxLink tx={job.payout_tx} /> : job.status === "refunded" ? (
        <span className="flex flex-col items-end gap-1"><TxLink tx={job.refund_tx} label={t("refund")} /><TxLink tx={job.bond_refund_tx} label={t("bond")} /></span>
      ) : undefined,
    },
  ];
  const mark = { done: "text-accent", live: "text-warn", wait: "text-faint", bad: "text-bad" };

  return (
    <ol className="receipt py-2">
      {lines.map((l, i) => (
        <li key={l.key} className="grid grid-cols-[2rem_1fr] gap-x-3 border-b border-line py-4 last:border-0 sm:grid-cols-[2rem_1fr_auto]">
          <span className={`num pt-0.5 text-sm ${mark[l.state]} ${l.state === "live" ? "live-dot" : ""}`}>{String(i + 1).padStart(2, "0")}</span>
          <div>
            <h3 className="eyebrow !text-fg">{t("step_" + l.key)}</h3>
            {l.text && <p className={`mt-1 text-sm ${l.state === "bad" ? "text-bad" : l.state === "wait" ? "text-faint" : "text-muted"}`}>{l.text}</p>}
            {l.extra}
          </div>
          {l.proof && <div className="col-start-2 mt-2 sm:col-start-3 sm:mt-0 sm:text-right">{l.proof}</div>}
        </li>
      ))}
    </ol>
  );
}
