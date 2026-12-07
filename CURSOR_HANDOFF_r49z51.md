# 交接给 Cursor · silkworm-trajectory（截至 r49z-51，2026-12-07）

> **已被 `CURSOR_HANDOFF_r49z53.md` 接续**：本文的仓库/三副本/发布流程/坑仍然有效，但孔洞几何已在 r49z-52 重写（椭圆孔形状不对、画面没变化、断线重复线），改孔洞前先读 r49z52。
> `CURSOR_HANDOFF_r49z44.md` 已过期，不要再看。编年史：`CURSOR_HANDOFF_r49z16.md` 的 `### 20a`…`### 20x`。
> 读完你就能：改代码 → 同步三副本 → `check-js` → API 推送 → `verify-live`。

## 1. 一句话现状

`H:\tool\silkworm-trajectory` 是**单文件零依赖网页**：描图器 + 数字蚕室 Digital Habitat。唯一源 `docs/index.html`。GitHub Pages 根目录是 `docs/`。

当前产品版本 **r49z-51**：在 r49z-45～50 之上，编组收缝动画、衔接区间、镜头板收到场地下方、预览可缩放。

线上：`https://yuculikedogandfish-droid.github.io/silkworm-trajectory/`

## 2. 仓库 / 三副本 / 哈希

| 项 | 值 |
|---|---|
| 本地 | `H:\tool\silkworm-trajectory` |
| 远端 | `https://github.com/yuculikedogandfish-droid/silkworm-trajectory.git` 分支 `main` |
| 主程序 | `docs/index.html`（约 1,086,171 B） |
| 三副本 | `docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`（SHA256 必须相同） |
| 本版哈希 | `a83f3cda5d4df7b022bd0931c57935eaed24781dec2988bc17fa2339df389252` |
| 说明书 | `docs/使用说明.html`（**本版未改文案**，收缝/镜头板尚未写进说明书） |

同步：

```powershell
cd H:\tool\silkworm-trajectory
Copy-Item docs\index.html editor\silkworm-tracer.html -Force
Copy-Item docs\index.html "editor\蚕轨迹描图器.html" -Force
Get-FileHash docs\index.html, editor\silkworm-tracer.html, "editor\蚕轨迹描图器.html" -Algorithm SHA256
python tools\check-js.py     # blocks 13 / bad 0
```

HEAD 以 `git log -1 --oneline` 为准（推送后 `push-via-api.py` 可能改写本地 sha 与远端对齐）。

## 3. 能动 / 别动

```
docs\index.html              唯一源，改这个
editor\                     两个副本，改完立刻复制，禁止只改一份
docs\使用说明.html           用户说明书（本版未跟功能）
docs\figs\                   说明书配图
backup\                     12 个历史 *.bak.html（已从 docs/ 挪走，Pages 不再托管）
tools\check-js.py            语法
tools\gh-tunnel.py           api.github.com 隧道
tools\push-via-api.py        git push TLS 不通时走 REST
tools\verify-live.py         线上 Range 抽样
test\                       本地试验，不在 docs/，不上 Pages
test\block-motion-sandbox.html   块运动沙盒（只平移；不上线）
test\C落地实测.md            C 落点静帧记录（mp4 被 .gitignore）
```

硬约束：单文件、零 npm、零构建、`file://` 也要能开。id 用 `habXxx`/`ledXxx`，反馈 `toast()`/`hint()`。

Windows + PowerShell，**不要假定有 Bash**。Python 3.13、Node 22、ffmpeg 9。写 HTML 用二进制 + LF，否则和线上假 DIFF。

## 4. r49z-51 产品行为（用户拍板过的）

### 4.1 编组收缝（不是刚体锁缝）

用户**不要**编组内固定缝隙、**不要**旋转。要的是：每个编组里的块在时间上**逐渐贴成无缝**；格内丝路不重织、不改走向，只跟着块平移；贴上之后只在边界把丝搭在一起。

实现：

- `habitat.join = { on, t0, t1 }`，工程 JSON 会存。
- `refreshJoinPose(list, t)`：按 `__layerStore.member` 编组；没编组则同一 `mosaicBatch` 算一组。组内按行聚类，排成 gap=0 的 packed 布局，相对组心平移插值。
- 显示坐标 `ax(a)/ay(a)`：有 `__jx` 用显示位，`a.x/a.y` 仍是摆放位（撤销/拖动不脏）。
- `joinBlend` 升高后 `drawWeave` 把 `gap` 收到 0，并走类似「只去缝」的 edge 裁切，让边界丝搭上。**不要**为此去调 `seamGroupFor` 的并集重织（那会换一张大织场，破坏「不影响该格已有路径」）。
- 导出 `ledComposeFrame` 在 `tAbsCam` 上同样 `refreshJoinPose`。

UI：场地下方 `#habFilmDock` →「编组收缝」：`#habJoinOn`、`#habJoinT0/T1`、`#habJoinMark0/1`（当前模拟秒）。

验收：铺 3×3 → 右侧编组（或直接铺块群）→ 勾选收缝、开始 0s 结束 8s → 播时间轴，块往一起挤，丝纹形状不变。

### 4.2 镜头板（默认收起）

