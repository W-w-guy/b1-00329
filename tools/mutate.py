# -*- coding: utf-8 -*-
"""mutate.py — 6 处变异：改坏引擎后 verify 必须变红（临时副本，不动交付树）
用法: python tools/mutate.py
"""
import os, sys, json, shutil, tempfile, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MUT_SAAS = [
    ("M01", "reference/app.js",
     "var n = p.monthly_fen * 12 * p.discount_bp;",
     "var n = p.monthly_fen * 12 * p.discount_bp * 2;",
     "年付换算翻倍 -> V13 必红"),
    ("M02", "reference/app.js",
     'items[j].querySelector(".faq-a").hidden = !open;',
     'items[j].querySelector(".faq-a").hidden = false;',
     "FAQ 全部展开不再手风琴 -> V15/V14 必红"),
    ("M03", "reference/app.js",
     'if (!/^[^@\\s]+@[^@\\s]+\\.[A-Za-z]{2,}$/.test(String(v.email || "").trim())) { errs.push(t("err.email")); }',
     'if (false) { errs.push(t("err.email")); }',
     "邮箱校验被删 -> V16/V15 必红"),
    ("M04", "reference/app.js",
     "    state.seq += 1;",
     "    state.seq = 1;",
     "回执序号恒为 1 -> V18/V17 必红"),
    ("M05", "reference/app.js",
     "    DATA.reviews.forEach(function (r) {",
     "    DATA.reviews.slice(0, 4).forEach(function (r) {",
     "评价只渲染 4 条 -> V19/V18 必红"),
    ("M06", "reference/app.js",
     "? p.name_en : p.name; }",
     "? p.name_en : p.code; }",
     "套餐名渲染成 code -> V12 必红"),
]

MUT_DINING = [
    ("M01", "reference/app.js",
     'if (state.cat !== "__all__" && d.category !== state.cat) { return false; }',
     'if (false) { return false; }',
     "分类筛选失效 -> V11 必红"),
    ("M02", "reference/app.js",
     "      if (d.sold_out) { btn.disabled = true; }",
     "      if (d.sold_out) { }",
     "售罄不禁点 -> V14 必红"),
    ("M03", "reference/app.js",
     "    state.cart[code] = (state.cart[code] || 0) + 1;",
     "    state.cart[code] = 1;",
     "加购不累加 -> V15 必红"),
    ("M04", "reference/app.js",
     "    var cut = (sub > 0 && sub >= fr.threshold_fen) ? fr.cut_fen : 0;",
     "    var cut = (sub > 0) ? fr.cut_fen : 0;",
     "满减不看阈值 -> V17 必红"),
    ("M05", "reference/app.js",
     "    state.seq += 1;",
     "    state.seq = 1;",
     "订单号恒为 0001 -> V21 必红"),
    ("M06", "reference/app.js",
     "      if (q && d.name.toLowerCase().indexOf(q) < 0) { return false; }",
     "      if (false) { return false; }",
     "搜索过滤失效 -> V13 必红"),
]


def run_verify(dst):
    r = subprocess.run([sys.executable, os.path.join(dst, "tools", "verify.py")], cwd=dst,
                       capture_output=True, text=True, encoding="utf-8", timeout=600)
    return r.returncode, r.stdout


def main():
    sp = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
    MUT = MUT_SAAS if sp["scene"] == "saas" else MUT_DINING
    caught = missed = invalid = 0
    for mid, rel, old, new, desc in MUT:
        tmp = tempfile.mkdtemp(prefix="b1_mut_")
        dst = os.path.join(tmp, "pkg")
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "dist", "*.zip", "_*"))
        p = os.path.join(dst, rel)
        src = open(p, encoding="utf-8").read()
        if old not in src:
            invalid += 1
            print("[INVALID] %s 锚点没命中: %s" % (mid, rel), flush=True)
            continue
        src = src.replace(old, new, 1)
        open(p, "w", encoding="utf-8", newline="\n").write(src)
        rc, out = run_verify(dst)
        fails = [l for l in out.splitlines() if l.startswith("[FAIL]")]
        if rc != 0 and fails:
            caught += 1
            print("[CAUGHT ] %s %s | %s | %d 条 FAIL: %s" % (mid, desc, rel, len(fails), fails[0][:120]), flush=True)
        else:
            missed += 1
            print("[MISSED ] %s %s | rc=%s" % (mid, desc, rc), flush=True)
    print("MUTATION 抓到 %d/%d（每条 [CAUGHT] = 故意改坏后 verify 正确地变红；看的是 MISSED 与 INVALID 是否为 0）" % (caught, len(MUT)), flush=True)
    print("CAUGHT %d / MISSED %d / INVALID %d" % (caught, missed, invalid), flush=True)
    return 0 if (caught == len(MUT) and invalid == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
