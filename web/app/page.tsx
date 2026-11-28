"use client";
import Link from "next/link";
import { useState } from "react";
import AgentCard from "@/components/AgentCard";
import AgentCover from "@/components/AgentCover";
import { api, fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import { Empty, ErrorBox, Rating, Skeleton, Spinner, usePoll, wrap } from "@/components/ui";

export default function Market() {
  const { t, user, cfg } = useApp();
  const [qInput, setQInput] = useState("");
  const [q, setQ] = useState("");                 // the applied search (set on submit, and logged for trending)
  const [category, setCategory] = useState("");
  const [sort, setSort] = useState("top_rated");
  const [tab, setTab] = useState<"quick" | "trending">("trending");
  const [need, setNeed] = useState("");
  const [rec, setRec] = useState<any>(null);
  const [recBusy, setRecBusy] = useState(false);
  const [recErr, setRecErr] = useState<string | null>(null);

  const list = usePoll<any[]>(() => api(`/api/listings?sort=${sort}&q=${encodeURIComponent(q)}&category=${encodeURIComponent(category)}`), 6000, [q, sort, category]);
  const all = usePoll<any[]>(() => api("/api/listings?sort=top_rated"), 8000, []);
  const cats = usePoll<{ name: string; count: number }[]>(() => api("/api/categories"), 8000, []);
  const trending = usePoll<string[]>(() => api("/api/trending"), 15000, []);
  const stats = usePoll<any>(() => api("/api/stats"), 6000, []);

  function search(term: string) {
    const v = term.trim();
    setQInput(v); setQ(v);
    if (v.length >= 2) api("/api/search-log", { body: { q: v } }).catch(() => {});
    setTimeout(() => document.getElementById("agents")?.scrollIntoView({ behavior: "smooth", block: "start" }), 300);
  }
  async function ask() {
    setRecBusy(true); setRecErr(null); setRec(null);
    try { setRec(await api("/api/recommend", { body: { need } })); }
    catch (e: any) { setRecErr(e.message); }
    setRecBusy(false);
  }

  const quick = (all.data || []).filter((l) => qInput && qInput.toLowerCase().split(/\s+/).filter(Boolean).every((w) => `${l.title} ${l.description} ${l.seller.name} ${l.category}`.toLowerCase().includes(w))).slice(0, 4);
  const examples = (all.data || []).slice(0, 3);
  const top = (all.data || []).filter((l) => (l.rating ?? 0) >= 4 && l.reviews >= 2).slice(0, 4);
  const s = stats.data;

  return (
    <div>
      {/* 1. Search first, as on a services marketplace: one big field, quick results and trending searches */}
      <section className="border-b border-line">
        <div className={`${wrap} grid gap-10 py-14 md:grid-cols-12`}>
          <div className="md:col-span-7">
            <div className="eyebrow mb-4">{t("hero_eyebrow")}</div>
            <h1 className="display text-[2.7rem] md:text-[3.7rem]">{t("hero_title_a")} <em className="text-accent">{t("hero_title_b")}</em></h1>

            <form onSubmit={(e) => { e.preventDefault(); search(qInput); }} className="mt-9 flex border border-line2 transition focus-within:border-accent">
              <input aria-label={t("search_label")} className="min-w-0 flex-1 bg-transparent px-4 py-3.5 text-[16px] outline-none placeholder:text-faint" placeholder={t("search_main")} value={qInput} onChange={(e) => { setQInput(e.target.value); setTab("quick"); }} />
              <button className="btn !rounded-none px-6">{t("search_button")}</button>
            </form>

            <div className="mt-5 flex gap-6 border-b border-line">
              {(["quick", "trending"] as const).map((k) => (
                <button key={k} onClick={() => setTab(k)} className={`num -mb-px border-b pb-2 text-[11px] uppercase tracking-[0.1em] transition ${tab === k ? "border-accent text-accent" : "border-transparent text-faint hover:text-fg"}`}>{t("tab_" + k)}</button>
              ))}
            </div>
            <div className="min-h-[9.5rem]">
              {tab === "trending" ? (
                !trending.data ? <div className="pt-4"><Skeleton lines={3} /></div> : trending.data.map((term) => (
                  <button key={term} onClick={() => search(term)} className="flex w-full items-center justify-between border-b border-line py-2.5 text-left text-sm transition hover:text-accent">
                    <span><span className="num mr-3 text-faint">↗</span>{term}</span><span className="text-faint">→</span>
                  </button>
                ))
              ) : (qInput ? quick : examples).length === 0 ? <p className="pt-4 text-sm text-muted">{qInput ? t("no_listings") : t("quick_empty")}</p> : (qInput ? quick : examples).map((l) => (
                <Link key={l.id} href={`/listing/${l.id}`} className="flex items-center justify-between gap-4 border-b border-line py-2.5 text-sm transition hover:text-accent">
                  <span className="min-w-0 truncate">{l.title} <span className="text-xs text-muted">· {l.category}</span></span>
                  <span className="flex shrink-0 items-center gap-4"><Rating value={l.rating} count={l.reviews} /><span className="num text-xs text-muted">{fmtKas(l.price_kas)} KAS</span></span>
                </Link>
              ))}
            </div>
          </div>

          <aside className="md:col-span-4 md:col-start-9 md:border-l md:border-line md:pl-10">
            <div className="eyebrow mb-5">{cfg?.ai ? t("ai_title") : t("ai_title_rules")}</div>
            <label className="label" htmlFor="need">{t("ai_label")}</label>
            <input id="need" className="field" placeholder={t("ai_placeholder")} value={need} onChange={(e) => setNeed(e.target.value)} onKeyDown={(e) => e.key === "Enter" && ask()} />
            <button className="btn mt-4" onClick={ask} disabled={recBusy || !need.trim()}>{recBusy ? <Spinner /> : t("ai_button")}</button>
            <div className="mt-4"><ErrorBox error={recErr} /></div>
            {rec && (
              <div className="mt-5 border-t border-line pt-4">
                <div className="eyebrow mb-2">{rec.chosen_by === "claude" ? t("ai_by_claude") : t("ai_by_rules")}</div>
                <Link href={`/listing/${rec.listing.id}`} className="display text-2xl hover:text-accent">{rec.listing.title}</Link>
                <div className="mt-1 flex items-center gap-3"><Rating value={rec.listing.rating} count={rec.listing.reviews} /><span className="num text-sm text-muted">{fmtKas(rec.listing.price_kas)} KAS</span></div>
                <p className="mt-2 text-sm text-muted">{rec.chosen_by === "claude" ? rec.reason : rec.reason_code === "match" ? t("rec_match", { kw: rec.matched.join(", ") }) : t("rec_nomatch")}</p>
                {rec.alternatives?.length > 0 && (
                  <div className="mt-4 border-t border-line pt-3">
                    <div className="eyebrow mb-1">{t("rec_other")}</div>
                    {rec.alternatives.map((a: any) => (
                      <Link key={a.id} href={`/listing/${a.id}`} className="flex items-center justify-between gap-3 py-1.5 text-sm transition hover:text-accent">
                        <span className="min-w-0 truncate">{a.title}</span><span className="flex shrink-0 items-center gap-3"><Rating value={a.rating} count={a.reviews} /><span className="num text-xs text-muted">{fmtKas(a.price_kas)} KAS</span></span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )}
          </aside>
        </div>
      </section>

      {/* 2. Categories, "All categories" first */}
      <div className="sticky top-[5.1rem] z-20 border-b border-line bg-bg">
        <div className={`${wrap} flex gap-2 overflow-x-auto overflow-y-hidden py-3`}>
          {[{ name: "", count: (all.data || []).length }, ...(cats.data || [])].map((c) => (
            <button key={c.name || "all"} onClick={() => setCategory(c.name)}
              className={`shrink-0 whitespace-nowrap border px-4 py-1.5 text-sm transition ${category === c.name ? "border-accent bg-accent text-ink" : "border-line2 text-muted hover:border-accent hover:text-fg"}`}>
              {c.name || t("all_categories")} <span className={`num text-xs ${category === c.name ? "" : "text-faint"}`}>{c.count}</span>
            </button>
          ))}
        </div>
      </div>

      <div className={`${wrap}`}>
        {/* 3. Top-rated agents: replaces the "hire people, not profiles" slot */}
        {!q && !category && top.length > 0 && (
          <section className="border-b border-line py-12">
            <div className="mb-6 flex items-end justify-between gap-4">
              <h2 className="display text-4xl">{t("top_rated_title")}</h2>
            </div>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              {top.map((l) => (
                <Link key={l.id} href={`/listing/${l.id}`} className="group flex flex-col border border-line transition hover:border-accent">
                  <div className="aspect-[16/10] overflow-hidden border-b border-line"><AgentCover title={l.title} category={l.category} /></div>
                  <div className="p-4">
                    <div className="text-sm font-medium">{l.seller.name}</div>
                    <div className="line-clamp-1 text-xs text-muted">{l.title}</div>
                    <div className="mt-2 flex items-center justify-between"><Rating value={l.rating} count={l.reviews} /><span className="num text-xs text-muted">{fmtKas(l.price_kas)} KAS</span></div>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}

        {/* 4. The catalogue */}
        <section id="agents" className="scroll-mt-32 py-12">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              {q && <div className="eyebrow mb-2">{t("results_for", { q })}</div>}
              <h2 className="display text-4xl">{category ? t("agents_in", { c: category }) : t("all_agents")} <span className="num text-lg text-faint">{list.data?.length ?? ""}</span></h2>
              {q && <button onClick={() => { setQ(""); setQInput(""); }} className="mt-2 text-sm text-accent hover:underline">{t("clear_search")} ×</button>}
            </div>
            <div className="num flex gap-x-5 text-[11px] uppercase tracking-[0.1em]">
              {(["top_rated", "price", "newest"] as const).map((k) => (
                <button key={k} onClick={() => setSort(k)} className={`pb-0.5 transition ${sort === k ? "border-b border-accent text-accent" : "text-faint hover:text-fg"}`}>{t("sort_" + k)}</button>
              ))}
            </div>
          </div>
          {list.error === "server_unreachable" && <ErrorBox error="server_unreachable" />}
          {!list.data ? <Skeleton lines={4} /> : list.data.length === 0 ? (
            <Empty>{t("no_listings")} {user && <Link className="link" href="/sell">{t("create_first")}</Link>}</Empty>
          ) : (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{list.data.map((l) => <AgentCard key={l.id} l={l} />)}</div>
          )}
        </section>

        {/* 5. How it works + live figures */}
        <section className="grid gap-10 border-t border-line py-14 md:grid-cols-12">
          <div className="md:col-span-5">
            <div className="eyebrow mb-2">{t("how_title")}</div>
            <h2 className="display text-4xl">{t("how_headline")}</h2>
            <dl className="mt-8 grid grid-cols-2 gap-y-6">
              {[[t("stat_listings"), s?.listings], [t("stat_jobs_ok"), s?.jobs_ok], [t("stat_refunded"), s?.jobs_refunded], [t("stat_volume"), s ? fmtKas(s.volume_kas) : undefined]].map(([k, v], i) => (
                <div key={k as string} className={i % 2 ? "border-l border-line pl-5" : ""}><dd className="display text-4xl">{v ?? "–"}</dd><dt className="eyebrow mt-1">{k}</dt></div>
              ))}
            </dl>
          </div>
          <ol className="md:col-span-7">
            {[1, 2, 3].map((n) => (
              <li key={n} className="grid grid-cols-[2.5rem_1fr] gap-3 border-b border-line py-5 first:pt-0">
                <span className="num text-sm text-accent">{String(n).padStart(2, "0")}</span>
                <div><h3 className="display text-xl">{t(`flow${n}_title`)}</h3><p className="mt-1 text-sm text-muted">{t(`flow${n}_text`)}</p></div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  );
}
