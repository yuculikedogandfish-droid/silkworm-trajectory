# HANDOFF r49z-134 · 蚕轨迹描图器 / 蚕室工作台 / Digital Habitat 织网引擎

**写给接手的 GPT / 下一个开发者。** 读完这一份就能接着改，不必翻历史。

---

## 0. 一句话现状

本地网页和桌面壳为 **r49z-134**。速度关键帧现写入 ledScene，ledComposeFrameRaw 在有轨道时按积分推进，旧场景无轨道时保留旧公式。tests/export_speed_track_ui.cjs 验证预览和导出、无轨道、倍率与截断模式。245 块目标工程在 150、215、230、250、300 秒逐块对照，最大差值均为 0。修复前生成的速度轨道视频进度不可信。时间抗锯齿仅混合同一场景中顺序相邻的帧，tests/taa_history_ui.cjs 覆盖新场景、跳转、重新启用与 12fps。实验性外框滑行默认关闭，启用会影响后续路径，尚不能满足仅修改边缘的要求。蚕大小控件隐藏，导出分辨率增加 3200×3200。GitHub 备份分支为 backup/led-investigation-202612，main 尚未更新。

用户已更正视频对应工程。以 H:\tool\单孔改_1797170066870\单孔改_原蚕数_仅速度关键帧.json 为基准，245 块，区间 100–350 秒，没有蚕数关键帧。先前分析用的 habitat-1797167570219 工程有 107 块，属于另一工程，它生成的 JSON 和试片不能作为此视频的分析依据。已另存 单孔改_原蚕数_3200_80Mbps.json，仅修改导出配置。用本地 r49z-132 和独立 H.264 编码脚本渲染 230–233 秒试片，3200×3200、30 fps，耗时 299.8 秒，实际平均 51.9 Mbps，完整解码通过。试片位于 H:\tool\led-audit\single-hole-3200-230s-50M.mp4。该试片不是闪烁修复验收，也未验证 App 原生导出。原视频前约 10 秒是全景，30 秒之后是中心孔洞，期间推近；当前工程是中心孔洞向全景拉远，不能把视频秒数直接映射为工程秒数。视频 20 多秒帧差受镜头运动影响，不能据此单独认定为闪烁。

速度打帧和更新键读取左栏 tl().speed，播放插值用 speedAtTime。改 habTlSpeed 时调用 timelineChanged(false) 保留播放头。Electron 运行 tests/speed_key_ui.cjs，网页和桌面 dist 均验证 0 秒 0.055、7 秒 0.7，更新第 7 秒到 0.45 后首键仍为 0.055。

| 项 | 值 |
|---|---|
| 版本号（页内 `window.__habBuild`） | `r49z-134` |
| 本机功能 commit | `f77a683` |
| `docs/index.html` | 1,478,323 B · SHA256 `E63A408BFEA1198BC3D9F61AE86BE589F32900CC309D404783B35C44CC1FF9BF` |
| 上次发布记录 r49z-129 | `6737e2372a5d3843fc6c3a4e40c6f92ff7db8d2f` |
| `docs/使用说明.html` | 285,034 B · SHA256 `BE08AD14634DE912…`，新增第 134 张卡 |
| 桌面壳 `src` / `dist` | 1,480,781 B · `0EDC6FA2B84DDCD1…`（`npm run sync` 注入版） |
| 仓库 | `yuculikedogandfish-droid/silkworm-trajectory`（GitHub Pages 发布） |

---

## 1. 这个系统是什么

一个「手绘曲线 → 三维丝线草模」的浏览器工具，跑在两处：

1. **网页版**：`https://yuculikedogandfish-droid.github.io/silkworm-trajectory/`（GitHub Pages，源就是 `docs/index.html`，单文件 HTML，内联全部 JS/CSS，无构建步骤）。
2. **桌面版「蚕室工作台」**：Electron 壳 `H:\tool\silkworm-app`，把同一份 HTML 装进本地应用，多一个原生保存/导出通道（`native.js` / `preload.js`）。

两个大模块：

