# -*- coding: utf-8 -*-
"""pytest — 交付件自检（读包内文件，不 import 引擎）"""
import os, sys, json, re, hashlib, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def jd(rel):
    return json.loads(rd(rel))


def sp():
    return jd("spec.json")


def nfeat():
    s = sp()
    if s["scene"] == "dining":
        return 12
    if s["diff"] == "expert":
        return 14
    return 11 if s["diff"] == "hard" else 8


def test_brief_three_rounds_and_features():
    t = rd("brief.md")
    assert "R1" in t and "R2" in t and "R3" in t
    for i in range(1, nfeat() + 1):
        assert ("F%02d" % i) in t, "缺功能点 F%02d" % i
    assert len(re.sub(r"\s+", "", t)) >= 800


def test_data_schema():
    s = sp(); d = jd("data.json")
    if s["scene"] == "saas":
        assert len(d["plans"]) == 3 and len(d["quota_labels"]) == 4
        assert all(len(p["quotas"]) == 4 for p in d["plans"])
        assert len(d["faqs"]) == 6 and len(d["reviews"]) == 8
        assert all(isinstance(p["monthly_fen"], int) and p["monthly_fen"] >= 0 for p in d["plans"])
        assert all(isinstance(p["discount_bp"], int) and 0 < p["discount_bp"] <= 10000 for p in d["plans"])
    else:
        dd = d["dishes"]
        assert len(dd) == 24 and all(len(x) == 5 for x in dd)
        assert sorted(dd[0]) == ["category", "code", "name", "price_fen", "sold_out"]
        assert len(d["categories"]) == 5
        assert sum(1 for x in dd if x["sold_out"]) == 3
        assert len(d["slots"]) == len(s["slots"])
        assert len(set(x["code"] for x in dd)) == 24


def test_rubric():
    rows = []
    for line in rd("rubric.md").splitlines():
        t = line.strip()
        if t.startswith("| Q-"):
            rows.append([c.strip() for c in t.strip("|").split("|")])
    assert len(rows) == 24
    kinds = {}
    for r in rows:
        kinds[r[1]] = kinds.get(r[1], 0) + 1
    assert kinds == {"视觉": 6, "功能": 12, "定量": 6}
    for r in rows:
        assert r[4] in ("是", "否"), r
        assert re.search(r"\d", r[2]), r
        assert r[3].strip(), r


def test_reference_files_present():
    s = sp()
    names = ["index.html", "styles.css", "app.js"] + (["i18n.js"] if (s["scene"] == "saas" and s["diff"] in ("hard", "expert")) else [])
    for f in names:
        assert os.path.getsize(os.path.join(ROOT, "reference", f)) > 0, f


def test_wireframes_present():
    s = sp()
    wfs = (["wf_hero.png", "wf_pricing.png", "wf_trial.png"] if s["scene"] == "saas"
           else ["wf_menu.png", "wf_cart.png", "wf_orders.png"])
    for f in wfs:
        assert os.path.getsize(os.path.join(ROOT, "wireframes", f)) >= 5000, f


def test_i18n_keys_cover_html():
    s = sp()
    if not (s["scene"] == "saas" and s["diff"] in ("hard", "expert")):
        return
    html = rd("reference/index.html")
    keys = re.findall(r'data-i18n="([^"]+)"', html)
    js = rd("reference/i18n.js")
    site = json.loads(js.split("window.SITE = ", 1)[1].rstrip().rstrip(";"))
    for k in keys:
        if k in ("h1", "lead", "title"):
            assert k in site["zh"] and k in site["en"], k
        else:
            assert k in site["zh"], "zh 缺 %s" % k
            assert k in site["en"], "en 缺 %s" % k
    assert set(site["zh"]) == set(site["en"])


def test_metadata_fields():
    m = jd("metadata.json"); s = sp()
    scene = "SaaS 落地页" if s["scene"] == "saas" else "餐饮点餐"
    assert m["scene"] == scene and m["type"] == "Visual Coding 网站开发"
    assert re.fullmatch(r"\d{5}", m["code"]) and m["code"] == s["code"]
    assert m["rubric_count"] == 24 and len(m["keywords"]) >= 3


def test_neighbors_disjoint():
    m = jd("metadata.json"); nb = jd("neighbors.json")
    assert nb
    for code, kws in nb.items():
        assert not (set(m["keywords"]) & set(kws)), code


def test_sources_sha256_match_files():
    s = sp(); st = rd("SOURCES.md")
    wfs = (["wf_hero.png", "wf_pricing.png", "wf_trial.png"] if s["scene"] == "saas"
           else ["wf_menu.png", "wf_cart.png", "wf_orders.png"])
    for rel in ["data.json"] + ["wireframes/" + w for w in wfs]:
        h = hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()
        assert h in st, rel
    assert "训练" in st and "改写" in st


def test_gen_is_idempotent():
    files = ["data.json"] + (["reference/i18n.js"] if (sp()["scene"] == "saas" and sp()["diff"] in ("hard", "expert")) else [])
    before = [open(os.path.join(ROOT, f), "rb").read() for f in files]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gen.py")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    after = [open(os.path.join(ROOT, f), "rb").read() for f in files]
    assert before == after, "gen.py 不幂等"


def test_no_crlf_in_text_files():
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache", "docs", "dist")]
        for fn in files:
            if fn.endswith((".py", ".md", ".json", ".js", ".html", ".css", ".txt")):
                b = open(os.path.join(root, fn), "rb").read()
                assert b"\r\n" not in b, fn
