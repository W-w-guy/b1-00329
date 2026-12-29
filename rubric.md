# 验收 rubric（24 条）

| 编号 | 类型 | 阈值 | 判定方法 | 是或否 |
|---|---|---|---|---|
| Q-01 | 视觉 | 正文对比度 ≥ 4.5:1 | 取页面 3 处正文文本按 WCAG 相对亮度公式算对比度，最低值 ≥ 4.5 | 是 |
| Q-02 | 视觉 | 375px 视口无横向滚动 | 375px 视口下读 scrollWidth ≤ 375 | 是 |
| Q-03 | 视觉 | 菜品卡 24 张 | 全部时读 #dishList .dish 数量 = 24 | 是 |
| Q-04 | 视觉 | 分类按钮 = 全部 + 5 类 = 6 个 | 读 #cats .cat-btn 数量 = 6 | 是 |
| Q-05 | 视觉 | 售罄菜品带 soldout 类（24 道里 3 道） | 读 sold_out=true 的卡共 3 张，className 均含 soldout | 是 |
| Q-06 | 视觉 | 控件高度 ≥ 32px | 读 #q / #slotSel / #submitBtn 的 boundingBox 高度，各 ≥ 32 | 是 |
| Q-07 | 功能 | F01 分类筛选：卡片数 = 该类在 data.json 的条数 | 点 .cat-btn[data-cat=某类]，数 #dishList .dish 与 data.json 该分类条数比对 | 是 |
| Q-08 | 功能 | F02 菜品名称与价格逐个 = data.json | 逐卡读 .dish-name 与 .dish-price，与 data.json 的 name / price_fen 比对 | 是 |
| Q-09 | 功能 | F03 回车才搜索 | 填关键字后卡片数不变，按 Enter 后 = data.json 里名称含该关键字的条数 | 是 |
| Q-10 | 功能 | F04 售罄禁用 | 所有 sold_out=true 的 .add 按钮 disabled=true 且文本 已售罄；未售罄的可用 | 是 |
| Q-11 | 功能 | F05 同一道菜加两次 → 数量 ×2 且小计 = 2×单价 | 连点两次 .add，读 .ci-qty 与 #subtotal data-fen | 是 |
| Q-12 | 功能 | F06 减号把数量减回 1 | 点 .minus 一次，读 .ci-qty = ×1 与 #subtotal data-fen = 单价 | 是 |
| Q-13 | 功能 | F07 满减：小计达到阈值才减 | 小计 ≥ threshold_fen 时 #discount data-fen = cut_fen；低于时 = 0 | 是 |
| Q-14 | 功能 | F08 下拉选项 = data.json 的 slots | 读 #slotSel option 数量与 data.json slots 的条数一致且文本逐项相同 | 是 |
| Q-15 | 功能 | F09 空购物车提交按钮 disabled | 未加菜时读 #submitBtn.disabled = true | 是 |
| Q-16 | 功能 | F10 未选取餐时段时提交被拒 | 加菜后不选取餐时段点 #submitBtn： #cartErr 非空且 #orderList 仍为 0 条 | 是 |
| Q-17 | 功能 | F10 选取餐时段后提交给订单号 ORD-20260302-0001 | 选一个取餐时段后点提交，读 #orderReceipt 含 ORD-20260302-0001 | 是 |
| Q-18 | 功能 | F11 订单记录追加且序号递增到 -0002 | 再加菜、选取餐时段、提交，读 #orderList 第 2 条 data-order = ORD-20260302-0002 | 是 |
| Q-19 | 定量 | 小计 = Σ 单价（分）× 数量（3 道菜验证） | 用 data.json 的 price_fen × 数量独立算一遍，与 #subtotal data-fen 比对 | 是 |
| Q-20 | 定量 | 应付 = 小计 − 满减，差额 ≥ 0 | 读 #payable data-fen = 小计 − 满减 且 ≥ 0 | 是 |
| Q-21 | 定量 | 首屏可交互 ≤ 2000 ms | 从 goto 到 #dishList .dish 出现，计时 ≤ 2000ms | 是 |
| Q-22 | 定量 | console 报错数 = 0 | 监听 console error 与 pageerror，计数 = 0 | 是 |
| Q-23 | 定量 | 24 道菜 5 类且售罄 3 道 | data.json 计数：dishes=24、categories=5、sold_out=true 共 3 | 是 |
| Q-24 | 定量 | 375px 视口 scrollWidth ≤ 375 | 375px 视口下读 scrollWidth，必须 ≤ 375 | 是 |