- **蚕轨迹描图器**（默认首屏）：画轮廓、画缺口/孔洞、描丝路。
- **Digital Habitat**（点「进入 Digital Habitat」）：把描好的单元当「织块」排布，按时间轴逐块织出丝线，最后导出视频。

> ⚠️ 两个模块在**同一个 HTML** 里，用同一个 `habitat` 状态对象。任何「进入 / 退出」都是切 UI，不换页。

---

## 2. 文件地图

### 2.1 真源与三个副本（必须一起改）

| 路径 | 角色 |
|---|---|
| `H:\tool\silkworm-trajectory\docs\index.html` | **唯一真源**，改只改这里 |
| `H:\tool\silkworm-trajectory\editor\silkworm-tracer.html` | 副本（逐字节复制） |
| `H:\tool\silkworm-trajectory\editor\蚕轨迹描图器.html` | 副本（逐字节复制） |
| `H:\tool\silkworm-trajectory\docs\使用说明.html` | 说明书（每版追加一张 `.card`，id 形如 `s129`） |
| `H:\tool\silkworm-app\src\index.html` | 桌面壳页（`npm run sync` 从真源注入，会改几处路径/桥接，**不要手改**） |
| `H:\tool\silkworm-app\dist\蚕室工作台-win32-x64\resources\app\src\index.html` | 运行时实际加载的那份（sync 后要手动 `Copy-Item` 过去） |

### 2.2 其他

