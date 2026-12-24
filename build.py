"""Builds index.html from template.html + art.js + content/*.json + plan.json.
Run: python3 build.py   (from this folder)"""
import json, pathlib, sys

here = pathlib.Path(__file__).parent
units = [json.loads((here / f"content/u{i}.json").read_text(encoding="utf-8")) for i in range(1, len(list((here / "content").glob("u*.json"))) + 1)]
extra = json.loads((here / "plan.json").read_text(encoding="utf-8"))

# sanity checks
topics = {t["id"] for u in units for t in u["topics"]}
errs = []
for u in units:
    for q in u["quiz"] + [c for t in u["topics"] for c in t.get("check", [])]:
        if not 0 <= q["answer"] < len(q["options"]):
            errs.append(f"{u['id']}: bad answer index in: {q['q'][:40]}")
        if q.get("topic") and q["topic"] not in topics:
            errs.append(f"{u['id']}: unknown topic {q['topic']}")
for s in extra["plan"]:
    for t in s["topics"]:
        if t not in topics:
            errs.append(f"plan {s['id']}: unknown topic {t}")
# each word card must be a word that really appears in that unit
words = json.loads((here / "words.json").read_text(encoding="utf-8"))
for u in units:
    text = json.dumps(u, ensure_ascii=False)
    seen = [w["w"] for w in words[u["id"]]]
    if len(seen) != len(set(seen)):
        errs.append(f"{u['id']}: duplicate word")
    for w in words[u["id"]]:
        if w["stem"] not in text:
            errs.append(f"{u['id']}: word not in unit: {w['w']}")
        w.pop("stem")
art = (here / "art.js").read_text(encoding="utf-8")
for k in [u["id"] for u in units] + sorted(topics):
    if f"\n{k}:" not in art:
        errs.append(f"no drawing for {k}")
figs = [x for u in units for t in u["topics"] for x in [t["visual"].get("fig")] + [s.get("fig") for s in t["steps"]] if x]
for k in figs:
    if f"\n{k}:" not in art[art.index("const FIG="):]:
        errs.append(f"no figure {k}")
for u in units:
    for f in u["flashcards"]:
        if f["topic"] not in topics: errs.append(f"{u['id']}: card with unknown topic")
    for q in u["quiz"] + [c for t in u["topics"] for c in t["check"]]:
        if len(q["options"]) != 4 or len(set(q["options"])) != 4: errs.append(f"{u['id']}: options in: {q['q'][:40]}")
if errs:
    print("\n".join(errs)); sys.exit(1)

data = {"units": units, "words": words, **extra}
js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
html = (here / "template.html").read_text(encoding="utf-8").replace("/*ART*/", art).replace("/*DATA*/null", js).replace("/*TITLE*/", extra["site"]["title"]).replace("/*DESC*/", extra["site"]["desc"])
(here / "index.html").write_text(html, encoding="utf-8", newline="\n")
print("ok", len(html) // 1024, "KB")
