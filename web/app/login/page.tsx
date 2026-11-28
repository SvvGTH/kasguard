"use client";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { ErrorBox, Spinner, wrap } from "@/components/ui";

declare global { interface Window { google?: any } }

export default function Login() {
  const { t, cfg, signIn, user, lang } = useApp();
  const router = useRouter();
  const [mode, setMode] = useState<"in" | "up">("in");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const gbtn = useRef<HTMLDivElement>(null);

  useEffect(() => { if (user) router.replace("/"); }, [user, router]);

  useEffect(() => {
    if (!cfg?.google_client_id) return;
    const init = () => {
      window.google?.accounts.id.initialize({
        client_id: cfg.google_client_id,
        callback: async (resp: { credential: string }) => {
          setError(null);
          try { const r = await api("/api/auth/google", { body: { credential: resp.credential } }); signIn(r.token, r.user); }
          catch (e: any) { setError(e.message); }
        },
      });
      if (gbtn.current) window.google?.accounts.id.renderButton(gbtn.current, { theme: "outline", size: "large", width: 300, locale: lang, shape: "rectangular" });
    };
    if (window.google) { init(); return; }
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.onload = init;
    document.head.appendChild(s);
  }, [cfg, lang, signIn]);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(null);
    try { const r = await api(mode === "in" ? "/api/auth/login" : "/api/auth/register", { body: { email, password, name } }); signIn(r.token, r.user); }
    catch (e: any) { setError(e.message); }
    setBusy(false);
  }

  return (
    <div className={`${wrap} grid gap-14 py-16 md:grid-cols-12`}>
      <div className="md:col-span-6">
        <div className="eyebrow mb-4">{t("login_eyebrow")}</div>
        <h1 className="display text-5xl md:text-7xl">{mode === "in" ? t("login_title_in") : t("login_title_up")}</h1>
        <ul className="mt-10 max-w-md space-y-5 text-[15px]">
          {[1, 2, 3].map((n) => (
            <li key={n} className="grid grid-cols-[2rem_1fr] gap-3 border-t border-line pt-4">
              <span className="num text-sm text-accent">{String(n).padStart(2, "0")}</span>
              <span className="text-muted">{t("login_point" + n)}</span>
            </li>
          ))}
        </ul>
      </div>

      <div className="md:col-span-5 md:col-start-8">
        {cfg?.google_client_id ? (
          <div className="mb-6"><div ref={gbtn} /></div>
        ) : (
          <button className="btn-line mb-6 w-full" disabled title={t("google_missing")}>{t("google_continue")} · {t("google_missing")}</button>
        )}
        <div className="eyebrow mb-6 flex items-center gap-3"><span className="h-px flex-1 bg-line" />{t("or")}<span className="h-px flex-1 bg-line" /></div>

        <form onSubmit={submit} className="space-y-6">
          {mode === "up" && <div><label className="label" htmlFor="n">{t("name")}</label><input id="n" className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" /></div>}
          <div><label className="label" htmlFor="e">{t("email")}</label><input id="e" className="field" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" /></div>
          <div><label className="label" htmlFor="p">{t("password")}</label><input id="p" className="field" type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={mode === "in" ? "current-password" : "new-password"} /></div>
          <ErrorBox error={error} />
          <button className="btn w-full" disabled={busy}>{busy ? <Spinner /> : mode === "in" ? t("sign_in") : t("sign_up")}</button>
        </form>
        <button className="mt-5 text-sm text-muted transition hover:text-accent" onClick={() => { setMode(mode === "in" ? "up" : "in"); setError(null); }}>
          {mode === "in" ? t("no_account") : t("have_account")}
        </button>
        {cfg?.mock && <p className="mt-8 border-l-2 border-warn pl-3 text-xs text-warn">{t("mock_signup_note")}</p>}
      </div>
    </div>
  );
}
