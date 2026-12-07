# 交接给 Cursor · silkworm-trajectory（截至 r49z-44，2026-12-07）

> **已过期作简报。** 当前接手读 `CURSOR_HANDOFF_r49z53.md`（r49z-52 孔洞修复；仓库/发布流程仍见 r49z51）。本文只当 r49z-44 当时的发布流程备份。
> 这份是「接手就用」的现状简报，不是编年史。历次改动细节在两份长文档里（见第 9 节），需要考古时再翻。
> 读完这份你就能：改代码 → 同步三副本 → 更新说明书 → 发布 → 线上逐字节核验。

## 1. 一句话现状

`H:\tool\silkworm-trajectory` 是一个**单文件网页工具**：蚕丝轨迹描图器（画曲线 → 生成真丝质感丝线）+ 内嵌的「数字蚕室 Digital Habitat」（把丝铺进织网单元、编组排缝、模拟生长、导出图片/视频）。全部逻辑在 `docs/index.html` 一个 1,058,191 B 的 HTML 里，无构建、无依赖、直接开就能用，通过 GitHub Pages 发布。

当前线上版本 **r49z-43**（主程序）+ 说明书 **r49z-44**（瘦身后）。

## 2. 仓库 / 地址 / 三副本

| 项 | 值 |
|---|---|
| 本地仓库 | `H:\tool\silkworm-trajectory` |
| 远端 | `https://github.com/yuculikedogandfish-droid/silkworm-trajectory.git` |
| 线上主页 | `https://yuculikedogandfish-droid.github.io/silkworm-trajectory/` |
| 说明书 | `.../使用说明.html`（URL 编码：`%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E.html`） |
| 当前 HEAD | `18cff09` |
| 当前提交链（近 6） | `18cff09` → `a8950c6`(r49z-44) → `eaa9d72`(r49z-43) → `e9db2b1`(r49z-42) → `35280e0`(r49z-41) → `5eb7788`(r49z-40) |

**三副本必须逐字节一致**（同一份文件放在三个路径，给不同入口用）：

```
docs\index.html                    ← 唯一源文件，改这个
editor\silkworm-tracer.html        ← 复制品
editor\蚕轨迹描图器.html            ← 复制品
```

同步命令：

```powershell
cd H:\tool\silkworm-trajectory
Copy-Item docs\index.html editor\silkworm-tracer.html -Force
Copy-Item docs\index.html "editor\蚕轨迹描图器.html" -Force
Get-FileHash docs\index.html, editor\silkworm-tracer.html, "editor\蚕轨迹描图器.html" -Algorithm SHA256
```

三个哈希一样才算过。当前：`1,058,191 B / 9EBD61F9335341545F30E2A9BBE7FC900A1C678B6D5FB6DF63E4BE7964694EAB`。

## 3. 目录里哪些能动、哪些别动

```
docs\index.html                 主程序（唯一源）
docs\使用说明.html              说明书（198,820 B / B635AA19…），图在 docs\figs\
docs\figs\                      4 张说明书配图（3 webp + 1 png，共 369 KB）
docs\vendor\ docs\demo\ docs\路线织造.html docs\使用介绍.md   附属页面/素材
docs\index.r49z*.bak.html       历史备份（8 个，约 7.6 MB）— 别改，也别删，等我确认
docs\使用说明.r2*.bak.html      历史备份（4 个，约 8.5 MB）— 同上
tools\check-js.py               改完跑一次语法体检
tools\pack-doc.py               需要「单文件版说明书」时用（把 figs 重新内联）
tools\gh-tunnel.py              推送专用隧道
tools\push-via-api.py           走 GitHub API 推送（git push 在这台机器上 TLS 不通）
tools\verify-live.py            发布后逐字节核验（默认核对 index / 说明书 / 4 张图）
tools\generate_silk.py / derive_profile.py / weave_to_blender.py / weave_to_td.py   丝线与外部导出辅助脚本
editor\                         两个副本
CURSOR_HANDOFF_r49z44.md        本文件（接手先读这份）
CURSOR_HANDOFF_r49z16.md        编年史（### 20a … 20w），最新在 20w
```

