"use client";
import Link from "next/link";
import { fmtKas } from "@/lib/api";
import { useApp } from "@/lib/providers";
import AgentCover from "./AgentCover";
import { Rating, SellerAvatar } from "./ui";

/** Service card: generated cover art, seller, title, stars with the number of reviews, and the price. */
export default function AgentCard({ l }: { l: any }) {
  const { t } = useApp();
  return (
    <Link href={`/listing/${l.id}`} className="group flex flex-col border border-line transition hover:border-accent">
      <div className="relative aspect-[16/9] overflow-hidden border-b border-line">
        <AgentCover title={l.title} category={l.category} />
        <span className="eyebrow absolute left-3 top-3 bg-bg/85 px-1.5 py-0.5">{l.category}</span>
      </div>
      <div className="flex flex-1 flex-col p-4">
        <div className="flex items-center gap-2 text-xs text-muted">
          <SellerAvatar name={l.seller.name} />
          <span className="truncate">{l.seller.name}</span>
        </div>
        <h3 className="display mt-3 line-clamp-2 text-lg leading-snug transition group-hover:text-accent">{l.title}</h3>
        <div className="mt-2 flex items-center justify-between gap-2"><Rating value={l.rating} count={l.reviews} />{l.automatic && <span className="truncate text-[11px] text-accent">{t("auto_agent")}</span>}</div>
        <div className="mt-auto flex items-baseline justify-between pt-4">
          <span className="eyebrow">{t("from_price")}</span>
          <span className="num text-lg">{fmtKas(l.price_kas)} <span className="text-xs text-muted">KAS</span></span>
        </div>
      </div>
    </Link>
  );
}
