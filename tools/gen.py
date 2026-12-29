
# -*- coding: utf-8 -*-
"""gen2.py — 从 spec.json 重新生成 data.json（+ hard 单的 reference/i18n.js）；幂等。
用法（包内）: python tools/gen.py
"""
import os, json, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REV_NAMES = ["林晓","陈锋","周敏","赵一鸣","孙可","吴迪","郑洁","何斌","邵宁","贺川","唐蕾","马骏"]
REV_ROLES = ["运营总监","产品经理","IT 主管","财务经理","店长","独立开发者","项目经理","采购主管"]

def faqs_for(sp):
    b = sp["brand"]; pl = sp["plans"]; bp = sp["discount_bp"]
    off = 100 - bp // 100
    return [
      {"q": "%s 有免费版吗？" % b,
       "a": "有：入门版 0 元/月，可先注册试用；团队版 %d 元/月、企业版 %d 元/月。" % (pl[1][3], pl[2][3])},
      {"q": "年付比月付便宜多少？", "a": "年付一次性结算 12 个月，按 %d%% 折扣计价，定价区切到「年付」即可看到每档的年付总价。" % off},
      {"q": "%s 可以随时取消订阅吗？" % b, "a": "可以：月付随时取消，年付未满 12 个月按剩余整月退回。"},
      {"q": "我的数据保存在哪里？", "a": "保存在国内双可用区并每日快照备份；本演示为虚构产品，页面数据全部来自 data.json。"},
      {"q": "支持开票吗？", "a": "支持增值税普通发票与专用发票，在账户设置里提交开票信息即可。"},
      {"q": "怎么联系 %s 的客服？" % b, "a": "工作日 9:00-18:00 在页面底部留言，或致电客服（号码为虚构）。"},
    ]

def reviews_for(sp, off):
    b = sp["brand"]; d = sp["desc"]
    out = []
    for i in range(8):
        nm = REV_NAMES[(off + i) % 12]; role = REV_ROLES[(off + i) % 8]
        out.append({"name": nm, "role": role,
                    "text": "%s把%s从表格搬进了浏览器：%s 上线一周，%d 个同事就上手了。" % (b, d, role, (i % 5) + 1 + off)})
    return out

def gen_saas(sp):
    off = int(sp["pid"][-1]) % 12
    plans = []
    for i, (code, name, name_en, monthly) in enumerate(sp["plans"]):
        plans.append({"code": code, "name": name, "name_en": name_en,
                      "monthly_fen": int(monthly), "discount_bp": int(sp["discount_bp"]),
                      "quotas": list(sp["quota_vals"][i])})
    return {"brand": sp["brand"], "brand_en": sp["brand_en"],
            "quota_labels": list(sp["quota_labels"]),
            "plans": plans, "faqs": faqs_for(sp), "reviews": reviews_for(sp, off)}

def gen_dining(sp):
    dishes = []
    for i, (cat, name, price, sold) in enumerate(sp["dishes"]):
        dishes.append({"code": sp["dish_prefix"] + ("%03d" % (101 + i)), "name": name,
                       "category": cat, "price_fen": int(price), "sold_out": bool(sold)})
    return {"shop": sp["shop"], "currency": "CNY",
            "categories": list(sp["categories"]), "slot_label": sp["slot_label"],
            "slots": list(sp["slots"]), "dishes": dishes,
            "full_reduction": {"threshold_fen": sp["full_reduction"][0], "cut_fen": sp["full_reduction"][1]}}

def i18n_dict_saas(sp):
    b = sp["brand"]; be = sp["brand_en"]; d = sp["desc"]; de = sp["desc_en"]
    zh = {"brand": b, "title": "%s · %s" % (b, d), "skip": "跳到正文",
          "nav.pricing": "定价", "nav.faq": "常见问题", "nav.trial": "申请试用", "lang.switch": "EN",
          "h1": "%s：%s" % (b, d), "lead": "面向团队的一站式%s工具：三档套餐月付或年付，现在就能免费试用。" % d,
          "cta": "免费试用",
          "pricing": "定价", "monthly": "月付", "annual": "年付（省 15%）", "per_month": "/ 月", "per_year": "/ 年",
          "faq": "常见问题", "reviews": "客户评价", "trial": "申请试用",
          "f.name": "姓名", "f.email": "邮箱", "f.company": "公司", "f.submit": "提交申请",
          "err.name": "请填写姓名", "err.email": "请填写正确的邮箱地址", "err.company": "请填写公司名称",
          "receipt.head": "回执号：", "receipt.tail": "（已收到您的试用申请，我们会在 1 个工作日内联系您）",
          "quota": "配额", "faq.q": "搜索问题", "save": "年省"}
    en = {"brand": be, "title": "%s | %s" % (be, de), "skip": "Skip to content",
          "nav.pricing": "Pricing", "nav.faq": "FAQ", "nav.trial": "Free trial", "lang.switch": "中文",
          "h1": "%s: %s" % (be, de), "lead": "All-in-one %s for teams: three plans, monthly or annual, free to try today." % de,
          "cta": "Start free trial",
          "pricing": "Pricing", "monthly": "Monthly", "annual": "Annual (save 15%)", "per_month": "/ mo", "per_year": "/ yr",
          "faq": "FAQ", "reviews": "Customer reviews", "trial": "Start a trial",
          "f.name": "Name", "f.email": "Email", "f.company": "Company", "f.submit": "Request trial",
          "err.name": "Name is required", "err.email": "A valid email address is required", "err.company": "Company is required",
          "receipt.head": "Receipt: ", "receipt.tail": " (thanks, we will contact you within one business day)",
          "quota": "Quotas", "faq.q": "Search the FAQ", "save": "You save"}
    return {"zh": zh, "en": en}

def main():
    sp = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
    if sp["scene"] == "saas":
        data = gen_saas(sp)
    else:
        data = gen_dining(sp)
    p1 = os.path.join(ROOT, "data.json")
    with open(p1, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    n2 = 0
    if sp["scene"] == "saas" and sp["diff"] in ("hard", "expert"):
        d = i18n_dict_saas(sp)
        p2 = os.path.join(ROOT, "reference", "i18n.js")
        with open(p2, "w", encoding="utf-8", newline="\n") as f:
            f.write("window.SITE = " + json.dumps(d, ensure_ascii=False, indent=1) + ";\n")
        n2 = os.path.getsize(p2)
    print("gen ok data.json=%d 条 i18n.js=%d 字节" % (len(data.get("plans", data.get("dishes", []))), n2))

if __name__ == "__main__":
    main()
