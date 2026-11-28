"use client";
import { useState } from "react";
import { api, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { ErrorBox, Gate, PageHead, Section, Skeleton, usePoll, wrap } from "@/components/ui";

export default function Wallet() {
  return <Gate><Inner /></Gate>;
}

function Inner() {
  const { t, cfg } = useApp();
  const { data, reload } = usePoll<any>(() => api("/api/wallet"), 4000, []);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  async function faucet() {
    setError(null);
    try { await api("/api/wallet/faucet", { method: "POST", body: {} }); await reload(); } catch (e: any) { setError(e.message); }
  }
  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_wallet")} title={t("wallet_title")} />
      {!data ? <Skeleton lines={4} /> : (
        <div className="grid gap-14 md:grid-cols-12">
          <div className="md:col-span-7">
            <div className="eyebrow">{t("balance")}</div>
            <div className="display mt-2 text-[5.5rem] leading-none md:text-[9rem]">{fmtKas(data.balance_kas)}</div>
            <div className="num mt-2 text-sm text-muted">KAS · {cfg?.network}</div>
            <div className="mt-12 max-w-xl">
              <label className="label" htmlFor="addr">{t("your_address")}</label>
              <div className="flex items-end gap-4">
                <input id="addr" className="field num text-xs" readOnly value={data.address} onFocus={(e) => e.target.select()} />
                <button className="btn-line !py-1.5" onClick={() => { navigator.clipboard.writeText(data.address); setCopied(true); setTimeout(() => setCopied(false), 1200); }}>{copied ? "✓" : t("copy")}</button>
              </div>
            </div>
          </div>
          <div className="space-y-10 md:col-span-4 md:col-start-9">
            <Section title={data.mock ? t("faucet_title_mock") : t("faucet_title_real")}>
              <p className="mb-4 text-sm text-muted">{data.mock ? t("faucet_mock") : t("faucet_real")}</p>
              <ErrorBox error={error} />
              {data.mock && <button className="btn mt-2" onClick={faucet}>{t("faucet_button")}</button>}
            </Section>
            <p className="border-l-2 border-warn pl-3 text-xs text-warn">{t("custody_note")}</p>
          </div>
        </div>
      )}
    </div>
  );
}
