# r49z-60 交接：渐隐锚点数 4/8/16 + 方向归 1

日期：2026-12-08　提交：本地 `6c581c5` → 远端 API 提交 `1e441b6`（`tools/push-via-api.py` 会重写 SHA）
线上核验：`python tools/verify-live.py` → **6/6 PASS**
- `docs/index.html` 线上 1,203,381 B / 本地 1,203,381 B
- `docs/使用说明.html` 线上 209,267 B / 本地 209,267 B

主程序 SHA256（三副本一致）：`5B1D3EBA2D30880B680B48EC7DFA7A6161C90BDDBA3C09427D49F25154651C66`

---

## 一、这一轮做了什么

### 1. 锚点数 4 / 8 / 16 可选

- 新增全局状态 `habitat.featherDirs`（默认 8，只接受 4 / 8 / 16）。
- `featherFP(obj, make)` 不再写死 8 项，改成 `new Array(featherDirs()).fill(1)`；`featherWAt` 本来就按 `fp.length` 泛化，直接复用。
- 手柄生成：孔洞 `islandFA`、缺口 `notchFA` 都按 `(featherFP(obj,true)||[]).length` 出点，角度 = `bi * 2π / n`（原来固定 `bi * π / 4`）。
- 拖动写值 `bi % fp.length` 原就泛化，未改。
- UI：`#habFeatherDirs` 下拉（4 / 8 / 16 个方向）+ 文案 `#habFeatherEditTxt` 跟着数字走；换数量时调 `resampleAllFP(n)` 把**所有块、所有格**里带 `fp` 的孔 / 缺口按原宽窄双线性重采样（不是清零），并 `pushUndo('渐隐锚点数')`。
- 持久化：`export` 三处（11695 / 17648 / 18353 行附近）都带 `featherDirs`；两条读档分支都恢复，其中真正走的那条（`habitat.featherGain` 大括号分支内）还会调 `syncFeatherDirsUI()` 同步下拉与文案。**注意**：上一版 `featherDirs` 只补在第一条读档分支，实测导入后 UI 不变——这是这轮抓到的真 bug，已修。

### 2. 方向归 1（两种粒度）

- **整格**：`#habFeatherReset`「方向归 1」按钮，只清**当前编辑这一格**里所有 islands / notches 的 `fp`（`delete o.fp`，即回到各向同宽），`pushUndo('渐隐方向归 1')` 后可撤销；「渐隐总控」与基准 `feather` 不动。无编辑格 / 无自定义形状 / 本来就没有 `fp` 时给对应 toast，不静默。
- **单方向**：同一 `islandFA` / `notchFA` 锚点 **420 ms 内连点两次** → 仅 `fp[bi % len] = 1`，孔的位置、尺寸、基准宽度都不动；`pushUndo('渐隐方向归 1')` 后可撤销。
  - 实现放在 pointerdown 的 `if (hit)` 之前，用 `habitat.__faTap` 记 `kind:i:bi` 与时间戳；命中时设 `habitat.__faResetAt`，并用 **capture 阶段** 的 `window dblclick` 监听 + `stopPropagation` 屏蔽同一次双击触发的「画线收尾」与「图层选择」。
  - 合成 `PointerEvent` 打不中锚点（实测 fp 不变），**必须用真实鼠标**（`page.mouse.down/up` 两次）才能触发。

---

## 二、实测（本地 file:// 与 http://127.0.0.1:8123 两份，1700×1080 / 900×620）

| 项目 | 结果 |
|---|---|
| 锚点数 8 → 4 | `fp [1,1,2.6,1,1,1,0.6,1]` → `[1,2.6,1,0.6]`；`#habFeatherDirs` = 4；文案「渐隐方向锚点（4 个点）」；`islandFA` 手柄 4 个 |
| 4 → 16 | `[1,1.25,1.8,2.35,2.6,2.35,1.8,1.25,1,0.94,0.8,0.66,0.6,0.66,0.8,0.94]`，16 个手柄 |
| 16 → 8 | `[1,1.8,2.6,1.8,1,0.8,0.6,0.8]`（平滑插值，形状保留，非清零） |
| 双击单个方向（8 向，idx2=2.2） | `[1,1,2.2,1,1,1,0.6,1]` → `[1,1,1,1,1,1,0.6,1]`；块 200×200 未变；`feather` 仍 26；toast「这个方向已归 1。」 |
| Ctrl+Z（`H.undoStep()`） | 回到 `[1,1,2.2,1,1,1,0.6,1]` |
| 「方向归 1」按钮 | `[1,2.4,1.6,1,0.5,1,1,1]` → `fp` 变 `undefined`；toast「这一格 1 个孔 / 缺口的方向倍率都归 1 了。」；`pushUndo` 后撤销恢复到原数组 |
| 导出 | `H.export().featherDirs` = 4（UI 选 4 时） |
| 导入 | 选 4 → 导入 `featherDirs:16` 的文档 → 下拉 16、文案「16 个点」、导出 16，全部同步 |