> 已知隐患：`docs\` 下 **12 个** `*.bak.html` 老备份（合计 16,082 KB，其中 4 个是 2.1 MB 的旧说明书）会被 Pages 一起托管、公开可下载。要不要挪到 `backup/` 目录，等我拍板，你别自己动。

环境：Windows + PowerShell 7.6.4（**Bash 不可用**）、Python 3.13.18、Node v22.23.2、ffmpeg 9.0.2-full_build（含 libvpx-vp9 / qtrle）。

## 4. 主程序 `docs\index.html` 的结构

一个文件里三块东西：

1. **描图器**（`#tracer` 一带）：画曲线、贝塞尔/折线、丝线质感、导出 SVG/DXF/PNG。
2. **数字蚕室**（`#habitat` 一带）：`#habWorld` 是主 canvas，织网单元叫「块」（`kind === 'weave'`），可以铺阵列、编组、排缝、钻进一格改形状（孔洞/缺口/壁/丝路）、跑模拟让丝长出来。
3. **导出层**（`led*` 前缀）：取景框构图 → 合成帧 → 出图片 / 录视频 / 出 PNG 序列 zip。

**硬约束（别破坏，破坏一次就要回滚）**：单文件、零依赖、零构建。不要拆模块、不要引 npm/CDN（`docs/vendor` 里已有的除外），新增代码沿用现有习惯——id 用 `habXxx`/`ledXxx` 前缀、反馈走 `toast()`/`hint()`、参数尽量做成开关而不是写死。

**改代码先按名字 Grep，别整篇读**（100 万字节读不完）。常用的锚点：

| 想改什么 | Grep 这些 |
|---|---|
| 排缝/组内间隙 | `seamGapLiveApply`、`seamCrossGroups`、`habSeamGapNote`、`seamLayout`、`seamRepair` |
| 编组 | `member`、`gid`、`habGroup`、`habUngroup` |
| 导出帧/图 | `ledComposeFrame`、`ledExportImage`、`ledExportFrameZip`、`habExpAlpha`、`ledCompose` |
| 录视频 | `ledRecordWebVideo`、`habVidDims`、`habAlphaVideoCmd`、`habAlphaVidWebm` |
| 取景框 | `camRect`、`camPreviewRect`、`camApplyDims`、`camFit`、`habVidFps` |
| 撤销 | `snapshotNow`、`restoreSnapshot`、`undoStep`、`pushUndo` |
| 丝的物理 | `roamPoint`、`step`、`sampleRouteCentered`、`weavePathCum`、`weaveDraw` |
| UI 文案/面板 | HTML 段直接搜中文，`habXxx` 的 id |

**调试 API（浏览器控制台 `window.__studioHabitat`）**：`agents()`（所有块/蚕）、`toClient(x,y)`、`pickAt`、`editingId`、`exitEdit`、`handles()`、`camFit`、`camRect`、`repaint`、`ledCompose`、`ledExportImage`、`framePng`、`snapshot`、`restoreSnap`、`undoStep`、`seamGaps`、`seamLayout`、`weaveCellContent`、`buildWeave`。另有 `window.__layerStore.dump()/load()`、`window.__layerSel.set(ids)`、`__habAudit()`。

⚠ `toClient(x, y)` 返回的是 **`{clientX, clientY}`**，不是 `{x, y}`。拿 `.x/.y` 会得到 `undefined`，点击就落在 (0,0)。

## 5. 说明书 `docs\使用说明.html`

- 结构：`<section class="card newpage" id="sNN">`，共 44 节，`<figure>` 4 张。**文档顺序 ≠ 编号顺序**，实测：
  `s01…s12 → s14 → s29…s43 → 页脚（字节 66,080，串 `使用说明 · r49z-43`）→ 之后又压着 s13…s28 共 16 节（字节 66,171 起到 100,819）`。