- `tests/` —— 无 package.json / jest，纯 `node xxx.mjs` 直跑（见 §6）。
- `scripts/push-via-api.ps1` —— GitHub API 推送 + 触发 Pages。
- `H:\tool\silkworm-app\tools\` —— CDP 小工具（见 §5）。
- `H:\tool\silkworm-app\.cache\缝\` —— 我的临时诊断脚本（`chk.cjs`、`_proj*.js` 等，见 §5.5）。**不在 git 里**，但很好用。
- `H:\tool\交付_本机小样\输出\` —— 交付截图。

### 2.3 绝对不许动的

- `G:\dingtalk\DingDing\main\current\habitat-1797140607757修改9点点.json` —— **用户真实工程原件（105 块）**。只读。测试要它，就生成副本到 `.cache`。

---

## 3. 代码地图（行号＝ r49z-129 时，会随版本漂移，用名字搜更稳）

### 3.1 织场（丝怎么生成）

| 函数 | 行 | 用途 |
|---|---|---|
| `weaveCellContent` | 11174 | 一格（cell）的丝场主入口：生成 bands → 后处理 → 返回 content |
| `weaveThread` | 10148 | 单条带的丝线模拟（撞壁转向、摆动、暂停） |
| `stitchNarrowGaps` | 10970 | **r49z-128** 窄缝缝合：两条缺口之间的 V 字缝补丝 |
| `crispEdgeRails` | 11136 | **r49z-128** 贴壁收边：把贴壁那层点吸到等距轨 |
| `cellEdgePolys` / `holePolySample` / `nearestOnPolys` | 10921 / 10936 / 10947 | 上面两个的几何 helper |
| `drawWeave` | 12511 | 每帧画一块：完成态走位图，生长态走矢量补画 |
| `weaveRasterFor` | 13298 | 位图缓存（key 里含 `dk/wk/bc/seed/…`，任何影响外观的量都要进 key） |
| `ledComposeFrame` | 23948 | 导出/预览的合成一帧；每帧写 `agent.__tNow` |

### 3.2 时间轴与进度（r49z-129 主战场）

| 函数 | 行 | 用途 |
|---|---|---|
| `speedTrackSig` | 10607 | 速度轨道 + 全场速度/模式的签名（记忆化用） |
| `unitEffectiveDuration` | 10613 | 一块「有效时长」；**有速度轨时用 40 次二分反解 ∫** |
| `habTrackKeys` | 10688 | 取 `habitat.speedTrack` / `wormTrack`（缺就建空数组） |
| `habKeySample` | 10694 | 缓动取样（口径同 `gapTrackSample` / `camTrackSample`） |
| `speedAtTime` | 10716 | 当刻全场速度（clamp 0.005–2） |
| `speedSegInt` | 10723 | 一段的速度积分（8 段梯形） |
| `speedIntAt` | 10733 | `∫₀ᵗ 速度 dτ`，无轨道时 = `speed×t`（逐位兼容旧公式） |
| `wormLevelAt` | 10757 | 当刻蚕数档（1..12 整数；无轨道 → `null`） |
| `wormBuildWorms` | 10765 | 织的时候用几档 = `max(块自己的 worms, 轨道最高档)` |
| `wormBandCap` | 10778 | 当刻只放出前几层：`round(count × lv / n)`；`lv>=n` → 0＝全放 |
| `wormCappedContent` | 10787 | 裁过的 content 副本（缓存进 `content.__caps`，换 `__gid` 让生长缓冲重建） |
| `unitProgressAt` | 10811 | 进度：**有轨道 → `∫ / 该块时长`**；无轨道 → 原公式一字未改 |
| `suggestedEnd` | 10832 | 建议终点（调 `unitEffectiveDuration` 105 次，注意性能） |
| `SEQ_ROWS` | 22347 | 时间轴行定义：`cam / join / gap / speed / worms`（行高 34，标尺 26） |
| `seqDraw` | 22660 | 时间轴绘制（速度/蚕数两行的菱形、缓动 chip、数值 chip） |
| `seqAddKeyAt` | 22932 | 双击打键（speed 记 `speedAtTime`，worms 记 `wormLevelAt`） |
| `seqInspectorBody` | 23150 | 右侧检查器（speed / worms 分支在末尾） |
| `seqBindInspector` | 23507 | 检查器事件绑定（`data-act="speedv" / "wormv" / "usespeed" / "speedclear" / "useworm" / "wormclear"`） |

### 3.3 存档

| 位置 | 行 | 说明 |
|---|---|---|
| 保存按钮里的内联 `const doc = {…}` | 20723 | 「保存 .json」那条路 |
| `exportHabitat()` | 21853 | `S.export()`、自动保存、工程库都走这里 |
| `importHabitat(data, opt)` | 25024 | 打开 `.json` 唯一读档口 |
| `snapshotNow()` | 13513 | 撤销快照 |
| `restoreSnapshot(json)` | 13584 | 撤销恢复 |
| `blankHabitatDoc()` | 21252 | 新建工程清空 |

> **r49z-129 踩过的坑**：K 帧代码最初只进了 `snapshotNow`，两个序列化函数和两个读档函数漏了 → 「打好的键一存一开就没了」，页内怎么试都读不出来。现在四处都补齐了，并写了一条静态回归钉住（`tests/habitat_track_tests.mjs` 的 T4）。

---

## 4. 数据格式

工程就是一个 JSON（用户那份约 240 KB / 105 块）。关键字段：

```jsonc
{
  "type": "...", "modelVersion": "...",
  "temperatureC": 25, "humidity": 60, "seed": 12345,
  "silkDefaults": { "pathBoost":…, "silkWidth":…, "silkGain":…, "silkMode":…, "silkSmooth":… },
  "cam": { "x":…, "y":…, "w":…, "h":… }, "camShow": true, "camFollow": true,
  "camTrack": [ { "t": 0, "x":0, "y":0, "w":2240, "h":2240, "e":"inout", "bz":[…] } ],

  // r49z-129 新增（老工程没有 → 打开就是空数组，行为与以前一致）
  "speedTrack": [ { "t": 0, "v": 0.02, "e": "linear", "bz":[0.42,0,0.58,1] } ],
  "wormTrack":  [ { "t": 0, "v": 2,    "e": "linear" } ],

  "timeline": { "mode":"all", "interval":2, "speed":0.055, "rangeStart":0, "rangeEnd":305, "tail":3 },
  "agents": [
    { "id":"wv-59", "kind":"weave", "mode":"run", "x":…, "y":…, "w":…, "h":…, "rot":…,
      "worms": 6, "duration": 22, "shortMode":"…", "speedScale":1,
      "holes":[ … ], "notches":[ {"pts":[…] } ], "notchPts":[ … ],
      "cache":{"…":…},        // 不存盘，运行时用
      "paths":… }
  ],
  "orphanSilk": [...], "layerGroups": [...] | null
}
```

- **块编号口径**：界面 HUD「编辑: 第 N 块」＝ `agents` 里第 N 个 `kind==='weave'` 的**下标 + 1**。`agents()[57].id === 'wv-59'` 就是「第 58 块」。
- 缓动口径统一：`e ∈ {linear, in, out, inout, step, bez}` + 可选 `bz:[x1,y1,x2,y2]`，全部走 `seqEase01`。
- 丝的「层」= `content.bandInfo.count`（每块自己算，通常 8–720），`p.b` 是层号。

---

## 5. 本机开发与验证配方（Windows / PowerShell）

### 5.1 启动桌面壳（带调试端口）

```powershell
cd H:\tool\silkworm-app
Get-Process electron -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
Start-Process 'node_modules\electron\dist\electron.exe' `
  -ArgumentList 'dist\蚕室工作台-win32-x64\resources\app','--remote-debugging-port=9488'
Start-Sleep -Seconds 15
node tools\front.mjs 9488          # 把窗口提到前台（截图/鼠标事件必须先跑）
```

