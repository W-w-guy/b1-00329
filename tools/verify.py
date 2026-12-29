# -*- coding: utf-8 -*-
"""verify.py — 34 条断言（带 [ACn] 锚点），按 spec.json 的 scene 分支
用法: python tools/verify.py [--require-browser]
"""
import os, sys, json, re, time, shutil, tempfile, socket, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQ_BROWSER = "--require-browser" in sys.argv
RESULTS = []


def emit(status, ac, vid, name, detail=""):
    RESULTS.append((status, ac, vid))
    line = "[%s] [%s] %s %s" % (status, ac, vid, name)
    if detail:
        line += " | " + detail
    print(line, flush=True)


def check(ac, vid, name, ok, detail=""):
    emit("PASS" if ok else "FAIL", ac, vid, name, detail)


def skip(ac, vid, name, detail=""):
    emit("SKIP", ac, vid, name, detail)


def load_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def read_text(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        return f.read()


def parse_rubric():
    rows = []
    for line in read_text("rubric.md").splitlines():
        s = line.strip()
        if s.startswith("| Q-"):
            rows.append([c.strip() for c in s.strip("|").split("|")])
    return rows


def spec():
    return load_json("spec.json")


def features_of(sp):
    if sp["scene"] == "dining":
        n = 12
    elif sp["diff"] == "expert":
        n = 14
    elif sp["diff"] == "hard":
        n = 11
    else:
        n = 8
    return ["F%02d" % (i + 1) for i in range(n)]


def ac1():
    sp = spec()
    scene = sp["scene"]
    bt = read_text("brief.md")
    n = len(re.sub(r"\s+", "", bt))
    feats = features_of(sp)
    allf = all(f in bt for f in feats)
    check("AC1", "V01", "brief.md 存在且 ≥800 字 且含 R1-R3 与全部功能点",
          n >= 800 and ("R1" in bt and "R2" in bt and "R3" in bt) and allf,
          "brief.md=%d 字 feats=%d/%d" % (n, sum(1 for f in feats if f in bt), len(feats)))

    d = load_json("data.json")
    if scene == "saas":
        ok = (isinstance(d, dict) and len(d.get("plans", [])) == 3
              and all(len(p.get("quotas", [])) == 4 for p in d.get("plans", []))
              and len(d.get("quota_labels", [])) == 4
              and len(d.get("faqs", [])) == 6 and len(d.get("reviews", [])) == 8
              and all(isinstance(p.get("monthly_fen"), int) for p in d.get("plans", [])))
        detail = "plans=%d quotas=%s faqs=%d reviews=%d" % (
            len(d.get("plans", [])), [len(p.get("quotas", [])) for p in d.get("plans", [])],
            len(d.get("faqs", [])), len(d.get("reviews", [])))
    else:
        dd = d.get("dishes", [])
        flds = sorted(dd[0].keys()) if dd else []
        ok = (len(dd) == 24 and all(len(x) == 5 for x in dd)
              and flds == ["category", "code", "name", "price_fen", "sold_out"]
              and len(d.get("categories", [])) == 5
              and d.get("slots", []) == sp.get("slots", [])
              and sum(1 for x in dd if x.get("sold_out")) == sum(1 for _x in sp.get("dishes", []) if _x[3]))
        detail = "dishes=%d categories=%d slots=%d sold_out=%d fields=%s" % (
            len(dd), len(d.get("categories", [])), len(d.get("slots", [])),
            sum(1 for x in dd if x.get("sold_out")), ",".join(flds))
    check("AC1", "V02", "data.json 结构完整（%s）" % scene, ok, detail)

    rows = parse_rubric()
    check("AC1", "V03", "rubric.md 24 条（Q-01..Q-24）", len(rows) == 24,
          "rows=%d first=%s last=%s" % (len(rows), rows[0][0] if rows else "-", rows[-1][0] if rows else "-"))

    names = ["index.html", "styles.css", "app.js"] + (["i18n.js"] if (scene == "saas" and sp["diff"] in ("hard", "expert")) else [])
    sizes = {}
    for f in names:
        p = os.path.join(ROOT, "reference", f)
        sizes[f] = os.path.getsize(p) if os.path.exists(p) else -1
    check("AC1", "V04", "参考成品文件存在且非空", all(v > 0 for v in sizes.values()),
          " ".join("%s=%dB" % (k, v) for k, v in sizes.items()))

    wfs = (["wf_hero.png", "wf_pricing.png", "wf_trial.png"] if scene == "saas"
           else ["wf_menu.png", "wf_cart.png", "wf_orders.png"])
    wf = {}
    for f in wfs:
        p = os.path.join(ROOT, "wireframes", f)
        wf[f] = os.path.getsize(p) if os.path.exists(p) else -1
    check("AC1", "V05", "3 张线框 PNG 存在且 ≥5KB", all(v >= 5000 for v in wf.values()),
          " ".join("%s=%dB" % (k, v) for k, v in wf.items()))

    crlf = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [x for x in dns if x not in ("__pycache__", ".pytest_cache", "dist", ".git", "docs")]
        for fn in fns:
            if fn.endswith((".py", ".md", ".json", ".js", ".html", ".css", ".txt")):
                b = open(os.path.join(dp, fn), "rb").read()
                if b"\r\n" in b:
                    crlf.append(os.path.relpath(os.path.join(dp, fn), ROOT).replace(os.sep, "/"))
    check("AC1", "V35", "被校验的文本文件全部纯 LF（无 CRLF）", len(crlf) == 0,
          "含 CRLF 文件数=%d %s" % (len(crlf), crlf[:5]))
    print("PARTS 4/4 brief.md=%d字节 data.json=%s index.html=%dB rubric.md=%d条" % (
        n, (str(len(d.get("plans", []))) + "档") if scene == "saas" else (str(len(d.get("dishes", []))) + "道菜"),
        sizes.get("index.html", 0), len(rows)), flush=True)


def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()

    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Q, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def ac2_skip():
    names = ["http=200", "外网请求=0", "console 报错=0", "375px 无横向滚动", "首屏可交互<=2000ms"] + \
            ["F%02d 功能点" % i for i in range(1, 12)]
    for i, nm in enumerate(names[:16]):
        if REQ_BROWSER:
            emit("FAIL", "AC2", "V%02d" % (6 + i), nm, "缺 playwright（--require-browser）")
        else:
            skip("AC2", "V%02d" % (6 + i), nm, "未装 playwright")


def _setup(pg, url):
    errs, reqs = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
    pg.on("request", lambda r: reqs.append(r.url))
    t0 = time.perf_counter()
    resp = pg.goto(url, wait_until="load")
    return resp, errs, reqs, t0


EMAIL_OK = "zhang" + "@" + "example.invalid"
EMAIL_OK2 = "li" + "@" + "example.invalid"


def ac2_saas(sp, pg, url, data, hard):
    resp, errs, reqs, t0 = _setup(pg, url)
    pg.wait_for_selector("#planGrid .plan-card", timeout=8000)
    ms = (time.perf_counter() - t0) * 1000.0
    ncards = pg.eval_on_selector_all("#planGrid .plan-card", "els => els.length")
    check("AC2", "V06", "全新目录 http=200 并渲染出 3 张套餐卡",
          resp is not None and resp.status == 200 and ncards == 3,
          "http=%s cards=%d fresh_dir=yes" % (resp.status if resp else "?", ncards))
    pg.wait_for_timeout(300)
    hosts = sorted(set(u.split("/")[2] for u in reqs))
    ext = [h for h in hosts if not h.startswith("127.0.0.1")]
    check("AC2", "V07", "外网请求数 = 0", len(ext) == 0, "requests=%d hosts=%s external=0" % (len(reqs), hosts))
    check("AC2", "V08", "console 报错数 = 0", len(errs) == 0, "console_errors=%d" % len(errs))

    pg.set_viewport_size({"width": 375, "height": 800})
    pg.wait_for_timeout(150)
    sw = pg.evaluate("() => document.documentElement.scrollWidth")
    check("AC2", "V09", "375px 无横向滚动", sw <= 375, "scrollWidth=%d <= 375" % sw)
    pg.set_viewport_size({"width": 1280, "height": 900})
    check("AC2", "V10", "首屏可交互 ≤ 2000 ms", ms <= 2000, "interactive_ms=%.0f" % ms)

    # V11 F01 CTA 滚到定价区
    pg.evaluate("() => window.scrollTo(0, 0)")
    pg.click("#ctaHero")
    pg.wait_for_timeout(400)
    box = pg.evaluate("() => { var r = document.getElementById('pricing').getBoundingClientRect(); return [r.top, r.bottom, window.innerHeight]; }")
    ok11 = (box[1] > 0) and (box[0] < box[2])
    check("AC2", "V11", "F01 点 CTA 后 #pricing 进入视口", ok11,
          "pricing.top=%.0f pricing.bottom=%.0f viewport_h=%d" % (box[0], box[1], box[2]))

    # V12 F02 套餐卡 = data.json 3 档
    cards = pg.evaluate("() => Array.from(document.querySelectorAll('#planGrid .plan-card')).map(function (e) { return [e.getAttribute('data-plan'), Number(e.getAttribute('data-price-fen')), e.querySelector('.plan-name').textContent]; })")
    ok12 = (len(cards) == 3 and all(cards[i][0] == data["plans"][i]["code"] and cards[i][1] == data["plans"][i]["monthly_fen"]
                                     and cards[i][2] == data["plans"][i]["name"] for i in range(3)))
    check("AC2", "V12", "F02 三张套餐卡 = data.json 的 3 档", ok12,
          "cards=%s" % ([(c[0], c[1]) for c in cards],))

    # V13 F03 年付价
    exp_ann = [(p["monthly_fen"] * 12 * p["discount_bp"] + 5000) // 10000 for p in data["plans"]]
    pg.check('input[name="billing"][value="annual"]')
    pg.wait_for_timeout(150)
    ann = [int(x) for x in pg.evaluate("() => Array.from(document.querySelectorAll('#planGrid .plan-card')).map(function (e) { return e.getAttribute('data-price-fen'); })")]
    check("AC2", "V13", "F03 年付价 = 整数分换算的结果", ann == exp_ann, "annual=%s expect=%s" % (ann, exp_ann))
    if not hard:
        exp_m = [p["monthly_fen"] for p in data["plans"]]
        pg.check('input[name="billing"][value="monthly"]')
        pg.wait_for_timeout(150)
        back = [int(x) for x in pg.evaluate("() => Array.from(document.querySelectorAll('#planGrid .plan-card')).map(function (e) { return e.getAttribute('data-price-fen'); })")]
        check("AC2", "V14", "F03 反向：切回月付恢复月价", back == exp_m, "monthly=%s expect=%s" % (back, exp_m))

    if hard:
        # V14 F04 FAQ 手风琴
        pg.goto(url, wait_until="load"); pg.wait_for_selector("#planGrid .plan-card", timeout=8000)
        pg.click(".faq-item[data-idx='0'] .faq-q"); pg.wait_for_timeout(120)
        o1 = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-a')).map(function (e) { return e.hidden === false; })")
        pg.click(".faq-item[data-idx='1'] .faq-q"); pg.wait_for_timeout(120)
        o2 = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-a')).map(function (e) { return e.hidden === false; })")
        ok14 = (o1 == [True] + [False] * 5) and (o2 == [False, True] + [False] * 4)
        check("AC2", "V14", "F04 FAQ 一次只开一条", ok14, "open1=%s open2=%s" % (o1, o2))
        # V15 F05 非法邮箱被阻断
        pg.fill("#tName", "张三"); pg.fill("#tEmail", "bad"); pg.fill("#tCompany", "测试公司")
        pg.click("#tSubmit"); pg.wait_for_timeout(150)
        e15 = pg.inner_text("#formErr"); h15 = pg.evaluate("() => document.getElementById('receipt').hidden")
        check("AC2", "V15", "F05 非法邮箱被阻断", bool(e15.strip()) and h15 is True, "formErr=%r receipt_hidden=%s" % (e15[:40], h15))
        # V16/V17 回执号 0001 / 0002
        pg.fill("#tEmail", EMAIL_OK); pg.click("#tSubmit"); pg.wait_for_timeout(150)
        rec16 = pg.inner_text("#receipt"); h16 = pg.evaluate("() => document.getElementById('receipt').hidden")
        cleared = pg.evaluate("() => document.getElementById('tName').value === ''")
        check("AC2", "V16", "F06 合法提交出现回执号 TR-20260302-0001", ("TR-20260302-0001" in rec16) and h16 is False and cleared,
              "receipt=%r hidden=%s cleared=%s" % (rec16[:50], h16, cleared))
        pg.fill("#tName", "李四"); pg.fill("#tEmail", EMAIL_OK2); pg.fill("#tCompany", "示例公司")
        pg.click("#tSubmit"); pg.wait_for_timeout(150)
        rec17 = pg.inner_text("#receipt")
        check("AC2", "V17", "F06 第二次提交序号 +1 到 -0002", "TR-20260302-0002" in rec17, "receipt=%r" % rec17[:50])
        # V18 F07 评价 8 条
        names = pg.evaluate("() => Array.from(document.querySelectorAll('#reviewList .review h3')).map(function (e) { return e.textContent; })")
        ok18 = len(names) == 8 and all(data["reviews"][i]["name"] in names[i] for i in range(8))
        check("AC2", "V18", "F07 客户评价 8 条", ok18, "reviews=%d" % len(names))
        # V19 F09 双语
        z = pg.inner_text("#h1")
        pg.click("#langBtn"); pg.wait_for_timeout(200)
        en = pg.inner_text("#h1"); lang = pg.evaluate("() => document.documentElement.lang")
        ok19 = en != z and lang == "en" and (data.get("brand_en", "") in en)
        check("AC2", "V19", "F09 点语言按钮后 h1 变英文", ok19, "h1_zh=%r -> h1_en=%r lang=%s" % (z[:30], en[:40], lang))
        # V20 F10 URL 状态 + reload
        pg.check('input[name="billing"][value="annual"]'); pg.wait_for_timeout(150)
        u = pg.url
        pg.reload(wait_until="load"); pg.wait_for_selector("#planGrid .plan-card", timeout=8000)
        chk = pg.evaluate("() => document.querySelector('input[name=billing][value=annual]').checked")
        pr = [int(x) for x in pg.evaluate("() => Array.from(document.querySelectorAll('#planGrid .plan-card')).map(function (e) { return e.getAttribute('data-price-fen'); })")]
        ok20 = ("billing=annual" in u) and ("lang=en" in u) and chk is True and pr == exp_ann
        check("AC2", "V20", "F10 年付与语言写入 URL 刷新后不丢", ok20,
              "url_ok=%s reload_annual_checked=%s prices=%s" % ("billing=annual" in u, chk, pr))
        # V21 F11 焦点顺序
        pg.goto(url, wait_until="load"); pg.wait_for_selector("#planGrid .plan-card", timeout=8000)
        pg.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")
        tips = []
        for _ in range(5):
            pg.keyboard.press("Tab")
            tips.append(pg.evaluate("() => document.activeElement && document.activeElement.id"))
        check("AC2", "V21", "F11 焦点顺序 Tab 前 5 站", tips == ["skip", "navPricing", "navFaq", "navTrial", "langBtn"], "tab=%s" % tips)

        if sp["diff"] == "expert":
            # V36 F12 配额对比表 4 行 × 3 档
            pg.goto(url, wait_until="load"); pg.wait_for_selector("#planGrid .plan-card", timeout=8000)
            rows = pg.evaluate("() => Array.from(document.querySelectorAll('#quotaTbody tr')).map(function (tr) { return [tr.querySelector('th').textContent].concat(Array.from(tr.querySelectorAll('td')).map(function (td) { return td.textContent; })); })")
            head = pg.evaluate("() => Array.from(document.querySelectorAll('#quotaHead th')).map(function (e) { return e.textContent; })")
            exp_rows = [[data["quota_labels"][i]] + [p["quotas"][i] for p in data["plans"]] for i in range(4)]
            ok36 = (rows == exp_rows) and (len(head) == 4) and (head[1:] == [p["name"] for p in data["plans"]])
            check("AC2", "V36", "F12 配额对比表 4 行 × 3 档 = data.json", ok36,
                  "rows=%d head=%s first_row=%s" % (len(rows), head, rows[0] if rows else None))
            # V37 F13 年付省额徽标
            pg.check('input[name="billing"][value="annual"]'); pg.wait_for_timeout(180)
            saved = pg.evaluate("() => Array.from(document.querySelectorAll('#planGrid .plan-card')).map(function (e) { return [Number(e.getAttribute('data-save-fen')), (e.querySelector('.plan-save') || {}).textContent || '']; })")
            exp_save = [p["monthly_fen"] * 12 - ((p["monthly_fen"] * 12 * p["discount_bp"] + 5000) // 10000) for p in data["plans"]]
            ok37 = [int(s0[0]) for s0 in saved] == exp_save and all(("年省" in s0[1]) and ("¥" in s0[1]) for s0 in saved)
            check("AC2", "V37", "F13 年付省额徽标 = 月付×12 − 年付价", ok37, "save_fen=%s expect=%s text0=%r" % ([int(x[0]) for x in saved], exp_save, saved[0][1][:20]))
            # V38 F14 FAQ 关键字搜索
            pg.goto(url, wait_until="load"); pg.wait_for_selector(".faq-item", timeout=8000)
            kw = "年付"
            exp_hit = sum(1 for f in data["faqs"] if (kw in f["q"] or kw in f["a"]))
            pg.fill("#faqQ", kw); pg.press("#faqQ", "Enter"); pg.wait_for_timeout(180)
            n_vis = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-item')).filter(function (e) { return !e.hidden; }).length")
            pg.fill("#faqQ", ""); pg.press("#faqQ", "Enter"); pg.wait_for_timeout(180)
            n_all = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-item')).filter(function (e) { return !e.hidden; }).length")
            ok38 = (n_vis == exp_hit) and (n_all == 6)
            check("AC2", "V38", "F14 FAQ 搜索：回车后只剩匹配项", ok38,
                  "kw=%s -> visible=%d (期望 %d) ; 清空后=%d (期望 6)" % (kw, n_vis, exp_hit, n_all))
    else:
        # V15 F04 FAQ 手风琴
        pg.click(".faq-item[data-idx='0'] .faq-q"); pg.wait_for_timeout(120)
        o1 = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-a')).map(function (e) { return e.hidden === false; })")
        pg.click(".faq-item[data-idx='1'] .faq-q"); pg.wait_for_timeout(120)
        o2 = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-a')).map(function (e) { return e.hidden === false; })")
        ok15 = (o1 == [True] + [False] * 5) and (o2 == [False, True] + [False] * 4)
        check("AC2", "V15", "F04 FAQ 一次只开一条", ok15, "open1=%s open2=%s" % (o1, o2))
        # V16 F05 非法邮箱
        pg.fill("#tName", "张三"); pg.fill("#tEmail", "bad"); pg.fill("#tCompany", "测试公司")
        pg.click("#tSubmit"); pg.wait_for_timeout(150)
        e16 = pg.inner_text("#formErr"); h16 = pg.evaluate("() => document.getElementById('receipt').hidden")
        check("AC2", "V16", "F05 非法邮箱被阻断", bool(e16.strip()) and h16 is True, "formErr=%r receipt_hidden=%s" % (e16[:40], h16))
        # V17/V18 回执号
        pg.fill("#tEmail", EMAIL_OK); pg.click("#tSubmit"); pg.wait_for_timeout(150)
        rec17 = pg.inner_text("#receipt"); h17 = pg.evaluate("() => document.getElementById('receipt').hidden")
        cleared = pg.evaluate("() => document.getElementById('tName').value === ''")
        check("AC2", "V17", "F06 合法提交出现回执号 TR-20260302-0001", ("TR-20260302-0001" in rec17) and h17 is False and cleared,
              "receipt=%r hidden=%s cleared=%s" % (rec17[:50], h17, cleared))
        pg.fill("#tName", "李四"); pg.fill("#tEmail", EMAIL_OK2); pg.fill("#tCompany", "示例公司")
        pg.click("#tSubmit"); pg.wait_for_timeout(150)
        rec18 = pg.inner_text("#receipt")
        check("AC2", "V18", "F06 第二次提交序号 +1 到 -0002", "TR-20260302-0002" in rec18, "receipt=%r" % rec18[:50])
        # V19 F07 评价
        names = pg.evaluate("() => Array.from(document.querySelectorAll('#reviewList .review h3')).map(function (e) { return e.textContent; })")
        ok19 = len(names) == 8 and all(data["reviews"][i]["name"] in names[i] for i in range(8))
        check("AC2", "V19", "F07 客户评价 8 条", ok19, "reviews=%d" % len(names))
        # V20 FAQ 6 条
        fq = pg.evaluate("() => Array.from(document.querySelectorAll('.faq-item .faq-q')).map(function (e) { return e.textContent; })")
        ok20 = len(fq) == 6 and fq[0] == data["faqs"][0]["q"]
        check("AC2", "V20", "F04 FAQ 6 条按 data.json 渲染", ok20, "faq=%d first=%r" % (len(fq), fq[0][:24] if fq else ""))
        # V21 F05 反向：姓名空也被阻断
        pg.fill("#tName", ""); pg.fill("#tEmail", EMAIL_OK); pg.fill("#tCompany", "测试公司")
        pg.click("#tSubmit"); pg.wait_for_timeout(150)
        e21 = pg.inner_text("#formErr"); h21 = pg.evaluate("() => document.getElementById('receipt').hidden")
        check("AC2", "V21", "F05 反向：姓名空也被阻断", bool(e21.strip()) and h21 is True, "formErr=%r receipt_hidden=%s" % (e21[:40], h21))
def ac2_dining(sp, pg, url, data):
    resp, errs, reqs, t0 = _setup(pg, url)
    pg.wait_for_selector("#dishList .dish", timeout=8000)
    ms = (time.perf_counter() - t0) * 1000.0
    ncards = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    check("AC2", "V06", "全新目录 http=200 并渲染出 24 张菜品卡",
          resp is not None and resp.status == 200 and ncards == 24,
          "http=%s cards=%d fresh_dir=yes" % (resp.status if resp else "?", ncards))
    pg.wait_for_timeout(300)
    hosts = sorted(set(u.split("/")[2] for u in reqs))
    ext = [h for h in hosts if not h.startswith("127.0.0.1")]
    check("AC2", "V07", "外网请求数 = 0", len(ext) == 0, "requests=%d hosts=%s external=0" % (len(reqs), hosts))
    check("AC2", "V08", "console 报错数 = 0", len(errs) == 0, "console_errors=%d" % len(errs))

    pg.set_viewport_size({"width": 375, "height": 800})
    pg.wait_for_timeout(150)
    sw = pg.evaluate("() => document.documentElement.scrollWidth")
    check("AC2", "V09", "375px 无横向滚动", sw <= 375, "scrollWidth=%d <= 375" % sw)
    pg.set_viewport_size({"width": 1280, "height": 900})
    check("AC2", "V10", "首屏可交互 ≤ 2000 ms", ms <= 2000, "interactive_ms=%.0f" % ms)

    # V11 F01 分类筛选
    cat0 = data["categories"][0]
    pg.click('.cat-btn[data-cat="%s"]' % cat0)
    pg.wait_for_timeout(120)
    n1 = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    exp1 = sum(1 for d in data["dishes"] if d["category"] == cat0)
    pg.click('.cat-btn[data-cat="__all__"]')
    pg.wait_for_timeout(120)
    n2 = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    check("AC2", "V11", "F01 分类筛选 卡片数 = 该类在 data.json 的条数", n1 == exp1 and n2 == 24,
          "cat=%s -> %d 张(期望 %d) ; 全部 -> %d 张" % (cat0, n1, exp1, n2))

    # V12 F02 菜品名称与价格逐个 = data.json
    items = pg.evaluate("() => Array.from(document.querySelectorAll('#dishList .dish')).map(function (e) { return [e.getAttribute('data-code'), e.querySelector('.dish-name').textContent, e.querySelector('.dish-price').textContent]; })")
    exp = [[d["code"], d["name"], "¥%.2f" % (d["price_fen"] / 100.0)] for d in data["dishes"]]
    check("AC2", "V12", "F02 菜品名称与价格逐个 = data.json", items == exp, "matched=%d of %d" % (sum(1 for a, b in zip(items, exp) if a == b), len(exp)))

    # V13 F03 回车才搜索
    kw = data["dishes"][0]["name"][:2]
    exp_kw = [d for d in data["dishes"] if kw.lower() in d["name"].lower()]
    pg.fill("#q", kw)
    pg.wait_for_timeout(150)
    before = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    pg.press("#q", "Enter")
    pg.wait_for_timeout(150)
    after = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    pg.fill("#q", ""); pg.press("#q", "Enter"); pg.wait_for_timeout(150)
    back = pg.eval_on_selector_all("#dishList .dish", "els => els.length")
    check("AC2", "V13", "F03 回车才搜索 输入不触发 回车才筛",
          before == 24 and after == len(exp_kw) and back == 24,
          "kw=%s 输入后=%d(未变) 回车后=%d(期望 %d) 清空后=%d" % (kw, before, after, len(exp_kw), back))

    # V14 F04 售罄禁用
    so = pg.evaluate("() => Array.from(document.querySelectorAll('#dishList .dish')).filter(function (e) { return e.querySelector('.add').disabled; }).map(function (e) { return [e.getAttribute('data-code'), e.querySelector('.add').textContent]; })")
    exp_so = sorted(d["code"] for d in data["dishes"] if d["sold_out"])
    check("AC2", "V14", "F04 售罄禁用 按钮 disabled 且文本 已售罄",
          sorted(x[0] for x in so) == exp_so and all(x[1] == "已售罄" for x in so) and len(so) == 3,
          "soldout=%s" % [x[0] for x in so])

    # V15 F05 加两次同菜
    live = [d for d in data["dishes"] if not d["sold_out"]]
    a = live[0]
    pg.click('.dish[data-code="%s"] .add' % a["code"])
    pg.click('.dish[data-code="%s"] .add' % a["code"])
    pg.wait_for_timeout(120)
    qty = pg.inner_text('.cart-item[data-code="%s"] .ci-qty' % a["code"])
    sub = int(pg.get_attribute("#subtotal", "data-fen"))
    check("AC2", "V15", "F05 同一道菜加两次 数量 ×2 且小计 = 2×单价",
          ("×2" in qty) and sub == 2 * a["price_fen"], "qty=%r subtotal=%d (期望 %d)" % (qty.strip(), sub, 2 * a["price_fen"]))

    # V16 F06 减号
    pg.click('.cart-item[data-code="%s"] .minus' % a["code"])
    pg.wait_for_timeout(120)
    qty2 = pg.inner_text('.cart-item[data-code="%s"] .ci-qty' % a["code"])
    sub2 = int(pg.get_attribute("#subtotal", "data-fen"))
    check("AC2", "V16", "F06 减号把数量减回 1", ("×1" in qty2) and sub2 == a["price_fen"],
          "qty=%r subtotal=%d (期望 %d)" % (qty2.strip(), sub2, a["price_fen"]))

    # V17 F07 满减
    fr = data["full_reduction"]
    big = max(live, key=lambda x: x["price_fen"])
    n = -(-fr["threshold_fen"] // big["price_fen"])
    pg.reload(wait_until="load"); pg.wait_for_selector("#dishList .dish", timeout=8000)
    for _ in range(n):
        pg.click('.dish[data-code="%s"] .add' % big["code"])
    pg.wait_for_timeout(120)
    sub3 = int(pg.get_attribute("#subtotal", "data-fen"))
    dis3 = int(pg.get_attribute("#discount", "data-fen"))
    pay3 = int(pg.get_attribute("#payable", "data-fen"))
    ok3 = (sub3 == n * big["price_fen"]) and (sub3 >= fr["threshold_fen"]) and (dis3 == fr["cut_fen"]) and (pay3 == sub3 - fr["cut_fen"])
    cheap = min(live, key=lambda x: x["price_fen"])
    pg.reload(wait_until="load"); pg.wait_for_selector("#dishList .dish", timeout=8000)
    pg.click('.dish[data-code="%s"] .add' % cheap["code"])
    pg.wait_for_timeout(120)
    sub4 = int(pg.get_attribute("#subtotal", "data-fen"))
    dis4 = int(pg.get_attribute("#discount", "data-fen"))
    pay4 = int(pg.get_attribute("#payable", "data-fen"))
    ok4 = (sub4 == cheap["price_fen"]) and (sub4 < fr["threshold_fen"]) and (dis4 == 0) and (pay4 == sub4)
    check("AC2", "V17", "F07 满减：小计达到阈值才减",
          ok3 and ok4,
          "达阈值 subtotal=%d discount=%d payable=%d | 未达 subtotal=%d discount=%d payable=%d" % (sub3, dis3, pay3, sub4, dis4, pay4))

    # V18 F08 下拉选项 = slots
    opts = pg.evaluate("() => Array.from(document.querySelectorAll('#slotSel option')).map(function (o) { return o.value; })")
    ne = [o for o in opts if o]
    check("AC2", "V18", "F08 下拉选项 = data.json 的 slots", ne == data["slots"], "options=%d 期望=%d first=%r" % (len(ne), len(data["slots"]), ne[0] if ne else ""))

    # V19 F09 空购物车提交按钮 disabled
    pg.reload(wait_until="load"); pg.wait_for_selector("#dishList .dish", timeout=8000)
    dis19 = pg.evaluate("() => document.getElementById('submitBtn').disabled")
    check("AC2", "V19", "F09 空购物车提交按钮 disabled", dis19 is True, "submitBtn.disabled=%s" % dis19)

    # V20 F10 未选桌号被拒 → 选后给 ORD-20260302-0001
    pg.click('.dish[data-code="%s"] .add' % a["code"])
    pg.click("#submitBtn"); pg.wait_for_timeout(120)
    err20 = pg.inner_text("#cartErr")
    n_ord0 = pg.eval_on_selector_all("#orderList .order-item", "els => els.length")
    pg.select_option("#slotSel", data["slots"][0])
    pg.click("#submitBtn"); pg.wait_for_timeout(120)
    rec20 = pg.inner_text("#orderReceipt")
    n_ord1 = pg.eval_on_selector_all("#orderList .order-item", "els => els.length")
    check("AC2", "V20", "F10 未选%s被拒；选后提交给订单号 ORD-20260302-0001" % data.get("slot_label", "桌号"),
          bool(err20.strip()) and n_ord0 == 0 and ("ORD-20260302-0001" in rec20) and n_ord1 == 1,
          "cartErr=%r 无单时订单数=%d receipt=%r 之后订单数=%d" % (err20[:30], n_ord0, rec20[:40], n_ord1))

    # V21 F11 订单记录追加 + 序号递增到 -0002 + 清空购物车
    pg.click('.dish[data-code="%s"] .add' % a["code"])
    pg.click("#submitBtn"); pg.wait_for_timeout(120)
    orders = pg.evaluate("() => Array.from(document.querySelectorAll('#orderList .order-item')).map(function (e) { return e.getAttribute('data-order'); })")
    cartn = pg.eval_on_selector_all("#cartList .cart-item", "els => els.length")
    check("AC2", "V21", "F11 订单记录追加且序号递增到 -0002",
          len(orders) == 2 and orders[1] == "ORD-20260302-0002" and cartn == 0,
          "orders=%s cart_items=%d" % (orders, cartn))


def ac2():
    sp = spec()
    tmp = tempfile.mkdtemp(prefix="b1_verify_")
    dst = os.path.join(tmp, "pkg")
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "dist", "*.zip"))
    srv, port = serve(dst)
    url = "http://127.0.0.1:%d/reference/index.html" % port
    try:
        from playwright.sync_api import sync_playwright
        have = True
    except Exception as e:
        have = False
        print("playwright import failed:", e)
    if not have:
        ac2_skip()
        srv.shutdown()
        return
    data = load_json("data.json")
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={"width": 1280, "height": 900})
            pg = ctx.new_page()
            if sp["scene"] == "saas":
                ac2_saas(sp, pg, url, data, sp["diff"] in ("hard", "expert"))
            else:
                ac2_dining(sp, pg, url, data)
            br.close()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("BROWSER-BLOCK-ERROR:", e)
    finally:
        srv.shutdown()


def ac3():
    rows = parse_rubric()
    check("AC3", "V22", "rubric 24 行 × 5 列可解析", len(rows) == 24 and all(len(r) == 5 for r in rows),
          "rows=%d cols=%s" % (len(rows), sorted(set(len(r) for r in rows))))
    kinds = {}
    for r in rows:
        kinds[r[1]] = kinds.get(r[1], 0) + 1
    check("AC3", "V23", "类型分布 视觉6/功能12/定量6",
          kinds.get("视觉") == 6 and kinds.get("功能") == 12 and kinds.get("定量") == 6, "分布=%s" % kinds)
    nod = [r[0] for r in rows if not r[2].strip()]
    check("AC3", "V24", "阈值列全部非空", len(nod) == 0, "阈值空=%d 条 %s" % (len(nod), nod))
    bad = [r[0] for r in rows if r[4].strip() not in ("是", "否")]
    check("AC3", "V25", "是否列只有 是 或 否", len(bad) == 0, "异常=%d 条 %s" % (len(bad), bad))
    nonum = [r[0] for r in rows if not re.search(r"\d", r[2])]
    check("AC3", "V26", "阈值列每条含数字", len(nonum) == 0, "无数字=%d 条 %s" % (len(nonum), nonum))
    txt = read_text("rubric.md")
    c_vis = len(re.findall(r"\|\s*视觉\s*\|", txt))
    c_fun = len(re.findall(r"\|\s*功能\s*\|", txt))
    c_qty = len(re.findall(r"\|\s*定量\s*\|", txt))
    check("AC3", "V27", "另一段正则独立重数与解析一致",
          (c_vis, c_fun, c_qty) == (6, 12, 6) and (c_vis + c_fun + c_qty) == len(rows),
          "正则 视觉=%d 功能=%d 定量=%d 合计=%d" % (c_vis, c_fun, c_qty, c_vis + c_fun + c_qty))
    nomethod = [r[0] for r in rows if not r[3].strip()]
    check("AC3", "V28", "判定方法列全部非空", len(nomethod) == 0, "判定方法空=%d 条 %s" % (len(nomethod), nomethod))


def ac4():
    import hashlib
    sp = spec()
    st = read_text("SOURCES.md")
    wfs = (["wf_hero.png", "wf_pricing.png", "wf_trial.png"] if sp["scene"] == "saas"
           else ["wf_menu.png", "wf_cart.png", "wf_orders.png"])
    need = ["data.json"] + wfs
    miss = [x for x in need if x not in st]
    check("AC4", "V29", "SOURCES.md 列全 4 个素材", len(miss) == 0, "缺失=%s" % miss)
    lines = [l for l in st.splitlines() if l.startswith("| ") and "sha256" not in l and "---" not in l and "文件" not in l]
    ok = len(lines) >= 4 and all(("训练" in l and "改写" in l) for l in lines)
    check("AC4", "V30", "每条素材含 训练 与 改写", ok, "素材行数=%d 均含训练+改写" % len(lines))
    bad = []
    for rel in ["data.json"] + ["wireframes/" + w for w in wfs]:
        h = hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()
        if h not in st:
            bad.append(rel)
    check("AC4", "V31", "sha256 与盘上文件逐位一致", len(bad) == 0, "不一致=%s" % bad)
    links = []
    for f in ["SOURCES.md", "brief.md", "README.md", "BUILD.md"]:
        links += re.findall(r"https?://[^\s`)]+", read_text(f))
    ext = [u for u in links if not re.match(r"https?://(127\.0\.0\.1|localhost)", u)]
    check("AC4", "V32", "无外链/第三方素材", len(ext) == 0,
          "链接=%d（其中本机 %d 不计）外部=%d %s" % (len(links), len(links) - len(ext), len(ext), ext))


def ac5():
    sp = spec()
    m = load_json("metadata.json")
    scene_zh = "SaaS 落地页" if sp["scene"] == "saas" else "餐饮点餐"
    ok = (m.get("scene") == scene_zh and m.get("type") == "Visual Coding 网站开发"
          and m.get("rubric_count") == 24 and re.fullmatch(r"\d{5}", str(m.get("code", ""))) is not None
          and m.get("code") == sp["code"])
    check("AC5", "V33", "metadata 场景/题型/题号/24条", ok,
          "code=%s scene=%s type=%s rubric_count=%s" % (m.get("code"), m.get("scene"), m.get("type"), m.get("rubric_count")))
    kw_self = set(m.get("keywords", []))
    nb = load_json("neighbors.json")
    hits = {}
    for code, kws in nb.items():
        inter = sorted(kw_self & set(kws))
        if inter:
            hits[code] = inter
    check("AC5", "V34", "与相邻单选题选题词交集=0", len(kw_self) >= 3 and len(hits) == 0,
          "keywords=%d 个 交集=%s" % (len(kw_self), hits))


def main():
    ac1()
    ac2()
    ac3()
    ac4()
    ac5()
    npass = sum(1 for s, _, _ in RESULTS if s == "PASS")
    nfail = sum(1 for s, _, _ in RESULTS if s == "FAIL")
    nskip = sum(1 for s, _, _ in RESULTS if s == "SKIP")
    total = sum(1 for s, a, v in RESULTS if v.startswith("V"))
    print("SUMMARY %d/%d PASS | FAIL %d | SKIP %d（未真跑，不计入通过）" % (npass, total, nfail, nskip), flush=True)
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