取景框、镜头关键帧从左栏挪到 `#habFilmDock`（`<details>`，默认关）。底栏 `#habTime` 仍是轴。左栏只留导出分辨率/录视频。展开 dock 会占高度，`fitStageHeight` 已减 dock 高度。

Grep：`habFilmDock`、`camKeyAdd`、`camTrack`、`ledFrameView`。

### 4.3 预览缩放

- 顶栏 `#previewScale`：右侧运动预览宽度 30%–70%（`--preview-width`）。
- 蚕室 `#habMiniScale`：效果预览边长 160–420px（`--hab-mini-size`）。
- 原有 `#previewSplitter` 拖条仍在。

### 4.4 r49z-45～50（已在线上，勿重复做）

| 版 | 内容 |
|---|---|
| 45 | 点选：取景框边/角、5px 拖阈、叠块优先编辑中的块 |
| 46 | `#habResetGrid` 按 wv 编号重排回方阵 |
| 47 | 蚕室 Ctrl+Z 不串描图器；快照含 cam/选中/编辑态 |
| 48 | 一格多缺口 `notches[]`（兼容旧 `notchPts`） |
| 49 | 孔/缺口 feather |
| 50 | `camTrack` 镜头关键帧对齐 `habTime`，`ledFrameView(tAbs)` 导出同采样 |
| bak | 12 个 `docs/*.bak.html` → `backup/`，Pages 不再挂备份 |

## 5. 主程序锚点（别整篇读）

| 想改 | Grep |
|---|---|
| 收缝/衔接 | `refreshJoinPose`、`joinClusters`、`packGroup`、`habitat.join`、`habJoinOn` |
| 显示坐标 | `function ax(`、`function ay(`、`__jx` |
| 镜头板 | `habFilmDock`、`habCamKeyAdd`、`camTrack` |
| 预览宽 | `previewScale`、`--preview-width`、`bindPreviewResizer` |
| 排缝（静态，另一套） | `habSeamGo`、`seamGroupFor`、`seamGapLiveApply` |
| 导出 | `ledComposeFrame`、`ledRecordWebVideo` |
| 撤销 | `snapshotNow`、`pushUndo` |
| 图层组 | `window.__layerStore`、`store.member` |

控制台：`window.__studioHabitat`（`agents`、`toClient`→`{clientX,clientY}`、`pickAt`、`camRect`、`repaint`、`snapshot`…）、`window.__layerStore.dump()`。

## 6. 发布（git push TLS 不通）

```powershell
cd H:\tool\silkworm-trajectory
git -c user.name="yuculikedogandfish-droid" -c user.email="311760979+yuculikedogandfish-droid@users.noreply.github.com" add <files>
git -c user.name="yuculikedogandfish-droid" -c user.email="311760979+yuculikedogandfish-droid@users.noreply.github.com" commit -m "..."

Start-Process python -ArgumentList "tools\gh-tunnel.py","--port","8899","--map","api.github.com=140.82.113.6" -WindowStyle Hidden
Start-Sleep -Seconds 4
$env:HTTPS_PROXY='http://127.0.0.1:8899'
python tools\push-via-api.py
Get-NetTCPConnection -LocalPort 8899 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

Start-Sleep -Seconds 30
python tools\verify-live.py docs/index.html
```

`push-via-api.py` 只推 **HEAD 相对 HEAD^** 的那一次提交。树对不上时看：删除要用 `sha: null`。推完它可能 `update-ref` 本地 main 到远端 sha。

Pages 根是 `docs/`，URL **不要**带 `docs/`。等 30s 再核验。

## 7. 已知坑（新+旧）

1. `toClient` 返回 `{clientX,clientY}`。
2. 格内右键菜单画在 canvas 上，DOM 找不到。
3. 铺块群先黑，要 `#habStart` 跑几秒才有丝。
4. `#habFramesZip` 无头会卡在 `showSaveFilePicker`：测前 `window.showSaveFilePicker = undefined`。
5. **收缝 ≠「接成一片」**：后者 `seamGroupFor` 并集重织，会换路径。用户要的是显示层收缝。
6. 未编组且没有 `mosaicBatch` 的散块**不会**自动收缝。
7. 说明书还没写收缝/镜头板。
8. `test/` 不上 Pages；`*.mp4` 已 gitignore。沙盒结论：用户否定旋转、否定「编组锁死缝宽」。
9. Cursor 内置浏览器经常打不开 `127.0.0.1` / `file://`，验收用本机浏览器或 Playwright。

## 8. 接手 5 分钟

```powershell
cd H:\tool\silkworm-trajectory
git log --oneline -5
python tools\check-js.py
Get-FileHash docs\index.html, editor\silkworm-tracer.html, "editor\蚕轨迹描图器.html" -Algorithm SHA256
```

浏览器打开 `docs/index.html` → 进 Digital Habitat → 铺 3×3 → 开始 5s → 点一块编辑 → 右键菜单。再：场地下方展开「镜头 · 时间轴 · 衔接」，确认默认是收起的。

## 9. 还没拍板 / 别擅自做

1. 说明书是否补一节收缝+镜头板。
2. 描图器顶栏旧导出分辨率是否跟取景框统一。
3. 块运动是否还要关键帧 A（多段）；当前只做了 C 式「从现在起贴紧」。
4. 不要把 `test/` 拷进 `docs/`。
5. 不要默认打开「接成一片」来实现收缝。