### 5.2 CDP 小工具（都在 `H:\tool\silkworm-app\tools\`）

| 命令 | 作用 |
|---|---|
| `node tools\cdp.mjs 9488 shot <out.png>` | 截图（1922×960，CSS 视口 ≈1424×711，换算系数 **k ≈ 1.3497**） |
| `node tools\cdp.mjs 9488 eval "<js>"` | 页内求值，返回 JSON |
| `node tools\cdp.mjs 9488 file <.js>` | 把一段 JS 文件在页里跑（**长脚本走这个，别用 eval 塞中文**） |
| `node tools\cdp.mjs 9488 goto <url>` | 导航 |
| `node tools\click.mjs 9488 <cssX> <cssY> [dbl]` | 左键点击（第四参必须是字符串 `dbl` 才是双击） |
| `node tools\rclick.mjs 9488 <cssX> <cssY>` | 右键 |
| `node tools\key.mjs 9488 …` | 按键 |
| `node tools\front.mjs 9488` | 提窗口到前台 |

### 5.3 装载用户工程（每次改完代码都要重装）

```powershell
# .cache\缝\_proj46.js 里就是 S.import(<原始 JSON>)
node tools\cdp.mjs 9488 file '.cache\缝\_proj46.js'
Start-Sleep -Seconds 5
node tools\cdp.mjs 9488 eval "(()=>{const b=[...document.querySelectorAll('button')].find(x=>/进入\s*Digital Habitat/.test(x.textContent));if(b)b.click();return 'enter';})()"
```

> `S.import()` **会切回描图器首屏**，必须再点一次「进入 Digital Habitat」。

### 5.4 时间轴坐标换算（要点击轨道时）

```
画布 rect = document.getElementById('habSeqCanvas').getBoundingClientRect()   // CSS 像素
行 i 的纵向中心 = rect.top + 26 + 34*i + 17
            行 0=镜头 1=收缝 2=块缝 3=速度 4=蚕数
横向：x = rect.left + 12 + (t - win.s)/(win.e - win.s) * (rect.width - 12 - 18)
      win = window.__studioHabitat.seqWin()
```

### 5.5 常用诊断脚本（`.cache\缝\`，直接复用）

| 脚本 | 作用 |
|---|---|
| `chk.cjs` | 语法体检：抽出所有 `<script>` 用 `new Function` 编译。**必须输出「script 块 14 个，错误 0」** |
| `_proj46.js` | 装载用户原始工程（105 块） |
| `_mkprojKT.cjs` / `_projKT.js` | 生成并装载「带 speedTrack/wormTrack 的工程副本」 |
| `_mkprojWV.cjs` / `_projW2.js` `_projW8.js` | 蚕数固定 2 / 固定 8 的工程（做密度 A/B） |
| `_mkprojK12.cjs` / `_projK12.js` | 12 个速度键 + 3 个蚕数键（压性能） |
| `_mkprojKdemo.cjs` / `_projKdemo.js` | 5 个速度键 + 3 个蚕数键铺在 0–300 s（截图演示用） |
| `_kperf.js` | 量合成一帧的耗时（`ledCompose`） |
| `_kfull.js` | 清掉全部块的 cache 后量「整场冷启重织」耗时 |
| `_zoom59.js` / `_zoomCrisp.js` | 第 58 块边缘放大、收边三态对照（r49z-128） |
| `_paint*.js` | 局部重绘/取块截图 |