- **踩坑**：`s13`–`s28` 这一段是**整段压在 `</footer>` 之后的一整行里**，按「带换行」的锚点替换会断言失败——锚点要么不带换行，要么先 Grep 出真实片段。
- **已知瑕疵**：`id="s14"` 出现了两次——第 13 节（路线织造）一个，末尾那段「r49z-14 修了什么」也用了 s14。目录/深链跳到 s14 会落到前者，末尾那节锚点失效。顺手能修，但会动到目录，动手前先确认。
- 4 张配图已改成外链（`docs\figs\fig-01-ui.webp` … ），`<img>` 带 `width/height/loading="lazy"/decoding="async"`。**不要再把 base64 塞回去**：r49z-44 之前就是 1.96 MB 内联图把说明书拖到 2.21 MB，而且其中 3 张本身就是坏的（zlib adler 校验失败，只解出顶部 50 px）。
- 要发给别人「只有一个文件」时：`python tools\pack-doc.py` → 生成 `docs\使用说明-单文件版.html`（687 KB）。**源文件永远是外链版**，两份不要同时手改。
- 写文件务必用二进制 + LF：`open(p,'wb').write(s.replace(b'\r\n', b'\n'))`。Python 文本模式 `open(...,'w')` 在 Windows 会写 CRLF，造成与线上 blob 的「假 DIFF」（本地 199,191 B vs 线上 198,820 B，逐字节比较全红）。

## 6. 改完必须过的门

**① 语法体检**（这个文件只有 13 个 `<script>` 块，检查器会逐个 `new Function` 编译）：

```powershell
cd H:\tool\silkworm-trajectory; python tools\check-js.py     # 期望：blocks 13 / bad 0
```

**② 三副本哈希一致**（见第 2 节）。

**③ 真机验收要数字 + 截图**（用户明确要求，别只说「改好了」）：用 Playwright 起无头页跑一遍，量出坐标、字节数、像素统计等。

**④ 发布 + 线上逐字节核验**：`python tools\verify-live.py` 期望 `PASS（6/6）`（见第 7 节）。

## 7. 发布流程（`git push` 不通，走 API）

```powershell
cd H:\tool\silkworm-trajectory

# 1) 开隧道（映射 api.github.com 的 IP）
Start-Process python -ArgumentList "tools\gh-tunnel.py","--port","8899","--map","api.github.com=140.82.113.6" -WindowStyle Hidden
Start-Sleep -Seconds 4

# 2) 走代理推送（会打印每个文件的 blob sha 与远端 HEAD）
$env:HTTPS_PROXY='http://127.0.0.1:8899'
python tools\push-via-api.py

# 3) 收尾，别让 8899 常驻
Get-NetTCPConnection -LocalPort 8899 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

提交身份（必须）：

```powershell
git -c user.name="yuculikedogandfish-droid" -c user.email="311760979+yuculikedogandfish-droid@users.noreply.github.com" commit -m "..."
```

**线上核验**：推完后跑现成的核验脚本（首 / 中 / 尾三段 Range 逐字节 + 总量）。

```powershell
python tools\verify-live.py                     # 6 个文件全核，期望 PASS（6/6）
python tools\verify-live.py docs/index.html     # 只核一个
```

> 注意两点：① Pages 站点根就是 `docs/`，URL 里**不带** `docs/`（脚本已处理）；② **不要**用「断点续传拼整档」去比对，Pages 会返回压缩/缓存副本，拼出来必然假 DIFF。Pages 更新有十几秒延迟，DIFF 先等 30 s 重跑；还 DIFF 就对齐 blob sha（`git rev-parse HEAD:<path>` 与 push 输出比）。

## 8. 最近四版做了什么（给上下文，别重复实现）

**r49z-41**：组内间隙跨组提醒 + 透明底 PNG。`seamCrossGroups(ws)` 按**组**（`store.member` 的 gid）判断：≥2 组、或组内混未编组 → 实时不排 + 黄字说明，点「应用」弹 `confirm()`；全同组/全未编组照常排。`ledComposeFrame(..., transparent)` 第 8 参数为真时 `clearRect` 不铺黑，PNG 走 colortype 6、四角 alpha=0。

**r49z-42**：透明视频。**浏览器内做不到**已实测证伪（MediaRecorder → yuv420p；`VideoEncoder.configure({alpha:'keep'})` → `NotSupportedError`；`codecs=vp9,alpha` → `isTypeSupported=false`）。改为出 PNG 序列 zip + 两个「复制 ffmpeg 命令」按钮：WebM（`libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0`）、MOV（`qtrle -pix_fmt argb`）。**ProRes 4444 会把 alpha 拉满（max 255），别用**；解码 WebM 必须显式 `-c:v libvpx-vp9`，否则默认解码器忽略 alpha 平面会误判「没透明」。

**r49z-43**：录制按钮旁加「要透明底？这里录出来一定是黑底 → 走透明 PNG 序列」，点击滚到命令区、聚焦按钮、2 px 琥珀描边 1.4 s，**不自动改用户任何开关**。

**r49z-44**：说明书瘦身 2.21 MB → 194 KB（内联图改外链、3 张坏图重截、`tools/pack-doc.py`）。线上 gzip 1,597,570 B → 78,423 B，本地打开 wall 826–1171 ms → 54 ms。

## 9. 历史文档在哪

- `CURSOR_HANDOFF_r49z16.md`（仓库根，63 KB）：r49z-16 起的编年史，`### 20a` … `### 20w`，一节一版。**r49z-44 在 20w。**
- `H:\tool\数字蚕室-r49-模拟导演与成品预览-开发交接.md`（70 KB）：数字蚕室侧的设计与实现脉络，`### 23` … `### 34.26`。**r49z-44 在 34.26。**
- 改动前的旧备份都在 `docs\*.bak.html`，并已提交，可 `git log -p` 对照。

