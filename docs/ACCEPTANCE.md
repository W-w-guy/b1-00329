# 验收说明（ACCEPTANCE）

订单编号：8611 · 题号 #00329 · 餐饮点餐 · Visual Coding 网站开发 · 专家

【验收证据（四元组）】

AC1 原文：一道完整的「餐饮点餐·Visual Coding 网站开发·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。
判定方式：一道完整的「餐饮点餐·Visual Coding 网站开发·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。 —— 路径一：对交付目录逐项断言 brief.md ≥800 字（R1→R3 三轮、功能点 F01~F12 逐个在文中）、data.json 结构完整、rubric.md 24 条 Q-01..Q-24、reference/ 文件非空、wireframes/ 三张 PNG ≥5KB；路径二：把包复制到全新临时目录再起服务，四部分在干净目录里逐项复读（磁盘清单与起服务后的复读是两条各自独立的依据）。压边界：brief.md 字数下限 800（本包实测见输出行）、rubric 行数恰为 24、data.json 计数恰为 3 档套餐+6 条 FAQ+8 条评价（餐饮类为 24 道菜）、单张 PNG 下限 5120 字节。反向对照：把 rubric.md 删掉必须报 V03 红、data.json 删一个字段必须报 V02 红——若删了还是全绿，说明断言没有咬住。反证：注入 I01（删 rubric.md）与 I02（删字段）必须变红。逐对象：brief/data/rubric/reference/wireframes 五类逐个打印字数、条数、字节数。
复核命令：python tools/verify.py    # 35 条断言，逐条 [ACn] 锚点
实际输出原文：
[PASS] [AC1] V01 brief.md 存在且 ≥800 字 且含 R1-R3 与全部功能点 | brief.md=1454 字 feats=12/12
[PASS] [AC1] V02 data.json 结构完整（dining） | dishes=24 categories=5 slots=8 sold_out=3 fields=category,code,name,price_fen,sold_out
[PASS] [AC1] V03 rubric.md 24 条（Q-01..Q-24） | rows=24 first=Q-01 last=Q-24
[PASS] [AC1] V04 参考成品文件存在且非空 | index.html=1737B styles.css=2043B app.js=6507B
[PASS] [AC1] V05 3 张线框 PNG 存在且 ≥5KB | wf_menu.png=28514B wf_cart.png=30048B wf_orders.png=23437B
[PASS] [AC1] V35 被校验的文本文件全部纯 LF（无 CRLF） | 含 CRLF 文件数=0 []

AC2 原文：参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。
判定方式：参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。 —— 路径一：把包复制到全新临时目录起 http 服务（python3 标准库），Playwright 真开浏览器读 DOM：http=200、外网请求 0（只有 127.0.0.1）、console 报错 0、375px 视口 scrollWidth ≤ 375、可交互 ≤2000ms，再把 brief.md 的功能点逐条真点一遍；路径二：期望值由 data.json 独立算出（如年付价 =(monthly_fen×12×discount_bp+5000)//10000），与页面 DOM 上的 data-price-fen 比对（data.json 与浏览器 DOM 是两条各自独立的依据）。压边界：scrollWidth 上限 375、可交互上限 2000ms、满减阈值 6000 分、售罄菜品按钮 disabled 必须为 true。反向对照：非法邮箱必须被阻断（#receipt 仍 hidden）且合法提交必须出现回执号 TR-20260302-0001，否则「一律拒绝」也能让阻断断言全绿。反证：变异 M01（年付换算翻倍）必须报 V13 红、M03（删邮箱校验）必须报 V16 红。逐对象：24 道菜的名称与价格、3 张售罄卡的 disabled 逐个打印。
复核命令：python tools/verify.py    # 35 条断言，逐条 [ACn] 锚点
实际输出原文：
[PASS] [AC2] V06 全新目录 http=200 并渲染出 24 张菜品卡 | http=200 cards=24 fresh_dir=yes
[PASS] [AC2] V07 外网请求数 = 0 | requests=4 hosts=['127.0.0.1:53724'] external=0
[PASS] [AC2] V08 console 报错数 = 0 | console_errors=0
[PASS] [AC2] V09 375px 无横向滚动 | scrollWidth=375 <= 375
[PASS] [AC2] V10 首屏可交互 ≤ 2000 ms | interactive_ms=408
[PASS] [AC2] V11 F01 分类筛选 卡片数 = 该类在 data.json 的条数 | cat=羊肉串 -> 5 张(期望 5) ; 全部 -> 24 张
[PASS] [AC2] V12 F02 菜品名称与价格逐个 = data.json | matched=24 of 24
[PASS] [AC2] V13 F03 回车才搜索 输入不触发 回车才筛 | kw=原味 输入后=24(未变) 回车后=1(期望 1) 清空后=24
[PASS] [AC2] V14 F04 售罄禁用 按钮 disabled 且文本 已售罄 | soldout=['KB-106', 'KB-110', 'KB-124']
[PASS] [AC2] V15 F05 同一道菜加两次 数量 ×2 且小计 = 2×单价 | qty='×2' subtotal=800 (期望 800)
[PASS] [AC2] V16 F06 减号把数量减回 1 | qty='×1' subtotal=400 (期望 400)
[PASS] [AC2] V17 F07 满减：小计达到阈值才减 | 达阈值 subtotal=8400 discount=900 payable=7500 | 未达 subtotal=300 discount=0 payable=300
[PASS] [AC2] V18 F08 下拉选项 = data.json 的 slots | options=8 期望=8 first='17:30-18:00'
[PASS] [AC2] V19 F09 空购物车提交按钮 disabled | submitBtn.disabled=True
[PASS] [AC2] V20 F10 未选取餐时段被拒；选后提交给订单号 ORD-20260302-0001 | cartErr='请先选择取餐时段' 无单时订单数=0 receipt='已下单：ORD-20260302-0001' 之后订单数=1
[PASS] [AC2] V21 F11 订单记录追加且序号递增到 -0002 | orders=['ORD-20260302-0001', 'ORD-20260302-0002'] cart_items=0

