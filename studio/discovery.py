"""Offline recommendations shared by both language editions."""
import colorsys
import hashlib
from collections import Counter
from heapq import nlargest
from PIL import Image, ImageStat


def palette(path):
    with Image.open(path) as src:
        src.thumbnail((48, 48))
        counts = Counter()
        for r, g, b in src.convert("RGB").getdata():
            h, s, v = colorsys.rgb_to_hsv(r/255, g/255, b/255)
            key = 24 + min(3,int(v*4)) if s < .19 or v < .12 else int(h*12)%12 + 12*(v>.62)
            counts[key] += 1
        return [counts[k]/counts.total() for k in range(28)]


def recommendations(photos, root, weights, cache, brightness_cache, brightness):
    rows = []
    for p in photos:
        path = root / p["variants"][0]["path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in cache:
            cache[digest] = palette(path)
        if digest not in brightness_cache:
            with Image.open(path) as thumb:
                thumb.thumbnail((48, 48))
                brightness_cache[digest] = round(ImageStat.Stat(thumb.convert("L")).mean[0])
        brightness[p["id"]] = brightness_cache[digest]
        tags = set(p["tags"]) | {tag["en"].casefold() for tag in p["extraTags"]}
        rows.append((p, digest, cache[digest], (set(p["categories"]), set(p["moods"]), tags)))
    broad = {"sky","light","lights","blue","green","night","winter","clouds","water","orange","twilight"}
    result = {}
    for p, digest, hist, facets in rows:
        def candidates():
            seen = {digest}
            for q, other, color, axes in rows:
                if other in seen: continue
                seen.add(other)
                parts = [(weights[k],len(a & b)/len(a | b)) for k,a,b in zip(("subjects","moods","tags"),facets,axes) if a and b]
                parts.append((weights["color"], sum(min(x,y) for x,y in zip(hist,color))))
                if p.get("country") and q.get("country"):
                    place=float(p["country"]==q["country"])
                    if place and not (p.get("trip") and p["trip"]==q.get("trip")): place=.5
                    parts.append((weights["place"],place))
                score=sum(weight*value for weight,value in parts)/sum(weight for weight,_ in parts)
                common = facets[2] & axes[2]
                specific = common - broad
                # A similar palette or the category "nature" alone is too weak.
                if not specific and (not common or score < .49):
                    continue
                if "aurora" in facets[2] | axes[2] and not common & {"aurora","snow","stars","night-sky","starry-sky"}:
                    continue
                score += .08 * min(len(specific), 3)
                if common & {"aurora", "rainbow", "cenote", "neon", "pink-wall"}:
                    score += .18
                # An underwater animal can lead to coastal photographs through a shared sea tag.
                if "sea" in common and "underwater" in facets[2] | axes[2]:
                    score += .19
                if score >= .34:
                    yield score,q["id"]
        result[p["id"]]=[pid for score,pid in nlargest(36,candidates())]
    return result
