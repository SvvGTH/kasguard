"""
Recommendation without any AI key: match the buyer's words to the agents, then rank the relevant ones
by star rating, number of reviews, then price. Claude (optional) only re-picks among these candidates.
"""
import re

STOP = set("a an the and or for of to in on with my your me i we you need want looking find get some any please "
           "un une le la les des de du et ou pour sur avec mon ma mes je veux besoin cherche trouver un une svp".split())

# Words that point to a category (English and French)
CATEGORY_WORDS = {
    "Web headers": "headers header hsts csp clickjacking framing xframe referrer http web site website audit en-tetes en-têtes entetes",
    "Cookies & sessions": "cookie cookies session sessions httponly secure samesite login auth authentification",
    "Information exposure": "banner banniere bannière version exposure leak fingerprint server serveur info disclosure fuite information",
    "Full audit": "full complete complet audit overall passive security securite sécurité pentest report global rapport",
}


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[\w'-]+", text.lower()) if len(w) >= 2 and w not in STOP]


def rank(need: str, listings: list[dict]):
    """Return (ordered candidates, the rest, matched words, mode) where mode is 'match' or 'nomatch'."""
    toks = tokens(need)
    scored = []
    for l in listings:
        text = f"{l['title']} {l['description']} {l['category']}".lower()
        cat_words = set(CATEGORY_WORDS.get(l["category"], "").split())
        hits = [t for t in toks if t in text or any(t == c or (len(t) > 4 and t[:5] == c[:5]) for c in cat_words)]
        cat_bonus = 2 if any(t in cat_words for t in toks) else 0
        scored.append((len(set(hits)) + cat_bonus, l, hits))
    best = max((s for s, _, _ in scored), default=0)
    by_quality = lambda l: (-(l["rating"] or 0), -l["reviews"], l["price_kas"])
    if best == 0:
        return sorted(listings, key=by_quality), [], [], "nomatch"
    cut = max(1, best * 0.6)
    cand = [(s, l, h) for s, l, h in scored if s >= cut]
    rest = [l for s, l, _ in scored if s < cut]
    cand.sort(key=lambda x: by_quality(x[1]))
    matched = []
    for _, _, h in cand:
        for w in h:
            if w not in matched:
                matched.append(w)
    return [l for _, l, _ in cand], sorted(rest, key=by_quality), matched[:3], "match"