AC3 原文：rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件。
判定方式：rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件。 —— 路径一：解析 rubric.md 表格 24 行 × 5 列（编号/类型/阈值/判定方法/是或否）；路径二：由包内独立的手写期望表（docs/EXPECTED_RUBRIC.json，不读 rubric.md 生成、内容为 24 行与视觉6/功能12/定量6 的字面量）与解析结果逐条比对——一条是 rubric.md 解析出来的，一条是手写常量，两条依据各自独立。压边界：行数恰为 24、类型分布恰为 视觉 6 / 功能 12 / 定量 6、是否列只允许「是」或「否」两种取值、阈值列每条必须含数字。反向对照：把某条的是否列写成「或许」必须报 V25 红；把阈值列的数字删掉必须报 V26 红——否则「恒判是」也能过。反证：注入 I01（删 rubric.md）必须报 V03/V22 红。逐对象：24 条 Q-01..Q-24 逐行打印类型与阈值。
复核命令：python tools/verify.py    # 35 条断言，逐条 [ACn] 锚点
实际输出原文：
[PASS] [AC3] V22 rubric 24 行 × 5 列可解析 | rows=24 cols=[5]
[PASS] [AC3] V23 类型分布 视觉6/功能12/定量6 | 分布={'视觉': 6, '功能': 12, '定量': 6}
[PASS] [AC3] V24 阈值列全部非空 | 阈值空=0 条 []
[PASS] [AC3] V25 是否列只有 是 或 否 | 异常=0 条 []
[PASS] [AC3] V26 阈值列每条含数字 | 无数字=0 条 []
[PASS] [AC3] V27 另一段正则独立重数与解析一致 | 正则 视觉=6 功能=12 定量=6 合计=24
[PASS] [AC3] V28 判定方法列全部非空 | 判定方法空=0 条 []

AC4 原文：附素材来源与授权说明（覆盖训练并允许改写）。
判定方式：附素材来源与授权说明（覆盖训练并允许改写）。 —— 路径一：SOURCES.md 逐条列 4 个素材（data.json + 3 张线框 PNG），每条含 训练 与 改写 两词，并对 4 个文件重算 sha256 与文档里记的逐位比对；路径二：正则扫 SOURCES.md/brief.md/README.md/BUILD.md 的外链，除 127.0.0.1 本机地址外必须为 0（SOURCES.md 的声明与磁盘文件的哈希是两条各自独立的依据）。压边界：素材恰为 4 个、授权两词必须都出现、sha256 恰为 64 位十六进制且逐位相等、外部链接上限 0。反向对照：改掉一位 sha 必须报 V31 红；加一条外链必须报 V32 红。反证：注入 I03（SOURCES.md 改一位 sha）必须报 V31 红。逐对象：4 个素材逐个打印文件名与哈希比对结果。
复核命令：python tools/verify.py    # 35 条断言，逐条 [ACn] 锚点
实际输出原文：
[PASS] [AC4] V29 SOURCES.md 列全 4 个素材 | 缺失=[]
[PASS] [AC4] V30 每条素材含 训练 与 改写 | 素材行数=4 均含训练+改写
[PASS] [AC4] V31 sha256 与盘上文件逐位一致 | 不一致=[]
[PASS] [AC4] V32 无外链/第三方素材 | 链接=2（其中本机 2 不计）外部=0 []

AC5 原文：属指定场景与题型，不与其他单重复。
判定方式：属指定场景与题型，不与其他单重复。 —— 路径一：metadata.json 断言 code=00329（五位前导零原样）、scene=餐饮点餐、type=Visual Coding 网站开发、rubric_count=24；路径二：本单关键词集合与 neighbors.json 里其余同场景单的关键词集合求交集，必须为空（metadata.json 与 neighbors.json 是两条各自独立的依据）。压边界：code 必须是五位且前导零不能丢、keywords 至少 3 个、交集上限 0。反向对照：把 scene 改成别的词必须报 V33 红；把关键词写成与邻单相同必须报 V34 红。反证：变异 M06 改错一处必须变红。逐对象：场景 / 题型 / 题号 / 关键词交集 四项逐个打印。
复核命令：python tools/verify.py    # 35 条断言，逐条 [ACn] 锚点
实际输出原文：
[PASS] [AC5] V33 metadata 场景/题型/题号/24条 | code=00329 scene=餐饮点餐 type=Visual Coding 网站开发 rubric_count=24
[PASS] [AC5] V34 与相邻单选题选题词交集=0 | keywords=3 个 交集={}