## 10. 已知坑（血泪，省你时间）

1. `__studioHabitat.toClient()` 返回 `{clientX, clientY}`（见第 4 节）。
2. **格内右键菜单是画在 canvas 上的**，DOM 里 `querySelector` 找不到——要验证「菜单出来了」只能截图看，别指望 `getElementById`。
3. 想截「编辑中的一格」：先点块进编辑态，再右键出菜单，`Escape` 关菜单但**保留编辑态**，`#habEditHud` 此时才显示。
4. 空白块阵看不出东西：`#habAddMosaic` 铺完是黑的，要点 `#habStart` 跑几秒让丝长出来再截图。
5. Playwright `browser_run_code_unsafe` 有 **60 s 硬超时**；脚本里 `require` 不可用，要落文件只能走 download + `saveAs`。
6. `#habFramesZip` 在 `window.showSaveFilePicker` 存在且 `durSecs>20 || W*H>2e6` 时会 await 文件选择器，无头下永久挂住（表现为「点了没反应」）。测导出前先 `addInitScript(() => { window.showSaveFilePicker = undefined; })`。
7. 说明书 s13–s28 压在 footer 后的一行里；Python 文本模式写文件会产生 CRLF 假 DIFF（见第 5 节）。
8. `docs\index.html` 里版本注释只到 `r49z-42`，页脚版本串在说明书里（`使用说明 · r49z-43`），改版时两处都要看。
9. Pages 站点根是 `docs/`：线上地址是 `.../silkworm-trajectory/index.html`，不是 `.../silkworm-trajectory/docs/index.html`。

## 11. 用户怎么验收（照这个标准做，不然会被打回）

- 每轮要**实测数字 + 截图**：不是「应该可以」，是「点完 btnTop 2937→716、alpha max 36、丝像素 7317」这种。
- 交付必须**线上逐字节核验 PASS**（blob sha 对齐 + Range 抽样）。
- 涉及取舍时**把控制权留给操作者**：能做成可选开关就别替他定死；能出两个版本就别只出一个。
- 先给**可行性判断**再动手（比如「浏览器内透明视频」先实测三种路径再下结论）。
- 谨慎改，**不要引新 bug**；改动范围最小、可回退。

## 12. 接手第一步（5 分钟）

```powershell
cd H:\tool\silkworm-trajectory
git log --oneline -3              # 确认在 18cff09
python tools\check-js.py          # blocks 13 / bad 0
Get-FileHash docs\index.html, editor\silkworm-tracer.html, "editor\蚕轨迹描图器.html" -Algorithm SHA256   # 三行同哈希
```

然后用浏览器打开 `H:\tool\silkworm-trajectory\docs\index.html`，滚到「数字蚕室」，铺 3×3 块、跑 5 秒、点一块进编辑、右键看菜单 —— 这套动作跑通，说明环境没问题，可以开工。

## 13. 待你拍板的事（我没动）

1. `docs\` 下 12 个 `*.bak.html`（16,082 KB）要不要挪到 `backup\`，减少 Pages 体积与公开暴露。
2. 描图器顶部旧导出面板仍是 2048×1536，要不要跟取景框统一。
3. 说明书 3 张界面图是这次重截的，如果想换成更「干净」的状态（比如带编组、带排缝痕），可以再截。
4. 「按编号重排回方阵」的急救按钮，之前提过，一直没做。

