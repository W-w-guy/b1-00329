# 验证矩阵（AC → 断言编号 → 硬阈值 → 复核命令）

| AC | 断言编号 | 硬阈值 | 复核命令 |
|---|---|---|---|
| AC1 | V01 V02 V03 V04 V05 V35 | brief ≥800 字；data schema 完整；rubric 24 行；reference 非空；PNG ≥5KB；文本文件纯 LF | python tools/verify.py |
| AC2 | V06 V07 V08 V09 V10 V11-V21 V36 V37 V38 | http=200；外网 0；console 0；scrollWidth≤375；可交互≤2000ms；功能点逐条 | python tools/verify.py |
| AC3 | V22 V23 V24 V25 V26 V27 V28 | 24 行×5 列；6/12/6；阈值含数字；是/否；另一正则同数 | python tools/verify.py |
| AC4 | V29 V30 V31 V32 | 4 素材全列；含训练+改写；sha256 逐位；外部链接 0 | python tools/verify.py |
| AC5 | V33 V34 | code/scene/type/24；与相邻单关键词交集=0 | python tools/verify.py |

## 变异与注入（故意改坏 → 必须变红）

| 编号 | 改坏什么 | 预期结果 |
|---|---|---|
| M01 | app.js 分类筛选失效 | V11 必红 |
| M02 | app.js 售罄不禁点 | V14 必红 |
| M03 | app.js 加购不累加 | V15 必红 |
| M04 | app.js 满减不看阈值 | V17 必红 |
| M05 | app.js 订单号恒为 0001 | V21 必红 |
| M06 | app.js 搜索过滤失效 | V13 必红 |
| I01 | 删 rubric.md | V03 必红 |
| I02 | data.json 删一个字段 | V02 必红 |
| I03 | SOURCES.md 改一位 sha256 | V31 必红 |
| I04 | 删一张线框 PNG | V05 必红 |
| I05 | README.md 写成 CRLF 字节 | V35 必红 |

## 判据有判别力（正向自证）

- V12/V13 用 data.json 独立计算期望值（含整数分年付换算），与浏览器 DOM 的 data-price-fen 比对（两路不同源）
- V16 断言非法邮箱被阻断后 #receipt 仍 hidden（反向对照：合法提交 V17 必须出现回执）
- V13 反向对照：切回月付恢复月价（V14 或 V20）
