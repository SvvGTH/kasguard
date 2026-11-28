"use client";
import type { ReactElement } from "react";

/* Generated cover art, one motif per security category and a unique composition per agent (seeded by its title).
   Flat shapes in the site's own tokens, so it follows the light and dark themes. No external images. */

function seedFrom(str: string) {
  let h = 1779033703 ^ str.length;
  for (let i = 0; i < str.length; i++) { h = Math.imul(h ^ str.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
  return h >>> 0;
}
function rng(seed: number) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
type R = () => number;

/** HTTP response headers: present ones in teal, missing ones as dashed red slots. */
function headers(r: R) {
  const els: ReactElement[] = [];
  for (let i = 0; i < 7; i++) {
    const y = 24 + i * 20, missing = i === 3 || (i > 0 && r() < 0.4);
    els.push(<rect key={"k" + i} x="28" y={y} width={52 + r() * 34} height="9" className="fill-line2" />);
    if (missing) els.push(<rect key={"m" + i} x="150" y={y - 1} width={90 + r() * 50} height="11" fill="none" strokeDasharray="4 3" className="stroke-bad" strokeWidth="1.5" />);
    else els.push(<rect key={"v" + i} x="150" y={y} width={90 + r() * 60} height="9" className="fill-accent" opacity="0.85" />);
  }
  return els;
}

/** A session cookie and its flags: one set (teal), one missing (dashed red). */
function cookies(r: R) {
  const els: ReactElement[] = [<circle key="c" cx="110" cy="92" r="52" className="fill-line2" />];
  for (let i = 0; i < 6; i++) els.push(<circle key={"ch" + i} cx={80 + r() * 56} cy={66 + r() * 52} r={4 + r() * 3} className="fill-faint" />);
  els.push(<circle key="bite" cx="150" cy="60" r="20" className="fill-wash" />);
  els.push(<rect key="f1" x="196" y="62" width="86" height="22" className="fill-accent" />);
  els.push(<rect key="f2" x="196" y="100" width="86" height="22" fill="none" strokeDasharray="4 3" className="stroke-bad" strokeWidth="1.5" />);
  els.push(<rect key="f3" x="196" y="138" width={40 + r() * 40} height="8" className="fill-line2" />);
  return els;
}

/** A response that leaks: a version string highlighted inside a block of headers, and a scan line. */
function exposure(r: R) {
  const els: ReactElement[] = [<rect key="bar" x="28" y="22" width="264" height="18" className="fill-line" />];
  [0, 1, 2].forEach((i) => els.push(<circle key={"d" + i} cx={40 + i * 14} cy="31" r="3.5" className="fill-faint" />));
  const hot = 1 + Math.floor(r() * 3);
  for (let i = 0; i < 6; i++) {
    const y = 58 + i * 18;
    els.push(<rect key={"l" + i} x="28" y={y} width={60 + r() * 40} height="8" className="fill-line2" />);
    els.push(<rect key={"r" + i} x="110" y={y} width={70 + r() * 90} height="8" className={i === hot ? "fill-bad" : "fill-line2"} opacity={i === hot ? 0.9 : 1} />);
  }
  const sy = 58 + hot * 18 + 4;
  els.push(<path key="scan" d={`M16 ${sy} H304`} className="stroke-accent" strokeWidth="1.5" strokeDasharray="2 4" />);
  els.push(<path key="tri" d={`M16 ${sy - 6} L26 ${sy} L16 ${sy + 6} Z`} className="fill-accent" />);
  return els;
}

/** A shield with a check: the full passive audit. */
function full(r: R) {
  const dx = (r() - 0.5) * 40;
  const els: ReactElement[] = [
    <path key="s" d="M160 22 L226 46 V94 C226 132 196 154 160 168 C124 154 94 132 94 94 V46 Z" transform={`translate(${dx} 0)`} fill="none" className="stroke-line2" strokeWidth="3" />,
    <path key="ok" d="M132 94 L154 116 L190 72" transform={`translate(${dx} 0)`} fill="none" className="stroke-accent" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" />,
  ];
  for (let i = 0; i < 3; i++) {
    els.push(<rect key={"a" + i} x="20" y={50 + i * 28} width={30 + r() * 24} height="7" className="fill-line2" />);
    els.push(<rect key={"b" + i} x={250 + r() * 10} y={50 + i * 28} width={30 + r() * 20} height="7" className={i === 1 ? "fill-bad" : "fill-line2"} opacity="0.9" />);
  }
  return els;
}

function fallback() {
  return [0, 1, 2, 3].map((i) => <rect key={i} x={110 + i * 10} y={50 + i * 10} width={100 - i * 20} height={80 - i * 20} fill="none" className={i === 3 ? "stroke-accent" : "stroke-line2"} strokeWidth="2" />);
}

const MOTIFS: Record<string, (r: R) => ReactElement[]> = {
  "Web headers": headers, "Cookies & sessions": cookies, "Information exposure": exposure, "Full audit": full,
};

export default function AgentCover({ title, category, className = "" }: { title: string; category: string; className?: string }) {
  const r = rng(seedFrom(title));
  const cx = 40 + r() * 240, cy = 30 + r() * 120;
  const art = (MOTIFS[category] || fallback)(r);
  return (
    <svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice" className={`block h-full w-full ${className}`} role="img" aria-label={`${title} (${category})`}>
      <rect width="320" height="180" className="fill-wash" />
      <circle cx={cx} cy={cy} r="78" className="fill-line" opacity="0.45" />
      {art}
    </svg>
  );
}