### 5.6 页内门面 `window.__studioHabitat`（只读！）

可用于测试的入口：`export / import / agents / timeline() / refreshTimeline / seqWin / seqState / suggestedEnd / camRect / weaveDraw / ledCompose / ledScene / cachedCell / editingId / exitEdit / pushUndo / undoStep / snapshot / restoreSnap …`

> ⚠️ **它是只读门面**：`S.speedTrack = [...]` 写不进去（写入的是门面对象，不是内部 `habitat`）。要给页内塞轨道数据，只能「生成带轨道的工程 JSON → `S.import()`」。
> 这是我这次浪费了半天才确认的事，别再试。

---

## 6. 测试

无框架，`node` 直跑，`node:assert/strict`（Node 22）：

```powershell
cd H:\tool\silkworm-trajectory
node tests\habitat_track_tests.mjs     # 本轮新增：速度积分 / 蚕数层 / 读写档完整性
node tests\geometry_tests.mjs          # 几何：路径重采样等
node tests\notch_wall_tests.mjs        # 缺口：老镜像不当墙、重画清干净
node tests\notch_ghost_regression.mjs  # 连 CDP 实测「挪走的缺口不再推丝」（壳没开自动 SKIP）
```

**抽取手法**（要测页内函数就用这套，别复制一份镜像）：

```js
function grab(name) {                       // 花括号配对截取函数体
  const at = src.indexOf('function ' + name + '(');
  let i = src.indexOf('{', at), depth = 0;
  for (let j = i; j < src.length; j++) { /* 累加/递减 depth，归零即返回 */ }
  return new Function('return (' + src.slice(at, j + 1) + ')')();
}
function grabWith(name, deps) { /* 同上，但 new Function(keys…)(...values) 注入依赖 */ }
```

`habitat_track_tests.mjs` 里还包含一条**静态回归**（T4）：断言 `docs/index.html` 里 `exportHabitat` / `importHabitat` / `blankHabitatDoc` / `snapshotNow` 都带 `speedTrack`/`wormTrack`，并用 `git show c46b9df:docs/index.html` 证明「在 r49z-128 上这条必然是红的」——专门钉这次漏存盘的病。

---

## 7. 发布流程（每次改完照抄）

```powershell
# 1) 语法体检
cd H:\tool\silkworm-app; node .cache\缝\chk.cjs          # 必须：script 块 14 个，错误 0

# 2) 改版本号（docs/index.html 里 window.__habBuild = 'r49z-12X';）

# 3) 同步桌面壳 + 覆盖 dist + 重启验证（见 §5.1）

# 4) 复制两个 editor 副本（必须逐字节相同）
cd H:\tool\silkworm-trajectory
Copy-Item docs\index.html editor\silkworm-tracer.html -Force
Copy-Item docs\index.html 'editor\蚕轨迹描图器.html' -Force

# 5) 提交
git add -A; git commit -m "r49z-1XX …"

# 6) 推送（API 方式，参数是「消息 + 文件列表」）
pwsh -NoProfile -File scripts\push-via-api.ps1 "r49z-1XX …" docs/index.html editor/silkworm-tracer.html 'editor/蚕轨迹描图器.html' docs/使用说明.html [tests\xxx.mjs]

# 7) 等 Pages 构建完成
gh api repos/yuculikedogandfish-droid/silkworm-trajectory/pages --jq '.status'   # 要 'built'

# 8) 线上核验（哈希必须与本地一致）
$g=[guid]::NewGuid(); Invoke-WebRequest "https://yuculikedogandfish-droid.github.io/silkworm-trajectory/index.html?v=$g" -OutFile "$env:TEMP\live.html"
(Get-FileHash docs\index.html).Hash; (Get-FileHash "$env:TEMP\live.html").Hash
```

