# r49z-61 交接：失效归因、跳时间提速、拖动预览开关

日期：2026-12-08　仓库：`H:\tool\silkworm-trajectory`　版本标记：r49z-61

## 一、这一轮先说结论

1. **「截图失效 / 页面 evaluate 变慢」不是页面 bug**：是 Playwright/Chromium 长会话衰减。同一个浏览器里开了多个重型标签页跑了很久之后，`page.screenshot`、连 CDP `Page.captureScreenshot`（含 `fromSurface:false`）、甚至 `data:text/html,<h1>hello</h1>` 这种静态页的截图，全部本地 8 秒超时；`browser_close` 关掉浏览器再开，同一页截图立刻 74 ms 返回。页面自身的加载（dcl 260 ms / load 274 ms）、空闲 CPU（8 秒空闲 TaskDuration 0.086 s）、播放帧率都正常。
2. **真正的性能瓶颈在「跳时间」而不是播放**：100 块（10×10、单块 110、worms 6）实测播放中位 **6.1 ms/帧（≈164 fps）**；而 `seekTo(t)` 原来是从 0 秒一步步 0.05 s 推进到目标，成本随时间线性上涨。
3. 本轮把这个 O(t) 空转去掉，并加了「拖动时实时预览」开关。

## 二、改了什么（6 处，全在 docs/index.html）

| # | 位置 | 改动 |
|---|---|---|
| P1 | `seekTo()` | ① 同一目标点重复 seek（滑条 `input` 去抖后 `change`/`pointerup` 又各来一次）只算一次；② **场地里没有正在爬的实测蚕时跳过 0.05 s 步进循环** —— 织块进度本来就只由 `simTime` 求值（`step()` 里就是 `a.u = unitProgressAt(a, habitat.simTime)`），那一圈步进对织块完全是空转 |
| P2 | 读档分支 | `habitat.__seekT = null`，换工程后同一点也要重算 |
| P3/P4 | 双击屏蔽 | 归 1 后原来是「700 ms 内一律吞掉 dblclick」，改成**只吞引发归 1 的那一次**；时间窗会把紧接着的正常双击（双击进另一块编辑、双击封闭轮廓）一起吃掉 |
| P5 | 「渐隐方向锚点」开关 | 关闭时清 `__faTap`，不继承 420 ms 内的半次点击 |
| P6 | 播放条 + `bindTimeSlider()` + `frame()` | 新增「**拖动时实时预览**」勾选框，**默认不勾**：拖动中画布停在上一帧（读数/时钟照常跟手），松手立刻出图；勾上＝老行为 |

## 三、实测数字（同一台机器，1700×1080，canvas 1165×734）

跳时间（100 块）：

| 目标时刻 | r49z-60 | r49z-61 | 倍数 |
|---|---|---|---|
| 30 s | 8.8 ms | 0.6 ms | 15× |
| 120 s | 22.3 ms | 0.8 ms | 28× |
| 443 s（全长） | 78.3 ms | 0.7 ms | 112× |

正确性核验：同一场景下 r60 与 r61 在 t = 12.5 / 37.3 / 120.7 / 300.1 逐块 `u` 值（100 个，round 5 位）哈希**完全一致**（-539820752 / 782647028 / 1103415356 / 1511058168），即跳时间结果与原来一模一样。

有蚕在爬的场景：`step` 循环照旧（seek 20 s = 8.7 ms、60 s = 13.9 ms，仍随时间长），观感不变。

拖动滑条（12 格、真鼠标拖动、PerformanceObserver longtask）：

- 勾「实时预览」+ 冷缓存：long task 2061 ms + 458 ms（合计 2519 ms）
- 不勾（默认）+ 冷缓存：拖动过程中 0 个 long task，松手一次性 2176 ms（＝那一次必烤的整场位图）

## 四、还没解决的（下一轮候选，别盲改）

**「跳到一个没烤过的时刻」的第一帧仍然很贵**：100 块、t≈390 s（丝已织满）实测单帧 1.5–2.5 s。CDP profile 证据：这一帧里 `stroke` 6689 次、`quadraticCurveTo` **220 万**次（≈100 块 × 22k 控制点）＝整场位图重烤；第二帧只要 2–3 ms（纯 `drawImage`）。

想压下去得动位图缓存策略：给每块留一张「上一张位图」当占位（按新进度裁源图贴上），单帧最多重烤 N 块，其余交给已有的 `weaveRasterSchedule()` 补帧链一点点补清楚。注意 `content.__rmap` 目前看不出来挂在哪个对象上（探针里缓存 content 的 `__rmap` 是 undefined），动手前先确认位图表到底存在哪个对象上，否则占位图会永远命中不到。

## 五、环境坑（复现时注意）

- Playwright 截图只能落在 `C:\Users\54364\AppData\Local\Doubao\User Data\Default\sandbox_envs_dir\envs\27abae98-f092-4f29-ab96-78dbcd35947d\` 下，再用 PowerShell 复制出来。
- `file://` 页面带 `beforeunload`，`page.goto` 会弹框；`http://127.0.0.1:8125` 静态服务同样有，需要 `browser_handle_dialog accept`。1.2 MB 单文件用 `waitUntil:'commit'` + 等 2–3 s 更稳。
- `H.addWeave({x,y,...})` 的 x/y 会被吸附放置规则改写（实测多个块会叠在同一处）。要摆场景请**直接改 `H.agents()` 里的活对象**再 `H.repaint()`。
- 点画布手柄必须用**真实 `page.mouse`**，且要先 `scrollIntoView({block:'center'})` —— 坐标在视口外时点击静默无效（这一轮踩了两次，误判成「切块坏了」）。

## 六、验收清单（本轮已过）

- `python tools/check-js.py docs/index.html` → `blocks 13 / bad 0`
- 三副本逐字节一致：`docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`，1,206,323 B，SHA256 `0160A82A…`
- 双指锚点：归 1 生效（`fp[2]` 2.4 → 1，其余不动）；归 1 后立刻双击另一块能正常切过去（wv-1 → wv-2）
- 滑条松手必出图：拖动中画布 URL 长度不变（55698），松手后 116614，和直接 seek 到同一时刻的 116594 一致
- 说明书 `docs/使用说明.html`：新增「拖时间滑条会卡一下」问答，页脚改 r49z-61