`check-js.py docs/index.html`：**blocks 13 / bad 0**

图片（`C:\Users\54364\AppData\Local\Temp\shots\`）：
- `r60-16dir-before.png`：16 向、fp 非均匀（右宽上窄）的环
- `r60-16dir-after-reset.png`：同块点「方向归 1」后，整圈一样宽
- `feather-dirs16-zoom.png`、`feather-dirs16.png`：16 个锚点的局部

---

## 三、环境坑（这轮新增，很重要）

1. **`page.screenshot` / 元素截图在这个浏览器会话里全废**：报 `waiting for element to be stable` / `disabled all CSS animations` 后超时，把 rAF 换掉反而更死。同一页面 `evaluate` 从 2 ms 劣化到 **20.8 s**，说明主线程被持续重绘压住。
2. 解法：**用 canvas 合成 + 本地接收器落盘**。
   - 把 `habBg / habLeaves / habMist / habWorld / habDepth / habSnapOverlay / habRecOverlay43 / habRecOverlay` 依次 `drawImage` 到一张 canvas，再按块心裁剪、2× 放大；
   - `toDataURL('image/png')` 后 `fetch('http://127.0.0.1:8124/save')` POST 给 `C:\Users\54364\AppData\Local\Temp\save_rx.py`（CORS 全开，写 `Temp\shots`）。
   - 脚本：`C:\Users\54364\AppData\Local\Temp\save_rx.py`。
3. 本地 `file://` 打开 1.1 MB 单文件时，`page.goto(..., waitUntil:'domcontentloaded')` 会 30 s 超时，但页面其实已加载；改用 `waitUntil:'commit'` + 等 5–6 s。
4. 带 `beforeunload` 的页面 reload 会弹确认框，`page.on('dialog', d=>d.accept())` 与 `browser_handle_dialog` 都要备着。
5. 合成 `PointerEvent` 打不中 `islandFA`（fp 不变），**真实 `page.mouse` 才生效**；端点用 `H.handles()` 的 x/y（世界坐标）+ `H.toClient(x,y)`。
6. `H.pushUndo()` 是公开的，撤销测试要先手动打一个快照，否则撤回到的是更早的状态。

---

## 四、改动的文件与补丁脚本（`C:\Users\54364\AppData\Local\Temp\`）

- `pz_r49z60a.py`：状态 `featherDirs`、`featherFP` 泛化、`resampleAllFP`、手柄循环按 `fp.length`、UI（下拉 + 归 1 按钮 + 文案 span）、绑定、双击归 1、dblclick 屏蔽、导出/导入字段。
- `pz_r49z60b.py`：`syncFeatherDirsUI()` 提为全局函数并接在第一条读档分支。
- `pz_r49z60c.py`：**真正走的读档分支**（`featherGain` 大括号那段）恢复 `featherDirs` 并同步 UI。
- `pz_help_r49z60.py`：说明书 `s45` 标题改 `r49z-59/60`、② 段补 4/8/16、锚点排布说明、新增「④ 调歪了怎么回 1」（双击 / 按钮 / 撤销 / 重采样）、总控与锚点数随工程保存、⑤ 自己验一遍加 3 条；页脚 `r49z-60`。说明书改前备份：`使用说明_r49z59_backup.html`（209,267 B）。
- 说明书标签配平：section 46/46、ul 91/91、div 50/50、table 60/60、tr 375/375、td 729/729、th 139/139、p 146/146、h2 46/46、h3 159/159、li 388/388。

---

## 五、没验 / 待拍板

- **缺口（notch）方向锚点只做了代码路径一致**（同一套 `npn` 循环与 `featherFP`），没有在真实缺口上抓一遍手柄数——缺口的形状要走 `notchCurveOf` / `notchPts`，构造成本高。
- 4 向、16 向下的**拖动写值**只验到「手柄数与写值索引对得上」，没有逐个方向拖一遍。
- 视觉验收图是 canvas 合成图（不含右侧面板），面板上的下拉 / 按钮只做了 DOM 与读数断言。
- 若要再加「锚点数任意 N」，只需放开 `featherDirs()` 的白名单并把下拉换成数字输入；`featherWAt` 与手柄循环都不用动。
