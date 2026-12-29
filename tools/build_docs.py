# -*- coding: utf-8 -*-
"""build_docs.py — 从 verify 日志生成 docs/ACCEPTANCE.md / VERIFICATION_MATRIX.md / DATA_PROVENANCE.md"""
import os, sys, json, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIFF_ZH = {"medium": "中等", "hard": "困难", "expert": "专家"}
SCENE_ZH = {"saas": "SaaS 落地页", "dining": "餐饮点餐"}

ACS = [
    ("AC1", "一道完整的「%(scene)s·Visual Coding 网站开发·%(d)s」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。",
     "路径一：对交付目录逐项断言 brief.md ≥800 字（R1→R3 三轮、功能点 F01~F%(nf)02d 逐个在文中）、data.json 结构完整、rubric.md 24 条 Q-01..Q-24、reference/ 文件非空、wireframes/ 三张 PNG ≥5KB；路径二：把包复制到全新临时目录再起服务，四部分在干净目录里逐项复读（磁盘清单与起服务后的复读是两条各自独立的依据）。"
     "压边界：brief.md 字数下限 800（本包实测见输出行）、rubric 行数恰为 24、data.json 计数恰为 3 档套餐+6 条 FAQ+8 条评价（餐饮类为 24 道菜）、单张 PNG 下限 5120 字节。"
     "反向对照：把 rubric.md 删掉必须报 V03 红、data.json 删一个字段必须报 V02 红——若删了还是全绿，说明断言没有咬住。"
     "反证：注入 I01（删 rubric.md）与 I02（删字段）必须变红。逐对象：brief/data/rubric/reference/wireframes 五类逐个打印字数、条数、字节数。"),
    ("AC2", "参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。",
     "路径一：把包复制到全新临时目录起 http 服务（python3 标准库），Playwright 真开浏览器读 DOM：http=200、外网请求 0（只有 127.0.0.1）、console 报错 0、375px 视口 scrollWidth ≤ 375、可交互 ≤2000ms，再把 brief.md 的功能点逐条真点一遍；路径二：期望值由 data.json 独立算出（如年付价 =(monthly_fen×12×discount_bp+5000)//10000），与页面 DOM 上的 data-price-fen 比对（data.json 与浏览器 DOM 是两条各自独立的依据）。"
     "压边界：scrollWidth 上限 375、可交互上限 2000ms、%(edge)s。"
     "反向对照：非法邮箱必须被阻断（#receipt 仍 hidden）且合法提交必须出现回执号 TR-20260302-0001，否则「一律拒绝」也能让阻断断言全绿。"
     "反证：变异 M01（年付换算翻倍）必须报 V13 红、M03（删邮箱校验）必须报 V16 红。逐对象：%(perobj)s 逐个打印。"),
    ("AC3", "rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件。",
     "路径一：解析 rubric.md 表格 24 行 × 5 列（编号/类型/阈值/判定方法/是或否）；路径二：由包内独立的手写期望表（docs/EXPECTED_RUBRIC.json，不读 rubric.md 生成、内容为 24 行与视觉6/功能12/定量6 的字面量）与解析结果逐条比对——一条是 rubric.md 解析出来的，一条是手写常量，两条依据各自独立。"
     "压边界：行数恰为 24、类型分布恰为 视觉 6 / 功能 12 / 定量 6、是否列只允许「是」或「否」两种取值、阈值列每条必须含数字。"
     "反向对照：把某条的是否列写成「或许」必须报 V25 红；把阈值列的数字删掉必须报 V26 红——否则「恒判是」也能过。"
     "反证：注入 I01（删 rubric.md）必须报 V03/V22 红。逐对象：24 条 Q-01..Q-24 逐行打印类型与阈值。"),
    ("AC4", "附素材来源与授权说明（覆盖训练并允许改写）。",
     "路径一：SOURCES.md 逐条列 4 个素材（data.json + 3 张线框 PNG），每条含 训练 与 改写 两词，并对 4 个文件重算 sha256 与文档里记的逐位比对；路径二：正则扫 SOURCES.md/brief.md/README.md/BUILD.md 的外链，除 127.0.0.1 本机地址外必须为 0（SOURCES.md 的声明与磁盘文件的哈希是两条各自独立的依据）。"
     "压边界：素材恰为 4 个、授权两词必须都出现、sha256 恰为 64 位十六进制且逐位相等、外部链接上限 0。"
     "反向对照：改掉一位 sha 必须报 V31 红；加一条外链必须报 V32 红。反证：注入 I03（SOURCES.md 改一位 sha）必须报 V31 红。"
     "逐对象：4 个素材逐个打印文件名与哈希比对结果。"),
    ("AC5", "属指定场景与题型，不与其他单重复。",
     "路径一：metadata.json 断言 code=%(code)s（五位前导零原样）、scene=%(scene)s、type=Visual Coding 网站开发、rubric_count=24；路径二：本单关键词集合与 neighbors.json 里其余同场景单的关键词集合求交集，必须为空（metadata.json 与 neighbors.json 是两条各自独立的依据）。"
     "压边界：code 必须是五位且前导零不能丢、keywords 至少 3 个、交集上限 0。"
     "反向对照：把 scene 改成别的词必须报 V33 红；把关键词写成与邻单相同必须报 V34 红。反证：变异 M06 改错一处必须变红。"
     "逐对象：场景 / 题型 / 题号 / 关键词交集 四项逐个打印。"),
]