---

## 8. 本轮（r49z-129）到底改了什么

### 8.1 规格

1. **`speedTrack`**：整场织速沿时间打键。
   - 进度公式从 `(t−开始)/时长` 换成 `∫速度 dt ÷ 该块时长 × 单块倍率`。
   - 有效时长反解：二分 40 次解 `∫(start→start+Δ) = 该块时长 / 单块倍率`；结果按「轨道签名 + 块时长/倍率/起始秒」记忆（否则未锁定终点时每帧问一遍全场：**12.16 ms → 0.31 ms**）。
   - 无轨道时**原公式一字未改**（老工程逐位一致，见 §9 基线）。
2. **`wormTrack`**：整场每格蚕数的档位（1–12 整数）。
   - 不重织：按**轨道最高档**织一次，记 `bandInfo{n, count}`；当刻档位低 → 只放出前 `round(count × lv / n)` 层；`lv ≥ n` → 全放。
   - 裁过的副本缓存在 `content.__caps`，`__gid` 换成 `原gid + cap*100000`，让生长缓冲与位图缓存按档重建；位图 key 追加 `|bc<cap>`。
   - 导出同源：`ledComposeFrame` 每帧写 `agent.__tNow`，`wormTimeFor` 优先用它 → 导出帧的裁层正确。
3. **UI**：`SEQ_ROWS` 多两行（橙＝速度 `#F0B45A`、紫＝蚕数 `C79BE8`）；双击行＝打键；检查器可改数值/缓动/贝塞尔/用当前值更新/清空整条轨道；右键菱形＝删。
4. **存取**：两处序列化 + 两处读档 + 新建工程清空，全部带上这两条轨道。

### 8.2 界面文案（检查器里已写死的中文，改动时别丢）

- 速度键：「整场织多快；两个键之间按缓动过渡，进度按速度积分算」
- 蚕数键：「整场每格几只蚕；变大＝后面再放出几层丝，变小＝只放到前几层」
- 行头：`整场 · N 键 · 当刻 x.xxx×` / `整场 · N 键 · 当刻 N 只/格`；未打帧时写「（未打帧）」

---

## 9. 实测基线（r49z-129，105 块那把工程）

| 指标 | 数值 |
|---|---|
| 无轨道，第 58 块 t=1 / 10 / 19 的 `u` | 0.0025 / 0.025 / 0.0475（与 r49z-128 逐位一致） |
| 速度 0.02→0.4 缓升，同一三点 | 0.0013 / 0.0523 / 0.1732 |
| 建议终点 | 403 s（无轨道）→ 55.9 s（0.03–0.6 的 12 键轨道），随速度键联动 |
| 蚕数 2 只/格 vs 8 只/格（同帧平均亮度） | 23.4 vs 41.3 |
| 合成一帧 640×640（12 速度键 + 3 蚕数键） | 275–306 ms（无轨道基线 510–520 ms） |
| `suggestedEnd()` 单次 | 0.31 ms（记忆化前 12.16 ms） |
| 整场冷启重织（蚕数最高档 9） | 13.8 s（r49z-128 无蚕数轨时 8.42 s） |
| r49z-128 单块织一次 | 537 ms → 634 ms（收边+补丝开） |
| 第 58 块丝量 | 712 笔/12310 点 → 714 笔/12376 点 |

---

## 10. 已知坑与死路（血泪清单，别重走）

### 10.1 环境/工具

- `S.import()` 后要再点「进入 Digital Habitat」，否则停在描图器首屏。
- 页面 reload 后 CDP 鼠标事件会全丢 → 先 `front.mjs`。
- `Input.dispatchKeyEvent` 不触发主进程 `before-input-event`（要真按键用 `key.mjs`）。
- PowerShell here-string 里塞 JS、`node -e` 带中文正则，极易炸 → 一律写成 `.cjs` / `.js` 文件再跑。
- 双击必须 `node tools\click.mjs <port> x y dbl`（第四参是字符串 `dbl`，不是 `1`）。
- 时间轴行高是 **CSS 34 px**（不是画布像素），行中心 = `rect.top + 26 + 34*i + 17`。

