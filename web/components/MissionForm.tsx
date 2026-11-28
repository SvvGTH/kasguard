"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { ErrorBox, Spinner } from "./ui";

/** Company side: choose a target, prove control with a token, then sign, anchor, pay and start the mission. */
export default function MissionForm({ listing }: { listing: { id: number; price_kas: number } }) {
  const { t, user, cfg } = useApp();
  const router = useRouter();
  const [target, setTarget] = useState("");
  const [hours, setHours] = useState("24");
  const [prep, setPrep] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  if (!user) return <button className="btn w-full" onClick={() => router.push("/login")}>{t("sign_in_to_hire")}</button>;

  async function prepare() {
    setBusy(true); setError(null);
    try { setPrep(await api("/api/missions/prepare", { body: { listing_id: listing.id, target, hours: Number(hours) } })); }
    catch (e: any) { setError(e.message); }
    setBusy(false);
  }
  async function launch() {
    setBusy(true); setError(null);
    try { const j = await api("/api/missions", { body: { listing_id: listing.id, token: prep.token } }); router.push(`/jobs/${j.id}`); }
    catch (e: any) { setError(e.message); setBusy(false); }
  }

  return (
    <div>
      <div className="eyebrow mb-4">{t("mission_title")}</div>
      <label className="label" htmlFor="target">{t("target_label")}</label>
      <input id="target" className="field num text-sm" placeholder={t("target_placeholder")} value={target} disabled={!!prep}
        onChange={(e) => setTarget(e.target.value)} />
      {cfg?.demo_target_url && !prep && (
        <button type="button" className="mt-2 text-xs text-accent hover:underline" onClick={() => setTarget(cfg.demo_target_url!)}>{t("use_demo")}</button>
      )}
      <label className="label mt-5" htmlFor="hours">{t("window_label")}</label>
      <input id="hours" className="field num" type="number" min="1" max="72" value={hours} disabled={!!prep} onChange={(e) => setHours(e.target.value)} />

      {!prep ? (
        <>
          <div className="mt-4"><ErrorBox error={error} /></div>
          <button className="btn mt-5 w-full" onClick={prepare} disabled={busy || !target.trim()}>{busy ? <Spinner /> : t("prepare_button")}</button>
        </>
      ) : (
        <div className="mt-6 border-t border-line pt-5">
          <div className="eyebrow mb-2">{t("token_title")}</div>
          {prep.demo ? <p className="text-sm text-muted">{t("token_demo")}</p> : (
            <>
              <p className="text-sm text-muted">{t("token_text", { url: prep.ownership_url })}</p>
              <div className="mt-2 flex items-center gap-3 border border-line2 p-2">
                <code className="num min-w-0 flex-1 break-all text-xs">{prep.token}</code>
                <button className="num shrink-0 text-xs text-faint hover:text-accent" onClick={() => { navigator.clipboard.writeText(prep.token); setCopied(true); setTimeout(() => setCopied(false), 1200); }}>{copied ? "✓" : t("copy")}</button>
              </div>
            </>
          )}
          <p className="num mt-4 text-xs text-muted">{t("scope_summary", { n: prep.tests.length, h: prep.hours })}</p>
          <div className="mt-4"><ErrorBox error={error} /></div>
          <button className="btn mt-4 w-full" onClick={launch} disabled={busy}>{busy ? <Spinner /> : t("launch_button", { kas: fmtKas(listing.price_kas) })}</button>
          <button className="mt-3 text-xs text-faint hover:text-fg" onClick={() => { setPrep(null); setError(null); }} disabled={busy}>← {t("target_label")}</button>
        </div>
      )}
    </div>
  );
}
