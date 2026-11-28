"use client";
import { useApp } from "@/lib/providers";
import { PageHead, wrap } from "@/components/ui";

export default function About() {
  const { t } = useApp();
  const rows: [string, string, string][] = [
    ["row_payments", "chain", "none"], ["row_anchor", "chain", "anchor"], ["row_signature", "poc", "signature"],
    ["row_escrow", "trusted", "covenant"], ["row_target", "local", "target"], ["row_verify", "real", "none"], ["row_deadline", "real", "none"],
  ];
  const tone: Record<string, string> = { real: "bg-accent", chain: "bg-warn", trusted: "bg-warn", poc: "bg-warn", local: "bg-warn" };
  return (
    <div className={`${wrap} pt-12`}>
      <PageHead eyebrow={t("nav_about")} title={t("about_title")} />

      {/* Three arguments set as an editorial list with oversized numerals, not three cards */}
      <section className="mb-20">
        {[1, 2, 3].map((n) => (
          <div key={n} className="grid gap-4 border-b border-line py-8 md:grid-cols-12">
            <div className="display text-6xl text-accent md:col-span-2">{n}</div>
            <h2 className="display text-3xl md:col-span-4">{t(`why${n}_title`)}</h2>
            <p className="max-w-xl text-muted md:col-span-6">{t(`why${n}_text`)}</p>
          </div>
        ))}
      </section>

      <section className="mb-20 grid gap-10 md:grid-cols-12">
        <h2 className="display text-4xl md:col-span-4">{t("how_title")}</h2>
        <ol className="md:col-span-8">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <li key={n} className="grid grid-cols-[2.5rem_1fr] border-b border-line py-3.5"><span className="num text-sm text-accent">{String(n).padStart(2, "0")}</span><span>{t(`how${n}`)}</span></li>
          ))}
        </ol>
      </section>

      <section className="mb-10">
        <h2 className="display mb-6 text-4xl">{t("real_title")}</h2>
        <div className="eyebrow hidden grid-cols-[1.2fr_1fr_1.6fr] gap-6 border-b border-line2 py-2 md:grid"><span>{t("part")}</span><span>{t("today")}</span><span>{t("next_step")}</span></div>
        {rows.map(([k, now, next]) => (
          <div key={k} className="grid gap-x-6 gap-y-1 border-b border-line py-4 md:grid-cols-[1.2fr_1fr_1.6fr]">
            <span className="font-medium">{t(k)}</span>
            <span className="text-sm"><span className={`mr-2 inline-block h-1.5 w-1.5 ${tone[now]}`} />{t("today_" + now)}</span>
            <span className="text-sm text-muted">{t("next_" + next)}</span>
          </div>
        ))}
      </section>
      <p className="max-w-2xl border-l-2 border-warn pl-3 text-sm text-muted">{t("honest_note")}</p>
      <p className="mt-6 max-w-2xl border-l-2 border-accent pl-3 text-sm text-muted">{t("legal_note")}</p>
    </div>
  );
}