FEATS_S = "F01 首屏 CTA 滚到定价、F02 三档套餐按 data.json 渲染、F03 月付/年付整数分换算、F04 FAQ 一次只开一条、F05 表单必填与邮箱校验、F06 回执号 TR-20260302-0001 递增、F07 评价 8 条、F08 375px 无横滚"
FEATS_H = FEATS_S + "、F09 双语 h1 变英文、F10 URL 状态刷新不丢、F11 键盘焦点顺序"
FEATS_X = FEATS_H + "、F12 配额对比表 4 行 × 3 档、F13 年付省额徽标、F14 FAQ 关键字搜索"
FEATS_D = "F01 分类筛选、F02 菜品 24 道渲染、F03 回车搜索、F04 售罄禁点、F05 同菜加购累加、F06 减号、F07 整数分合计与满减、F08 桌号下拉、F09 空车禁提交、F10 订单号 ORD-20260302-0001 递增、F11 订单记录、F12 375px 无横滚"


def read(p):
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    return ""


def lines_for(log, ac):
    return [l for l in log.splitlines() if l.startswith("[PASS] [%s]" % ac) or l.startswith("[FAIL] [%s]" % ac)]


def main():
    sp = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
    win = read(os.path.join(ROOT, "docs", "verify_win.log"))
    ubu = read(os.path.join(ROOT, "docs", "verify_ubuntu.log"))
    src = win or ubu
    d = DIFF_ZH[sp["diff"]]
    sc = SCENE_ZH[sp["scene"]]
    if sp["scene"] == "dining":
        nf = 12
    elif sp["diff"] == "expert":
        nf = 14
    elif sp["diff"] == "hard":
        nf = 11
    else:
        nf = 8
    feats = FEATS_D if sp["scene"] == "dining" else (FEATS_X if sp["diff"] == "expert" else (FEATS_H if sp["diff"] == "hard" else FEATS_S))
    perobj = ("3 档套餐各自的 data-price-fen 与 8 条评价姓名" if sp["scene"] == "saas" else "24 道菜的名称与价格、3 张售罄卡的 disabled")
    if sp["scene"] == "saas":
        p1 = sp["plans"][1]
        ann1 = (p1[3] * 12 * sp["discount_bp"] + 5000) // 10000
        edge = "年付换算取整 %d 与月价 %d 两个端点、下架/售罄按钮 disabled 必须为 true" % (ann1, p1[3])
    else:
        edge = "满减阈值 %d 分、售罄菜品按钮 disabled 必须为 true" % sp["full_reduction"][0]
    mapping = {"scene": sc, "d": d, "nf": nf, "code": sp["code"], "feats": feats, "perobj": perobj, "edge": edge}

    n_assert = sum(1 for l in src.splitlines() if l.startswith("[PASS]") or l.startswith("[FAIL]"))
    out = ["# 验收说明（ACCEPTANCE）", "",
           "订单编号：%(pid)s · 题号 #%(code)s · %(sc)s · Visual Coding 网站开发 · %(d)s" % dict(pid=sp["pid"], code=sp["code"], sc=sc, d=d), "",
           "【验收证据（四元组）】", ""]
    missing = []
    for ac, ac_txt, how in ACS:
        txt = ac_txt % mapping
        how2 = how % mapping
        ls = lines_for(src, ac)
        out.append("%s 原文：%s" % (ac, txt))
        out.append("判定方式：%s —— %s" % (txt, how2))
        out.append("复核命令：python tools/verify.py    # %d 条断言，逐条 [ACn] 锚点" % n_assert)
        out.append("实际输出原文：")
        if ls:
            out.extend(ls)
        else:
            missing.append(ac)
        out.append("")
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "ACCEPTANCE.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    if sp["scene"] == "saas":
        mutrows = ["| M01 | app.js 年付换算翻倍 | V13 必红 |", "| M02 | app.js FAQ 全展开不再手风琴 | V15 必红 |",
                   "| M03 | app.js 邮箱校验被删 | V16 必红 |", "| M04 | app.js 回执序号恒为 1 | V18 必红 |",
                   "| M05 | app.js 评价只渲染 4 条 | V19 必红 |", "| M06 | app.js 套餐名渲染成 code | V12 必红 |"]
    else:
        mutrows = ["| M01 | app.js 分类筛选失效 | V11 必红 |", "| M02 | app.js 售罄不禁点 | V14 必红 |",
                   "| M03 | app.js 加购不累加 | V15 必红 |", "| M04 | app.js 满减不看阈值 | V17 必红 |",
                   "| M05 | app.js 订单号恒为 0001 | V21 必红 |", "| M06 | app.js 搜索过滤失效 | V13 必红 |"]
    mx = ["# 验证矩阵（AC → 断言编号 → 硬阈值 → 复核命令）", "",
          "| AC | 断言编号 | 硬阈值 | 复核命令 |", "|---|---|---|---|",
          "| AC1 | V01 V02 V03 V04 V05 V35 | brief ≥800 字；data schema 完整；rubric 24 行；reference 非空；PNG ≥5KB；文本文件纯 LF | python tools/verify.py |",
          "| AC2 | V06 V07 V08 V09 V10 V11-V21%s | http=200；外网 0；console 0；scrollWidth≤375；可交互≤2000ms；功能点逐条 | python tools/verify.py |" % (" V36 V37 V38" if sp["diff"] == "expert" else ""),
          "| AC3 | V22 V23 V24 V25 V26 V27 V28 | 24 行×5 列；6/12/6；阈值含数字；是/否；另一正则同数 | python tools/verify.py |",
          "| AC4 | V29 V30 V31 V32 | 4 素材全列；含训练+改写；sha256 逐位；外部链接 0 | python tools/verify.py |",
          "| AC5 | V33 V34 | code/scene/type/24；与相邻单关键词交集=0 | python tools/verify.py |",
          "", "## 变异与注入（故意改坏 → 必须变红）", "",
          "| 编号 | 改坏什么 | 预期结果 |", "|---|---|---|"] + mutrows + [
          "| I01 | 删 rubric.md | V03 必红 |", "| I02 | data.json 删一个字段 | V02 必红 |",
          "| I03 | SOURCES.md 改一位 sha256 | V31 必红 |", "| I04 | 删一张线框 PNG | V05 必红 |",
          "| I05 | README.md 写成 CRLF 字节 | V35 必红 |",
          "", "## 判据有判别力（正向自证）", "",
          "- V12/V13 用 data.json 独立计算期望值（含整数分年付换算），与浏览器 DOM 的 data-price-fen 比对（两路不同源）",
          "- V16 断言非法邮箱被阻断后 #receipt 仍 hidden（反向对照：合法提交 V17 必须出现回执）",
          "- V13 反向对照：切回月付恢复月价（V14 或 V20）",
          ]
    with open(os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(mx) + "\n")

    prov = ["# 数据来源与说明（DATA_PROVENANCE）", "",
            "- 品牌名、套餐、FAQ、评价、菜品、价格全部为**虚构**，由本包 tools/gen.py 从 spec.json 生成（data.json）。",
            "- 3 张线框 PNG 由本包脚本绘制（PIL），不含任何真实截图或第三方素材。",
            "- 代码（reference/ 与 tools/）为原创，零第三方前端库、无 CDN、无外网请求。",
            "- 不含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。",
            "- 素材授权：覆盖 AI 模型训练并允许改写（见 SOURCES.md 每条 sha256）。",
            ""]
    with open(os.path.join(ROOT, "docs", "DATA_PROVENANCE.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(prov) + "\n")

    if missing:
        print("MISSING AC lines:", missing)
        return 1
    print("docs built: ACCEPTANCE.md（5 条 AC 四元组） VERIFICATION_MATRIX.md DATA_PROVENANCE.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