### 10.2 代码/逻辑

- **`window.__studioHabitat` 只读**：改不了 `habitat` 字段（见 §5.6）。
- `window.__weaveProbeCell` 是「去缺口克隆」，结论不可信。
- 「补笔格子」的近似距离在窄缝必失效（要用空间哈希算真实距离）。
- `weaveRasterFor` 的位图 key 漏一个影响外观的量 → 画面不刷新，看着像「改了没效果」。
- `content.__gid` 决定生长缓冲是否重建；换了丝路不换 gid → 接着旧图往上补。
- `stride=1` 的满地小毛团补笔方案**已被否决**，别再提。

### 10.3 已被用户否决的方案（不要再做）

光斑半径/圆心那套；光雾/halo；「外框+孔洞含直边」当默认全部边界；任何「默认自动开启」；控件过多；逐段点选作默认；「跟随全局」勾选框那种形态；两条分隔带底部布局；沿墙长丝方案；只抬高撞壁上限当修复。

---

## 11. 用户偏好（验收标准，改之前先看）

- 关键参数的控制权要留给操作者，倾向**给可切换的两个版本**而不是替他定死。
- 高频抱怨三句话：「看不出来」「没效果」「卡爆了」——所以：视觉差异要肉眼可见、加功能必须有性能数字、别默默加计算。
- 对**花纹被改动**极敏感：新功能不能顺手改丝的外观。
- 要「更干净利落的边」：边缘要一条顺线，不要毛边。
- 交付习惯：图文对照截图（左右 A/B）、实测表格、明确开关（`window.__xxx={on:false}`）。

---

## 12. 未决问题 / 建议下一步

1. **r49z-128 的收边默认值仍等用户拍板**：单轨硬边（`rails:[2.0], tol:1.0`，默认）还是双轨细边（`rails:[1.9,3.3], tol:0.8`）。切换开关：`window.__edgeCrisp = { rails:[…], tol:… }` 或 `{on:false}`。
2. **蚕数 K 帧的语义**待用户确认：现在实现成「整场统一覆盖 + 按层增量（档位低＝只放出前几层丝，不重织）」。如果他其实想要「每块各自蚕数也能 K 帧」或「蚕数＝同时在织的头数（swarm 并行数）」，要改实现（`wormBuildWorms` / `wormBandCap` / `bandInfo` 那三个函数）。
3. **蚕数键高于块自身档位会触发重织**（冷启 8.4 s → 13.8 s）。若用户嫌慢，可考虑：把「超过自身档位」改成「重复叠画已有丝」来伪装更密（视觉会变，需他同意），或给个「只减不加」的开关。
4. 速度键与左栏「全场速度」的关系目前是「键优先」，左栏只管没打键时。若用户觉得绕，可考虑打第一个速度键时把左栏置灰并提示。
5. 时间轴 5 行后，收起态高度、小屏（<900 px 宽）下的行头挤压还没专门适配过。

---

## 13. 如果你想快速自检「这套代码是好的」

```powershell
cd H:\tool\silkworm-app; node .cache\缝\chk.cjs            # 14 个 script 块，0 错
cd H:\tool\silkworm-trajectory
node tests\habitat_track_tests.mjs                          # OK（T1 旧行为 / T2 积分 / T3 蚕数层 / T4 读写档）
node tests\geometry_tests.mjs                               # OK
node tests\notch_wall_tests.mjs                             # OK
node tests\notch_ghost_regression.mjs                       # 需壳在跑且已装工程：105 块 / 老镜像 22 / 推丝 0
```

页内三条命令等价于「一切正常」：

```js
window.__habBuild                              // 'r49z-129'
window.__studioHabitat.agents().length         // 105（装了用户工程后）
window.__studioHabitat.suggestedEnd()          // 403（无轨道时与 r49z-128 相同）
```

---

*本文档由 r49z-129 交付时生成。后续每加一版，请在 `docs/使用说明.html` 追加一张卡，并在本文件顶部更新版本/commit/哈希三行。*
