"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api";
import { dict, Lang } from "./dict";

export type User = { id: number; email: string; name: string; role: string; address: string; google: boolean };
export type AppConfig = {
  google_client_id: string | null; mock: boolean; network: string; explorer_tx_url: string | null;
  min_bond_kas: number; min_price_kas: number; delivery_timeout_min: number; categories: string[]; ai: boolean; demo_target_url: string | null;
};

type Ctx = {
  lang: Lang; setLang: (l: Lang) => void;
  t: (key: string, vars?: Record<string, string | number>) => string;
  theme: "dark" | "light"; toggleTheme: () => void;
  user: User | null; loading: boolean; cfg: AppConfig | null;
  signIn: (token: string, user: User) => void; signOut: () => void;
};
const C = createContext<Ctx>(null as unknown as Ctx);
export const useApp = () => useContext(C);

export default function Providers({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [cfg, setCfg] = useState<AppConfig | null>(null);

  useEffect(() => {
    const l = localStorage.getItem("am_lang");
    if (l === "fr" || l === "en") setLangState(l);
    else if (navigator.language.startsWith("fr")) setLangState("fr");
    const th = localStorage.getItem("am_theme");
    if (th === "light" || th === "dark") setTheme(th);
    api<AppConfig>("/api/config").then(setCfg).catch(() => {});
    if (getToken()) api<User>("/api/me").then(setUser).catch(() => setToken(null)).finally(() => setLoading(false));
    else setLoading(false);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.lang = lang;
  }, [theme, lang]);

  const setLang = (l: Lang) => { setLangState(l); localStorage.setItem("am_lang", l); };
  const toggleTheme = () => setTheme((p) => { const n = p === "dark" ? "light" : "dark"; localStorage.setItem("am_theme", n); return n; });
  const t = useCallback((key: string, vars?: Record<string, string | number>) => {
    let s = dict[lang][key] ?? dict.en[key] ?? key;
    if (vars) for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, String(v));
    return s;
  }, [lang]);
  const signIn = (token: string, u: User) => { setToken(token); setUser(u); };
  const signOut = () => { setToken(null); setUser(null); };

  return <C.Provider value={{ lang, setLang, t, theme, toggleTheme, user, loading, cfg, signIn, signOut }}>{children}</C.Provider>;
}
