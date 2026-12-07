# 蚕轨迹描图器 / Digital Habitat —— Cursor 交接文档（r49z-17）

> 写于 2026-12-03。给在 Cursor 里接手的人／AI。读完这一份就能改代码、能验证、能发布。
> 文件名保留 `r49z16` 是为了不动已有链接；版本以第 12 节为准（当前 r49z-17）。
> 更细的历史（每一轮做了什么、为什么这么改）见 `H:\tool\数字蚕室-r49-模拟导演与成品预览-开发交接.md`（888 行，第 1–26 节）。
> 仓库里原有的 `CURSOR_IMPLEMENTATION_HANDOFF.md` 已过期，以本文为准。

---

## 0. 一句话现状

仓库里是一个**单文件、零构建、零依赖**的网页应用：`docs/index.html`（18,727 行 / 890,228 B），左边是蚕轨迹描图器，右边嵌入式「Digital Habitat 数字蚕室」（织网单元、孔洞、无缝成片、蚕、导演编排、取景框、导出）。当前版本 `r49z-16`，HEAD 提交 `097dcaf`，已发布在 GitHub Pages 且线上字节与哈希与本地一致。

---

## 1. 硬约束（违反任何一条都会把项目弄坏）

1. **不引入构建步骤、不拆文件、不加 npm 依赖。** 全部逻辑在一个 HTML 的 13 个 `<script>` 块里，语法只用浏览器直接能跑的 ES2017 以内写法（沿用现有风格：`function`、`var/const`、字符串拼界面）。
2. **三份副本必须完全一致**（页面是从 `docs/index.html` 发布的，另两份是给人直接打开的）：
   - `docs/index.html`
   - `editor/silkworm-tracer.html`
   - `editor/蚕轨迹描图器.html`
3. **纯前端、`file://` 也要能跑。** 任何 `fetch`／模块化／绝对路径资源都会让本地双击打不开。
4. **工程数据结构只增不改**：`exportHabitat()` 存、`importHabitat()` 读，字段缺失要能兜底（老工程能打开）。
5. **改 UI 文案要顺手改说明书** `docs/使用说明.html`（页脚版本号 + 对应小节），否则用户看到的和实际不一致。

---

## 2. 仓库与交付物

| 项目 | 值 |
| --- | --- |
| 本地仓库 | `H:\tool\silkworm-trajectory` |
| 远端 | `https://github.com/yuculikedogandfish-droid/silkworm-trajectory.git`（分支 `main`） |
| 线上 | `https://yuculikedogandfish-droid.github.io/silkworm-trajectory/` |
| 主程序 | `docs/index.html` — 890,228 B / SHA256 `492F2FE68AD8557EF03E3C602A62E619316BDDBEE948DFE679C0238207D61032` |
| 说明书 | `docs/使用说明.html` — 2,101,000 B / SHA256 `EDD3594D…`（页脚 r49z-16，第 16 节讲过孔洞修复） |
| 三副本 | 上述两份 editor 副本与 `docs/index.html` 逐字节相同 |
| 历史提交 | `1e36760`(r49z-14) → `8423f9d`/`c495293`/`400d897`(r49z-15) → `3b979c4`/`ecbdda9`/`097dcaf`(r49z-16) |

`docs/` 里另有 `路线织造.html`（独立旧页面，保留不动）、`蚕轨迹描图器_使用说明.pdf`（旧导出，不随版本更新）。

---

## 3. 架构地图（按行号从上到下，行号会漂移，请按名字 grep）

| 区域 | 大约行 | 干什么 |
| --- | --- | --- |
| HTML 结构 + CSS | 1–~4800 | 左侧描图器面板、右侧 habitat 面板、`.row` 一行一个控件 |
| 描图器逻辑 | ~800–7900 | 参考图识别、墙/丝路、轮廓、导出 |
| `weaveCellSpecAt()` | 8056 | 随机生成一格的花纹规格：`notch`（缺口）、`islands`（大圆孔）、`outline` |
| `weaveStrokePts()` | 8296 | 折线描边，`bez=true` 时用二次曲线过中点（丝更柔） |
| `weaveThread()` | 8483 | 生成一根根丝的路径点（带壁面反弹、孔洞避让） |
| `weaveCellContent()` | 8917 | **最核心**：一格的所有丝迹点 → `content{cell, paths, walls}`，含孔洞收口、跨孔加密、断弦 |
| `holeFree / resolveOutOfHoles / clampCell / segHitsHole` | 9021–9147 | r49z-16 的孔洞合规层（见第 5 节） |
| `buildWeave()` | 9209 | 建格：清缓存、生成 `(0,0)` 格、写 `agent.sample` |
| `addWeaveMosaic()` | 9318 | 「铺块群 5×5」，读 `#habMosaicTile` 单块边长 |
| `seamGroupFor()` | 9517 | 「接成一片」：把多块并成一张并集织场（`SEAM.map` 缓存） |
| `drawWeave()` | 9605 | 每帧画一块：生长阶段画矢量，`u≈1` 走位图缓存 |
| `weaveWallProject()` | 9956 | 把点推回孔缘/轮廓外的投影 |
| `weaveRasterFor()` | 10159 | 离屏位图渲染 + `content.__rmap` 缓存表 |
| `exportHabitat()` / `importHabitat()` | 15042 / 16280 | 工程存读 |
| `window.__studioHabitat`（`H`） | 16483 | 调试/QA 钩子（第 7 节） |
| 选择框 / 图层 / 分组 | ~18100–19200 | `window.__layerSel`（`set/clear/size/bbox/editing`） |
| 右栏按钮事件 | 18800 起 | 每个按钮一个 `btn('id', fn)` |

### 数据模型速查

```js
agent = {
  id, kind: 'weave',
  x, y, w, h,            // 世界坐标，中心点 + 尺寸
  rot,                   // 弧度
  seed, tone, coverage,  // 外观随机源
  u,                     // 0..1 织到哪
  gap,                   // 块缝（默认 6–10）
  seam, seamMode,        // 无缝组 id / 'merge' | 'edge'
  custom: { walls, paths, shapes },   // 手画覆盖：'0,0' 一格一份
  cache: Map,            // weaveCellContent 的缓存，key 含尺寸/seed/tone/孔洞签名
  mosaicBatch, mosaicHome,            // 铺块群用：批次 / 原始位置尺寸
  hideSilk, tileField, strata
}
cell   = { w, h, ix, iy, notch, notchPts, islands[], holes[], outline }
content= { __gid, cell, paths:[{pts:[{x,y}], a, b, custom?}], walls, seed, blank, dens, densMode, widthK }
```

---

## 4. 渲染与缓存（改这里最容易踩坑）

- **两套画法**：`u < 0.9999` 用矢量逐点描（会随 u 增长）；`u >= 1` 用 `weaveRasterFor()` 生成的离屏位图（每帧只 blit）。所以“看起来糊/闪”通常是位图分辨率问题，不是丝路问题。
- **位图上限**：`pxW = clamp(格子在屏幕上的宽 * v.s, 256, 2048)`，导出时（`habitat.composing`）上限 4096。块很大时靠这个兜内存。
- **位图缓存 key**：`content.__rmap` 按 key 存（LRU 18），`tone` 在 key 里按 0.05 归档。别退回单槽缓存，那会让 25 块每帧重画 25 遍（历史 bug：78ms/帧）。
- **生长缓冲**：`agent.__growMap['i,j']`，key 里带 `content.__gid`。改丝向/密度重建 content 后必须换 gid，否则会接着旧图补画。
- **兼容缓存**：`SEAM.map` 最多 4 组，key 里含孔洞签名、旋转、tone、u 相关项。改“接成一片”的几何一定要同步改 key，否则显示旧结果。
- **性能预算**（本机实测，25 块）：默认单块 ~6.3ms/帧；单块 600px ~11.2ms/帧；单块 5000px ~34ms/帧；建组 ~11ms。超过 ~20ms 就要怀疑缓存失效。

---

## 5. 三个必须知道的“为什么”（别改回去）

1. **孔洞合规层（r49z-16，最关键）**
   孔是随机生成的，**会互相重叠**。旧写法“逐孔推出”会让点在两孔之间来回弹，最后仍留在孔里；后面的“夹进矩形”还会把点再拉回孔内。现在的顺序是：
   先矩形/轮廓收口 → 再 `resolveOutOfHoles()`（`holeFree` 同时判**所有**孔/缺口/轮廓，留 1.2px 余量；不行就沿孔缘 48 角度 × 6 级半径采样取最近合法点；仍无解返回 `null`）。
   最后整条折线再走一遍 `segHitsHole()` 总扫：相邻两点都在孔外、中间扎进孔里 >2px，就**断开成两段**。
   验收口径：25 块 52 个孔 `孔内点 0 / 跨孔弦 0`；`接成一片` 后 52 个孔 `inside=0`、最小余量 1.25px。改孔相关逻辑后请重跑第 7 节的“孔洞体检”脚本。

2. **接成一片的孔洞坐标**
   `seamGroupFor()` 把每块孔换算到并集坐标系时必须减并集中心 `mcx/mcy`，不是只减组原点。少减这一下，对称方阵看不出来，一“捏缝”整片孔就整体偏移（历史 bug：孔里长丝）。

3. **接成一片的进度**
   `seam.u` 必须每帧从各块 `u` 取最小并刷新缓存命中时返回的 `info.u`。只在建组时算一次，会导致播放/拖时间轴时整组不长。

---

## 6. 改代码的固定动作（照做，别省）

```
1) 找锚点：Grep 函数名，不要靠行号（会漂）。
2) 改完立刻：node --check 全部 <script>（第 7.1 节脚本）→ 期望 blocks 13 / bad 0。
3) 任何改几何的行为都要 agent.cache = new Map() 再 buildWeave(agent)；
   任何改显示的行为最后 sig = ''; refresh(true)（或 H().repaint()）。
4) 破坏性编辑前 pushUndo()（撤销栈），按钮里调用 H().pushUndo() 也行。
5) 三副本同步 + 说明书 + 版本号（r49z-NN）+ 交接文档追加一节。
6) 发布按第 8 节，线上字节数与 SHA256 必须和本地一致才算完。
```

**风格要求**：中文注释写“为什么”（踩过什么坑），不写“做了什么”；新增 UI 放右栏对应分组里，一个 `div.row` 一行；提示优先用 `say()/toast()/hint()`，不要 `alert()`（除了明显的用户错误）。**交互设计原则：把参数决定权留给用户**（例如单块边长、缩放百分比都可填，留空走自动），并且尽量给“两个版本可切”而不是替他定死。

---

## 7. 本地调试手册（Playwright / CDP 都适用）

### 7.1 语法检查（先跑这个）

仓库里已经有 `tools/check-js.py`（本次交接一并加上的），内容如下，`python tools/check-js.py` 即可：

```python
# -*- coding: utf-8 -*-
import io, re, subprocess, os, tempfile
P = r'H:\tool\silkworm-trajectory\docs\index.html'
s = io.open(P, encoding='utf-8').read()
blocks = re.findall(r'<script(?:[^>]*)>(.*?)</script>', s, re.S)
print('blocks', len(blocks))
bad = 0
for i, b in enumerate(blocks):
    if len(b.strip()) < 10: continue
    f = os.path.join(tempfile.gettempdir(), 'chk_%d.js' % i)
    io.open(f, 'w', encoding='utf-8').write(b)
    r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
    if r.returncode != 0:
        bad += 1
        print('BLOCK %d FAIL' % i); print(r.stderr[:800])
print('bad', bad)
```

期望输出 `blocks 13` / `bad 0`。注意：HTML 里内联的 `<script>` 块有 13 个，拆分检查能抓到 99% 的语法错。

### 7.2 关键钩子（页面里 `H = window.__studioHabitat`）

| 钩子 | 用途 |
| --- | --- |
| `H.agents()` | 全部对象（**函数**，返回活数组，可原地改 `x/y/w/h/u`） |
| `H.repaint()` | 同步重绘（可用来计时） |
| `H.buildWeave(a)` / `H.weaveCellContent(a, ix, iy)` | 重建 / 取某格内容（`content.paths` 是真相） |
| `H.view()` | `{px, py, s, cx, cy}` 世界↔屏幕换算 |
| `H.camPreviewRect()` / `H.camAspect()` / `H.camRes()` / `H.camFit()` | 取景框与导出分辨率 |
| `H.export()` / `H.import(data)` | 工程存读往返 |
| `H.seamInfo(id)` | 并集中心/尺寸/孔洞清单/units |
| `H.seamProbe(id)` | 每个孔的“丝迹点 inside 数 + 最小余量” |
| `H.seamGaps(ids?)` | r49z-17：`{overlaps,min,max,same,pairs}`；接片/排缝后 `overlaps` 必须是 0 |
| `H.seamLayout(ids, gap)` | r49z-17：按世界单位排一次缝，返回 `{n,gap,pushed,cols}` |
| `H.seamRepair(ids)` | r49z-17：只推开压在一起的块，返回次数 |
| `H.seamRotAllState()` / `H.rotateUnits(ids, pivot, deg)` | 成片旋转 |
| `H.cacheKeys(id)` / `H.cachedCell(id, ix, iy)` | 缓存排查 |
| `window.__layerSel` | 选择集：`set(ids) / clear() / size() / bbox()` |

### 7.3 三条通用脚本模板（`page.evaluate` 里直接用）

```js
// A. 干净场景 + 铺块群
await page.goto('file:///H:/tool/silkworm-trajectory/docs/index.html');
await page.evaluate(() => localStorage.clear());
await page.reload(); await page.waitForTimeout(900);
await page.evaluate(() => {
  document.querySelector('#habMosaicTile').value = '600';   // 留空=自动铺满
  document.querySelector('#habAddMosaic').click();
});

// B. 全选 + 接成一片
await page.evaluate(() => {
  const H = window.__studioHabitat;
  window.__layerSel.set(H.agents().filter(a => a.kind === 'weave').map(a => a.id));
  document.querySelector('#habSeamGo').click();
});

// C. 孔洞体检（改孔逻辑后必跑；期望 inside 全 0、chord 0）
const r = await page.evaluate(() => {
  const H = window.__studioHabitat;
  let pointInside = 0, chordBad = 0;
  H.agents().filter(a => a.kind === 'weave').forEach(a => {
    const c = H.weaveCellContent(a, 0, 0);
    const holes = (c.cell.islands || []).concat(c.cell.notch ? [c.cell.notch] : [])
      .concat((c.cell.holes || []).filter(h => !h.pts));
    c.paths.forEach(p => {
      p.pts.forEach(q => holes.forEach(o => {
        const rr = (o.r != null ? o.r : Math.max(o.rx || 0, o.ry || 0));
        if (Math.hypot(q.x - o.cx, q.y - o.cy) - rr < 0) pointInside++;
      }));
      for (let i = 1; i < p.pts.length; i++) {
        const A = p.pts[i - 1], B = p.pts[i], L = Math.hypot(B.x - A.x, B.y - A.y);
        if (L < 1e-6) continue;
        const ux = (B.x - A.x) / L, uy = (B.y - A.y) / L;
        holes.forEach(o => {
          const rr = (o.r != null ? o.r : Math.max(o.rx || 0, o.ry || 0));
          let t = (o.cx - A.x) * ux + (o.cy - A.y) * uy; t = Math.max(0, Math.min(L, t));
          const d = Math.hypot(A.x + ux * t - o.cx, A.y + uy * t - o.cy);
          if (rr - 2 - d > 0.5 && t > 2 && t < L - 2) chordBad++;
        });
      }
    });
  });
  return { pointInside, chordBad };
});

// D. 取色（判断某个世界坐标亮不亮；孔心应≈0）
const lum = await page.evaluate(() => {
  const H = window.__studioHabitat, v = H.view();
  const ctx = document.querySelector('#habWorld').getContext('2d');
  const d = ctx.getImageData(Math.round(v.px(0)), Math.round(v.py(0)), 1, 1).data;
  return Math.round(0.2126 * d[0] + 0.7152 * d[1] + 0.0722 * d[2]);
});
```

### 7.4 三个已踩过的坑（别重复踩）

1. **合成 `PointerEvent` 不可靠**：`toWorld(e)` 与实际 `clientX` 口径不一致（实测 pointerdown 拿到 `p=(-126,-130)` 而预期 `(320,320)`）。要验证拖拽，用真实鼠标且先把画布滚进视口；否则优先“设 DOM 值 + `click()`”。
2. **`u` 会被时间轴每帧重置**：`H.agents().forEach(a => a.u = 1)` 只在同一帧有效，截图前请在同一 `evaluate` 里 `repaint()` 后立刻 `toDataURL`/`getImageData`。
3. **画布在页面下方**：截图前 `#habWorld.scrollIntoView({block:'center'})`，否则 clip 区常在视口外，`page.screenshot` 会报 “Clipped area is outside”。

---

## 8. 发布（Windows + 网络受限环境）

```powershell
cd H:\tool\silkworm-trajectory
Copy-Item docs\index.html editor\silkworm-tracer.html -Force
Copy-Item docs\index.html 'editor\蚕轨迹描图器.html' -Force
Get-FileHash docs\index.html,editor\silkworm-tracer.html,'editor\蚕轨迹描图器.html' -Algorithm SHA256   # 三个必须一样

git add -A
git -c user.name="yuculikedogandfish-droid" -c user.email="yuculikedogandfish-droid@users.noreply.github.com" `
    commit -m "r49z-NN: 一句话说清改了什么"
```

推送要走隧道（直连会 TLS 断流）。**python 必须用全路径**，否则 `Start-Process` 会静默失败：

```powershell
$py='C:\Users\54364\AppData\Local\Doubao\User Data\sandbox_runtime\bases\fa694f517e5995233c80a9a8db5212c2\python\python.exe'
Start-Process $py -ArgumentList @('tools\gh-tunnel.py','--port','8899','--map','github.com=4.237.22.38,api.github.com=20.200.245.247') -WindowStyle Hidden
Start-Sleep 6
git -c http.proxy=http://127.0.0.1:8899 -c https.proxy=http://127.0.0.1:8899 -c http.version=HTTP/1.1 -c http.postBuffer=52428800 push origin main
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force
```

- `--map` 语法是 `host=IP,host=IP`，**不是** `IP:443:host`。
- 可用 IP 轮换：`github.com` = `4.237.22.38` / `20.200.245.247` / `140.82.112.3`；`api.github.com` = `20.200.245.247` / `140.82.114.3`。
- 报 `OpenSSL SSL_read: unexpected eof` 或 `Proxy CONNECT aborted` 就**换一个 IP 重试**（同一 IP 可能连上又断）。最多 3 轮，别死磕。

线上核验（Pages 构建约 1–2 分钟，必须比字节 + SHA256）：

```powershell
$f="$env:TEMP\online.html"
for($i=1;$i -le 10;$i++){
  curl.exe -sL --http1.1 -H "Accept-Encoding: identity" --max-time 60 -o $f ('https://yuculikedogandfish-droid.github.io/silkworm-trajectory/index.html?cb=' + [guid]::NewGuid())
  Start-Sleep 10
  if((Get-Item $f).Length -eq (Get-Item docs\index.html).Length){ break }
}
(Get-FileHash $f -Algorithm SHA256).Hash; (Get-FileHash docs\index.html -Algorithm SHA256).Hash
```

说明书 `2.1MB`，一次常下不完，用 `curl -C -` 断点续传（同一个 URL 反复续）：

```powershell
curl.exe -sL -C - --http1.1 -H "Accept-Encoding: identity" --max-time 120 -o $g ('https://yuculikedogandfish-droid.github.io/silkworm-trajectory/使用说明.html?cb=' + [guid]::NewGuid())
```

---

## 9. 待办 / 已知限制

| 项 | 状态 |
| --- | --- |
| 拖选框四角等比缩放 | **没做**。四角手柄和单块编辑手柄抢事件，且 headless 下坐标口径对不上，已回滚。现有替代：右栏「整组缩放」百分比 + 按钮。若要做，建议只在“大框选模式”下出现手柄。 |
| 块群很大时的性能 | 单块 600px 25 块 ~11ms/帧、5000px ~34ms/帧。超过建议减少块数，或调低 `strata` / 密度。 |
| 孔里看到的淡直线/网格 | 是「显示场地格线」画在丝底下的参考线，取消勾选即消失；孔缘亮圈是壁痕，不是杂线。 |
| 导出清晰度 | 位图上限编辑 2048 / 导出 4096；再往上拉近会糊。 |
| 移动端 | 没有做触摸适配，移动端只能看。 |

---

## 10. 给 Cursor 的提示词模板（直接粘）

**模板 A：修一个具体现象**

```
仓库：H:\tool\silkworm-trajectory（单文件应用 docs/index.html，18727 行，无构建）。
现象：<用户在页面上的具体操作 + 看到的画面>。
要求：
1) 先用 Grep 找到相关函数（不要按行号），读清楚 weaveCellContent / drawWeave 这条链路。
2) 只改必要的几行，保持 ES2017、零依赖；新增逻辑写中文注释说明“为什么”。
3) 改完运行 tools/check-js.py，必须 blocks 13 / bad 0。
4) 用 Playwright 打开 file:///H:/.../docs/index.html，localStorage.clear() 后复现，给出改前/改后的量化对比（亮度、点数、ms/帧）。
5) 改完同步三副本 + 说明书页脚版本号 + 在 CURSOR_HANDOFF_r49z16.md 末尾追加一节说明根因。
6) 不要自动 push，把改动和验证结果列给我确认。
```

**模板 B：加功能（UI）**

```
在右栏「操作」分组、<某个按钮> 上方加一个 <控件>，默认值 <x>，留空/无效时回落到自动值。
交互要求：把参数决定权交给用户，不要替他定死；变更立即生效，不需要二次确认。
实现要求：读参数 → 走 <函数> → pushUndo() → 清缓存 → repaint；文案与现有一致（中文、短句）。
完成后给出：控件位置截图、默认/自定义两组的实际数值证明。
```

**模板 C：只做审查（不改代码）**

```
只审查，不要改代码：检查 docs/index.html 里 <模块> 的 <问题类型>（越界/缓存失效/性能/NPE）。
输出格式：现象 → 证据（行号+代码片段+实测数字）→ 影响范围 → 建议改法（最小 diff）。
没有实测证据的猜测请标注“待验证”。
```

---

## 11. 文档索引
| 文件 | 内容 |
| --- | --- |
| `CURSOR_HANDOFF_r49z16.md` | 本文：接手必读 |
| `H:\tool\数字蚕室-r49-模拟导演与成品预览-开发交接.md` | 888 行历史台账（第 1–26 节，含 r49z-14/15/16/17 的根因、数据、命令） |
| `docs/使用说明.html` | 面向用户的说明书（第 16 节孔洞修复、第 17 节亮度下限与组内间隙） |
| `SPEC_WEAVE_ENGINE_2026-11-16.md` | 早期织网引擎规格（部分已过时，看概念可以） |
| `PLAN_LED_WEAVE_2026-11-16.md` | 早期 LED 织网计划（历史） |

---

## 12. r49z-17 变更（本文写完后追加）

版本 r49z-17 · 主程序 902,514 B · 三副本 SHA256 `217ECC7653AF9C6A…`。

**A. 丝线亮度能压到近乎全黑**
- 根因：`silkAlpha(base, lo, hi, gain)` 把 gain 乘在**单根** alpha 上；一个格子几万根丝在 `look.comp='lighter'` 下相加，单根再淡也会累计饱和（0.3× 只是略暗）。
- 现在 `drawWeave` 拆两个量（行号会漂，按名字找）：
  - `gainL = clamp(look.gain,0,1)` → 整块贴回主画布时 `ctx.globalAlpha` 乘一次（矢量在 `grow.cv` 的 drawImage，位图在 seam / edge / 普通三条分支的 drawImage）。**改这块时三条分支都要盖到**，漏一条就会“某档亮度不对”。
  - `gainH = max(1, look.gain)` → 仍乘单根 alpha，保留 >1 变亮的手感。1.0× 时两者皆 1 ⇒ 与旧版逐像素一致（回归口径）。
  - `weaveRasterFor()` 同样：`gainH` 烤进位图，`gain<1` 不烤。
- 下限：`SILK_RANGE.silkGain.min` 0.3→0.05；`#habSilkGain`/`#habUnitGain` 的 min/step 0.05；读数 `.toFixed(2)`；`#habWeaveTone` 0.4→0.15；`light` 下限 0.16→0.06。
- 实测亮像素：1.00× 32503 → 0.5× 20675 → 0.3× 10306 → 0.1× 2384 → 0.05× 2094。

**B. 无缝组内间隙（pt / mm / px，两位小数）**
- 控件 `#habSeamGap` + `#habSeamGapUnit` + `#habSeamGapGo`，在右栏「无缝相邻衔接」按钮下面。
- `layoutSeamGap(list, gap)`：组局部系内分列（x 中心差 ≤2 同列）→ 列内自上而下贴 gap → 列间贴 gap → 写回 → `repairSeamOverlaps` 兜底。
- 缝是**几何缝**（块真排开），不是叠黑线；并集织场仍是一张，两侧花纹对得上。
- 96dpi 换算：pt ×1.3333、mm ×3.7795。实测 25/22/20/18 pt → 33.33/29.33/26.67/24.00 单位，`same=40`、`overlaps=0`；反复改不漂移。
- `habSeamGo` 放宽相邻判定：同属一个 seam 组的块即使被排开到 >28 也不再报“隔着距离”。

**C. 接片重叠（用户报的 bug，两个真因）**
1. **亚像素**：seam 裁切框原为浮点 `rect(px(axb), …, awb*v.s, ahb*v.s)`，相邻两块在同一条边上各盖半个像素 → 那一列丝画两遍 → 比旁处亮的细线。改为整像素取整且相邻块共边（右块 `sx0 == 左块 sx1`）。**别改回浮点**。
2. **本来就压着的块没人管**：`closeSeamGaps()` 只吃正缝（0.4<g≤28）。新增 `repairSeamOverlaps()`，`habSeamGo` 在捏缝之后调用并报数。

**D. 新增 QA 钩子**：`H.seamGaps(ids?)` / `H.seamLayout(ids, gap)` / `H.seamRepair(ids)`（见第 7.2 节表）。

**E. 交付**：三副本同步、说明书页脚 r49z-17 + 第 17 节、`数字蚕室-r49-…-开发交接.md` 第 26 节；`python tools/check-js.py` → `blocks 13 / bad 0`。

## 13. r49z-18：实时数值 + 性能（Cursor 接手要点）

- **实时**：`#habSeamGap`/`#habSeamGapUnit` 的 `input`（180ms 防抖）+ `change` 直接调 `layoutSeamGap`，一串输入只 `pushUndo` 一次；读数写 `#habSeamGapNote`。
- **性能六处**：① weave 分支视口剔除（旋转 AABB，pad 52）；② 生长期 `needClip = edgeMode || wallsVisible || lu >= 0.9999` 才 clip；③ 位图 key 用 `gainH`（调暗在贴图时乘）；④ `weaveRasterStep` 分档；⑤ key 拆 `keyNoW` + 近尺寸旧图顶替 + 每帧 4 张预算（`weaveRasterSchedule` 补帧，链上限 120）；⑥ 三块覆盖层与 `fit()` 的排版读取全部缓存化（`ResizeObserver`/`resize`/`pointerdown` 失效）。
- **别踩**：`fit()` 依赖 `__wrapBox` 缓存，动了 `#habWorldWrap` 布局要手动失效；`habitat.composing` 下禁止顶替图；改选中装饰要同步调剔除 pad。
- 实测见主交接文档第 27 节；语法 `blocks 13 / bad 0`。

## 14. r49z-19：按组的组内间隙 + 组上右键 + 两组贴边（Cursor 接手要点）

- **分堆**：`seamGapPartitions(list)` 先把织网块按 `groupOf(id)`（= `store.member[id]`）分堆；未编组的按「相邻连通」连簇（中心距 ≤ 各自半宽之和 + 28）。每堆 ≥2 块才排。
- **按堆排**：`seamGapApplyTo(list, gapWorld)` 逐堆 `layoutSeamGap(堆, gap)`，排完按该堆包围盒中心回正（原地膨胀，不往右下漂）；`parts.length > 1` 时再 `separateParts(parts)` 做最小避让（真叠上才沿穿透较小轴推开，量＝穿透 + 0.5，最多 3 轮）。
- **入口统一**：`habSeamGapGo`、`seamGapLiveApply`、`seamGapLiveNote`、组菜单全部走 `seamGapApplyTo` / `seamGapStatsParts`（统计按堆聚合，组与组之间不算重叠）。
- **跳过规则**：堆里有 `a.locked` → 整堆不动；`p.gid && p.every(hiddenOf)` → 整组隐藏不动；两者都会在读数/toast 里报一句。
- **组行 UI**：`render()` 的组头新增 `<button data-gmenu="gid">⋯</button>`（在 ✕ 之前，margin-left 6/8 拉开）；`tree` 上新增 `contextmenu` 监听 → `openGroupMenu(gid, x, y)`，菜单复用 `.lay-menu`/`menuEl`/`closeMenu`，按钮 `white-space:nowrap`，位置默认 `left = x - w`（往左弹，别压住右侧图层列表）。
- **组间贴边**：`alignGroupsBetween(mode, gapWorld)`，mode = `h`（右组贴左组右边）/ `v`（下组贴上组下边）/ `ch`（竖直中心对齐）/ `cv`（水平中心对齐）；`groupsInSelection()` 只认恰好两组，`groupBox()` 用 `unitBox` 的旋转 AABB；整组刚性平移 + `pushUndo` + `save` + `sig=''` + `refresh(true)`。
- **实测**：25 块不编组 = 1 堆、缝 146.66～146.67（老行为）；编两组（10+15）填 20pt = 2 堆、35 处缝一致、重叠 0，两组原来互压 15 单位变成刚好让开；同值再触发 drift 0；50 块两组连改 5 次每次 15–26 ms。
- **别踩**：`seamGapStats` 是「一堆之内」的量，跨组要用 `seamGapStatsParts`；位图/排版缓存那套与本节无关，别混着改。

## 15. r49z-20：修「10×10 排完缝变成一条」（分列容差 / 左缘对齐 / 行顶对齐）

- **症状**：框选 10×10 填组内间隙，结果被拉成一条又长又薄的带子（或挤成竖条），不再是方阵。
- **根因**：`layoutSeamGap` 分列容差写死 `<= 2` 单位。块的位置有几单位抖动（手拖、阵列缝非整数、旋转块投影差）→ 一列被拆成多列；列数一多，每条竖缝都再加一次 gap，宽度按列数量级膨胀。
- **修法**（都在 `layoutSeamGap` 内）：
  1. 分列容差 `Math.max(2, (last.hw + it.hw) * 0.35)`，`last.hw` 是该列平均半宽（逐块更新）；真相邻列（间距 ≥ 一块宽）不会被误并。
  2. 列内左缘贴齐：`k.cx = cursorX + k.hw`（原来只加同一个 `dx`，块自身的横向抖动原样留下）；`cursorX += max(2*hw) + gap`。
  3. 行顶对齐：`topAll = min(cy - hh)`；某列起点 `t0` 与 `topAll` 差 < `pitch*0.34` 时贴到 `topAll`，差半块/整块（故意错砖）保持 `t0`。
- **实测**（10×10，块 225，缝 12→20）：jitter 0/±3/±8 全部 10 列×10 行、2205×2205（改前 ±3 时是 **70 列、16905×1452**）；块 80 填 20pt → 960×960、缝 26.67（180 处一致）、重叠 0；200×100 扁块阵列 10×10 保持 1980×1080；整片转 35° 仍是方阵（外框 3107×3107）。
- **回归**：25 块两组 20pt 仍 146.66～146.67 / 重叠 0；gap 0 → min 0、重叠 0；Ctrl+Z 25/25 复位；50 块两组连改 5 次 20～45 ms。
- **别踩**：`cols` 里存的是 `cx / hw / items`，`hw` 会随合并更新；行顶对齐的 0.34 阈值是有意留的（再大就会吃掉半块错位）。

## 16. r49z-21：10×10 排完仍是 10×10（行/列双向聚类 + 选主轴）· 四个入口并成一条

- **症状（用户实拍）**：100 层被铺成约 4:1 扁长块面；同时反馈「实时调没反应、点应用才有反应」，要求各入口一致不冲突。
- **根因（本地复现）**：10×10 奇数行整体右移半块（砖墙）→ 原始 x 层级 **20**、y 层级 10。旧 `layoutSeamGap` 是「先分列、列内往下贴」，认死同一 x 即同一列 → 20 列 × 5 行，bbox 2701×699（约 3.9:1），与照片同形；而缝的一致数/重叠全正常（缝排对了，错的是行列认法）。两批块拼缝错开半块、手拖几像素都会造出同样的 x 层级翻倍。
- **修法 1（`layoutSeamGap` 全重写，r49z-21）**：
  - `clusterOf(key, half)` 双向聚类：按 `cy/hh` 得 `rows`、按 `cx/hw` 得 `colsAxis`，容差 `max(2, (last.half + it.half) * 0.35)`。
  - 两个候选：`buildRowMajor()`（行＝聚类行，列＝行内按 cx 名次）、`buildColMajor()`（列＝聚类列，行＝列内按 cy 名次）。
  - 用**原始块面长宽比**投票：`aspect0 = (bR-bL)/(bB-bT)`，`aspectOf(g) = (C*mw+(C-1)*gap)/(R*mh+(R-1)*gap)`，`err = |log(aspect/aspect0)|`；`err(B) < err(A)*0.92` 才换列优先，打平（±8%）时取 `C*R` 空位更少的一种。返回多带 `rows` 与 `dir`。
  - 放置：`colW[c]=max(2*hw)`、`rowH[r]=max(2*hh)`，`xs/ys` 从原 bbox 左上起累加 `+gap`；每块 `cx = xs[c]+hw`、`cy = ys[r]+hh`（格内左上对齐）；再 `F.toWorld` + `repairSeamOverlaps`。
- **修法 2（一致性，r49z-21b）**：
  - `seamGapApplyTo` 收集 `grids[]`（每堆 n/cols/rows/dir），返回最大那堆的 `cols/rows/dir`。
  - 组菜单「按 X 只排这一组」「组内间隙…」：`sig=''; save(); render()` → **`refresh(true)` + `seamGapLiveNote(r)`**（原来只刷图层列表，画面要靠别的操作才重画 → 用户看到的“点了没反应”）。
  - `seamGapLiveNote(applied)`：生效后读数首行加绿字 **「已实时重排 N 块（C 列 × R 行 · K 堆）」**，块面跑出视野时也能从数字确认生效。
  - `Hq.seamLayout(ids, gap)` 不再直调 `layoutSeamGap`，改走 `seamGapApplyTo`（分堆/包围盒回正/组间避让一致），返回 `{n,gap,pushed,parts,cols,rows,dir,skipLocked,skipHidden}`。
  - `layoutSeamGap` 现在只有 1 个调用点（`seamGapApplyTo` 内部）。
- **实测**（1440×900，砖墙 10×10＝100 块，块 120）：原始 x20/y10、1235×1170 → 慢打字 16.6pt（每字 0.3s，真键盘）→ **10 列 × 10 行、1279×1279、缝 22.13（180 处一致）、重叠 0**；「应用」同场景 10×10 / **31 ms**；组行右键 →「组内间隙… 20」→ 10×10 / 1320×1320 且读数刷新；连改 4 次（10→16pt）每次 **25～39 ms**；gap 0 → min 0 / 180 处一致 / 重叠 0；Ctrl+Z 一次回到上一串输入前（16.6pt 版 100/100 块逐块复位）；钩子 vs 面板同填 33.33px → bbox 1380×1380、缝 33.33、重叠 0，**same: true**。
- **回归**：jitter 0/±3/±8 → 10×10、2205×2205；200×100 扁块 → 1980×1080；rot35° → 3107×3107；25 块两组 20pt → 146.66～146.67 / 重叠 0 / 组间不合并；50 块两组连改 5 次 24～50 ms。
- **别踩 / 待查**：「实时没反应」在本地用真键盘慢打字（320ms/字）无法复现（读数与坐标逐字变化）。已知的真实不一致是组菜单只 `render()` 不重画，已修；其余可能（0.01 step 的 spinner 看不出变化、块面跑出视野、浏览器缓存旧页）无证据，别当结论。
- **测试脚本**：`t30_brick_live.js`（砖墙 + 真键盘）、`t33_consistency.js`（实时/组菜单/钩子三方对照）、`t34_brick_apply.js`（应用耗时 + gap0）、`t35_undo_burst.js`（撤销按突发分组）。注意 `browser_run_code_unsafe` 的文件内容必须是裸 `async (page) => {…}`，不能包 IIFE。

## 17. r49z-22：铺块群可填 几×几（默认 5×5，记上次）

- **诉求**：「铺块群」除了默认 5×5，还要能自己填行列。
- **改法**：
  - 面板新增一行 `块群行列 [列] × [排]`（`#habMosaicCols` / `#habMosaicRows`，1–20，默认 5/5），下面一行小字提示「默认 5×5；单批最多 120 块」。两个 input 必须 `min-width` + `flex:0 0 auto`，否则被 `.row` 的 flex 挤到 21px，字看不见。
  - `addWeaveMosaic()` 的行列改为从输入框读（越界钳到 1–20，空/非法回落 5）；`total = cols*rows`；单批上限 **120**（超了把排数收到 `floor(120/cols)`，并在 toast 里说明）。
  - 按钮标签随输入实时变「铺块群 C×R（N 块同尺寸）」，被上限收到位时标签也显示实际值，`title` 里说明「你填的是 C×R＝M 块…」。
  - 行列存 `localStorage['habMosaicRC']`，重开页面沿用上次。
  - 提示文案里写死的「这 25 块」改成实际块数。
- **实测**：5×5（边长留空）→ 25 块、边长 63、横竖间距 73；8×6＋120 → 48 块、间距 130、边长全 120、耗时 1.09 s；3×4＋140 → 12 块、间距 150；20×20 → 自动收成 20×6＝120 块（耗时 2.5 s），按钮标签同步；重开页面仍是 8×6。连点两次仍是 12 块（pristine 批次被替换，旧行为不变）。
- **别踩**：面板 input 的 `width` 会被 flex 压缩，必须 `min-width`；单批别放开到 400，一块 20–30 ms，400 块要 10 s 干等。

## 18. r49z-23：取景框 ↔「自定义宽×高」双向联动

- **诉求**（用户实拍）：屏体 2048×1536 + 自定义宽高 2240×2240，比例那行已是「1:1 · 2240×2240」，但画布上的金色取景框仍是 4:3、读数仍写 2048×1536。「取景框实际大小和自定义宽高要相互联动同步，改变自定义宽高时取景框也要同步数据变化」。
- **根因**：`camAspect()` → `ledResolve()` 只读 `#habLedRes`（母版屏体），而「自定义宽×高」`#habVidW/#habVidH` 属于 `#habVidRes`＝custom（网页端导出）那一套，两套互不相通；`syncVidResUI()` 只改两行文案，从不调 `syncCamUI()`，所以框和读数都不动。
- **改法**：
  - `#habLedRes` 新增 `<option value="custom">自定义（跟随下面的宽×高）</option>`（`id=habLedResCustom`，文案实时写成「自定义（当前 2240×2240）」）；`ledResolve()` 遇到 `custom` 直接返回 `habVidDims()` 的 W/H（frames/fps 仍读 `#habLedFrames/#habLedFps`）。
  - `mirrorRes(fromSel, toSel)`：谁改谁作主。对面有同值档就直接跟；没有就切 `custom`，并把 `\d+x\d+` 拆进 `#habVidW/#habVidH`。`syncVidResUI(from)` 按 `from`（`'led' | 'vid' | 'dims' | 'init'`）单向镜像，避免互相覆盖成死循环。
  - 新增 `applyCamDims()`：手动锁定的取景框按新比例重塑——**中心不动、面积不变**（`w=sqrt(area*asp)`，`h=w/asp`，最小 24）；`habitat.camFollow!==false` 或没有 cam 时只刷读数。`syncVidResUI()` 末尾经 `window.__studioHabitat.camApplyDims()` 调它（跨闭包，走钩子）。
  - `syncCamUI()` 末尾新增一行实时读数 `#habCamLive`：「取景框：611 × 611 世界单位 · 1:1 · 输出 2240×2240 px（手动锁定）」，拖框时跟着变；`#habVidRatioNote` 的非 4:3 提示里带上当前比例。
  - 钩子新增 `camApplyDims()` / `camSyncUI()`。
  - 排版：`#habVidW/#habVidH` 原来是 `.row` 里的两个 input，窄栏（实测可用宽仅 210px）会折成两行、`×` 吊在行尾；改成「`自定义宽×高（px）` 一行标题 + 下面 2240 × 2240 并排一行」的内层 flex。
- **实测**（1600×1000，5×5 装进框后逐个改，控制台零报错）：2048×1536 → 706×529 / 1.333；2240×1536 → 738×506 / 1.458；**2240×2240 → 611×611 / 1.000**，`#habCamInfo`「取景框比例＝2240×2240」、`#habCamLive`「611 × 611 … 输出 2240×2240 px」、`#habVidRatio`「1:1 · 2240×2240」三处一致；LED 选 2419×1360 → 815×458 且视频栏自动 16:9；LED 选 2466×1333（视频表里没有）→ 视频切 custom 且宽高被抄成 2466/1333。五次改动取景框面积恒为 **373,404**。
- **别踩**：`syncVidResUI` 若无 `from` 参数做单向镜像，LED 选了视频表里不存在的档会被对面反向改回 custom，用户的选择当场被吞；改比例务必「保面积」而非「保宽度」（4:3→16:9 只保宽会把框顶出场地）。
- **测试脚本**：`t51_cam_link.js`（五档前后对照 + 读数）、`t52_cam_shot.js` / `t53_cam_shot2.js`（面板与画布截图）。

## 19. r49z-24：整组缩放边调边看（滑条 + 实时预览，松手定稿重织）

- **诉求**（用户实拍）：「整组缩放每次都点一下才看到效果，我要一边调一边看到画面实时跟随」。
- **改法**：
  - 面板 `整组缩放` 行下面新增 `#habScaleSelRange`（range 10–400 step 5，`accent-color:#7fe0a8`）+ `#habScaleLive` 实时读数行；`#habScaleSel` 与滑条双向同步。
  - 语义：百分比＝**相对本次调整开始时**的尺寸。基准 `scBase` 在第一次改数字/拖滑条时取一次（`scCapture`：各块 x/y/w/h + 外接框中心），之后同一轮（同一框选、8 秒内）反复改都从基准算，所以 135→140 不会变成 135%×140%。换框选、或停手 8 秒、或 undo/redo/import 后重置。
  - `scPreview(pct)`：按 k 直接改 `x/y/w/h`（真几何，选中框/图层尺寸/统计立刻跟上），同时设 `habitat.scalePreview = { ids:Set, k, base:Map, t }`；`sig=''; refresh(true)`。每次输入 25 块 **14 ms**、100 块 **32 ms**。
  - `weaveDraw()` 开头加预览分支：命中预览的块临时把 `agent.w/h` 换回基准尺寸（这样缓存 key 命中、裁切框也对），再以**块心**为中心 `ctx.scale(k)` 画旧位图——所以预览零重织（warm repaint 0 ms），视觉上就是整块跟着放大。`agent.seam` 的块跳过预览（并织场是组级的，缩放会错位），定稿时一起重织。
  - `scCommit(pct)`：清 `scalePreview` → 每块 `a.cache = new Map()` + `buildWeave(a)` → `save(); sig=''; refresh(true)`，读数从「实时预览」变「已按 X% 定稿」。触发：松手 520 ms 空闲 / `change` / 失焦 / 点「等比缩放」。
  - 撤销按「一次调整一步」：`scPreview` 首次取基准时 `pushUndo()`；`restoreSnapshot()` 里清 `habitat.scalePreview` 并调 `window.__scaleReset()`（清基准/上次百分比），避免撤销后旧 k 还贴在画面上。
  - 「等比缩放」按钮仍在：`scPct === pct` 时只定稿不二次放大（实测同值再点 168→168）。
- **实测**（1600×1000）：25 块 120px 填 135 → 162（14 ms，读数「实时预览 135%」）；松手 0.5 s → 「已按 135% 定稿…丝已按新尺寸重织」，`cache.size>0` 全命中；滑条连拖 140→210 八档 590 ms 跟手，落 252＝120×2.1（未叠加）；100 块填 170 → 110→187（32 ms）；预览中途 Ctrl+Z → 整组回 120、读数复位；撤销后再填 150 → 180（基准重取，无叠加）。
- **别踩**：预览故意不清缓存——清了就得重织（100 块冷重绘 726 ms，拖滑条会卡死）；「保清晰」靠定稿那一次。接成一片的组在预览阶段保持不变形是已知取舍（组级并织场的通用缩放没做），面板读数会写明「定稿那次一起重织」。
- **测试脚本**：`t60_scale_perf.js`（冷/热重绘基线）、`t61_scale_live.js`（25 块：输入/定稿/滑条连拖）、`t62_scale100.js`（100 块 + 截图）、`t63_scale_undo.js`（预览中撤销 + 撤销后重调）、`t65_scale_btn.js`（按钮不叠加 + 面板特写）。

## 20. r49z-25：块角「方正」三档（直角、边口收硬）· 200 多格不卡（去每帧强制排版）

**用户报的两件事**：①有些格子四角不够干净、没有尖锐直角感；②铺到两百多格以后卡。

**① 四角为什么是圆的（归因，实测）**
- 一条丝＝一段实测丝路缩到一格大小，那团丝本身是近圆的；织一格把它铺 3×3 份 → 整格是「九个圆团的并集」。
  四边中点盖满，**四角离最近团心约半格**，半径压不到角 → 远看是圆角方块。
- 第二重成因：丝在格边收笔（撞壁+顺壁滑）＋ `cwHalf = w/2 - 1.2`、`weaveAllowed(...,1.6)`、`ins0=1.0–2.8`
  的内收 → 最外一圈恒半亮，两块并排时毛边互渗，边发虚。
- 量化（读每格离屏位图 alpha，0–255，10% 角块 vs 10% 边中块）：自然档 **角 122 / 边 141**（角暗 13%）。

**② 落地（都在 `docs/index.html`，按名字 grep）**
- `#habCornerMode`（左栏「丝向均衡」下方）三档：`crisp`（默认，方正）/ `corner`（只补角）/ `natural`（= r49z-24 原样）。
  取值函数 `weaveCornerMode()` / `weaveCornerFillK()`（natural→0、corner→1、crisp→0.85）。
- `weaveCellContent` 里的**确定性 L 形补角**：每角 3 笔（corner 档 4 笔），沿一条边走进角（`ins` 内收、臂长 18%–34% 边长、7 段折线）再沿另一条边走出去，另加一笔斜插进角（8 段）；`corner:true` 标记，alpha 与正片同口径 ×0.9–0.95 × cornerK。
- `weaveRasterFor` 里的**边口收直带**（只在 crisp 且 `eo===0` 且非 mist 层）：四边内侧 `bandW = max(2, W*0.022)`、贴边 alpha `0.14+0.10*min(1,light/0.42)`、`0→a` / `0.42→0.5a` / `1→0` 三段渐变，`fillRect` 铺满整条边 → 四条带在角上叠加，角自然成直角。
  - **坑**：25d 曾把带宽提到 3.2%、贴边 alpha 0.26–0.46，直角是出来了但每格像被**描了一圈亮边**（比格内还亮）；25i 回调到 2.2% / 0.14–0.24 才既直又不描边。这条带别再加粗。
- `weaveAllowed` 方正档外框容差 1.6→**0.25**、撞壁内收 `ins0` `1.0+rng*1.8`→**`0.35+rng*0.9`**、`weaveCellContent` 收口 `edgeInset` 1.2→**0.3**（丝真的织到格边）。
- 缓存 key：`weaveCellContent` 的 `|cn<mode>`、`weaveRasterFor` 的 `|cn<mode>`；切档只 `invalidateWeaveSilk('content') + sig=''`，**不 rewindSim**（站在当前进度直接看）。工程存/读加 `cornerMode`（老工程缺字段默认 crisp）。
- 实测三档（同批格子）：自然 **122/141** → 只补角 **150/141** → 方正 **169/157**。

**③ 200 多格卡：主因是每帧一次强制排版，不是画丝**
- 基线（200 块＝两批 10×10、tile110、1600×1000）：播放中帧间隔中位 **30 ms**、平移 **36 ms**、点缩放 **45–49 ms**、静止也 **24.2 ms**；但 CDP 里 JS 只占一成多，`repaint()` 单测 0.9 ms → 说明另有固定开销。
- 真因：`frame()` 每帧 `world.getBoundingClientRect()`（**强制同步布局**）＋ `renderDrive()` 每帧改 5 处 DOM 文本与滑条 value（又一次布局）。整页有两边面板 + 200 行图层列表，每次重排都很贵。
- 四条改法：
  1. `__wrCache`：rect 每 **400 ms** 量一次，`__markInput`（指针/滚轮/键盘/表单/滚动/resize/visibilitychange，capture+passive）立刻作废。
  2. `renderDrive` 降到 **8 Hz**（`__driveAt`，120 ms）。
  3. **静止门**（`__lastInputAt` / `__idleTick` / `__anim`）：`runningClock || 280 ms 内有输入 || 有 agent.flashUntil` 才全速；否则 1/12 帧率保底刷新。输入立刻回全速。
  4. 屏幕位图按显示像素取档：`needPx*1.15` 取 `WEAVE_RASTER_STEPS`（新增 160/192/224 档），`weaveRasterFor` 里 `W0` 下限 256→**128**；`habitat.composing`（导出）仍按 `needPx` 精确取档。
- 实测（同脚本同机）：播放中 **30 → 6 ms（33→164 fps）**、p95 37→18；平移 **36 → 6 ms**、p95 43→24、最大 61→30；点缩放 **45–49 → 2–30 ms**；静止 **24.2 → 6.1 ms**；静止每帧贴图 **202 → 18**。空场对照：描图器视图 6.1 ms、蚕室空场 12 ms。

**④ 别踩**
- 静止门不要拿掉 `agent.flashUntil` 那一条：选中闪框是画布内的时间动画，漏掉它会在闪框动画里“冻帧”。
- 不要把 `getBoundingClientRect()` 放回每帧：这是本轮卡顿的真正来源。
- 位图下限 128 只对**屏幕**生效；导出/合成必须走 `needPx`，否则 2K/3K 导出会从矢量掉成糊图。
- `#habFitView` 才是「适应场地」（恢复 100% 并居中），`#habFitYard` 不存在；世界画布是 `#habWorld` 本体。

**⑤ 测试脚本**：`t78_junction.js`（93px 四格交汇三档）、`t82_onecell.js`（单格 300 单位角部 + 补角笔数）、`t84_bitmap_corner.js`（位图角/边 alpha 三档）、`t85_field_compare.js`（10×10 全场自然 vs 方正）、`t86_bigcell_small.js`（300 单位大格缩到 137px，复现用户视角）、`t88/t90`（drawImage 计数与像素账）、`t89_profile_idle200.js`（CDP 采样）、`t91_idle_gate.js`（静止门全速/降频验证）、`t94_idle_paused.js`（静止帧间隔）、`t70_perf200.js`（200 块播放/平移/缩放）。

### 20b. r49z-25b：边口强化滑条（0–300%）＋ 边口带改成屏幕空间画

- **UI**：`#habCornerMode` 下面新增 `#habCornerRim`（range 0–300 step 5，默认 100）+ `#habCornerRimVal` 读数 + 一段说明。只对 `crisp` 生效。
- **取值**：`weaveCornerRimK()`（0–3，非 crisp 恒 0）；`habitat.cornerRim` 默认 1，随工程存/读（`cornerRim` 字段，老工程缺字段 → 1）。`syncSilkControls` 与 import 时同步滑条位置。
- **关键改造**：边口带原来烤在 `weaveRasterFor` 的位图里 —— 改一次强度就要作废全场位图（200 格要几秒），滑条拖不动。现在改成 `drawWeaveRim(ctx, x, y, w, h, light, look, k)`：在 `drawWeave` 里**贴完这一格位图之后**按屏幕矩形补四条渐变带（`band = max(1.2, min(w,h)*0.022*k)`、`aMax = min(0.9, (0.14+0.10*min(1,light/0.42))*k)`、`0→a` / `0.42→0.5a` / `1→0`），画在 `ctx.globalAlpha = gainL` 上下文里，所以整块调暗时一起暗。
- **收益**：改滑条零重烤（实测缓存条目数不变）、200 格仍 6 ms/帧；导出（`composing`）走同一份 `drawWeave`，预览与导出一致。
- **位图 key 不用带 rim**（因为没烤进去），但仍带 `|cn<mode>`（几何不同）。
- **坑**：别再把它烤回位图；`eo>0`（只去缝）与 `seam`（接成一片）分支没有边口带（沿用原取舍），要改需按各自矩形补，别整块叠加。
- **实测**：0% / 100% / 300% 三档截图像素差（灰度）0↔100 均值 2.0（最大 67）、100↔300 均值 5.8（最大 105）；`export()` 里 `cornerRim: 3` 正确落盘。
- **脚本**：`t98_rim_slider.js`（137px 三档）、`t99_rim_cell.js`（单格 300 单位角部四档）、`t100_rim_check.js`（实时性/存档/帧时）、`t101_rim300.js`（0/100/300 对比）。

### 20c. r49z-25c：补角强度滑条（0–300%）＋ 补角笔改成「按满浓度生成、画时乘浓淡」

- **UI**：`#habCornerFill`（range 0–300 step 5，默认 100）+ `#habCornerFillVal`，插在「块角」说明之后、「边口强化」之前。只对非 natural 档有意义（natural 恒不补角）。
- **取值**：`weaveCornerFillMul()`：natural→0，否则 `clamp(habitat.cornerFill, 0, 3)`，缺省 1。`habitat.cornerFill` 默认 1，随工程存/读。
- **关键改造**：补角笔原来是**生成时**乘 `cornerK2`（crisp=0.85）——改强度就得重建整格几何（几千个点，200 格两秒）。现在改成：`weaveCellContent` 里 `const cornerOn = weaveCornerMode() !== 'natural'`，`a:` 计算**不再乘** cornerK2（满浓度生成）；浓淡在 `drawWeave`（生长阶段）与 `weaveRasterFor`（烤位图）里乘 `offs = p.corner ? cfGain : 1`。于是改滑条**零重建几何**，只 `invalidateWeaveRasters()`（清 `a.cache` 各项的 `__rmap`）+ `sig=''`。
- **基准对齐**：`cfGain = 0.85 * 强度`、`cfWK = 1 + 0.17*(强度-1)`。0.85 就是老 crisp 的 `cornerK2`，所以**100% 严格等于 r49z-25b**（同一工程导入新旧两版截图逐像素比对：mean 0.0000 / max 0 / >2 的像素 0.000%）。线宽在强度 1 时是 1.0，200% 时 1.17，300% 时 1.34。
- **缓存 key**：内容 key 加版本位 `'|cn'+mode+'f1'+holesSig`（alpha 口径变了，防旧缓存）；位图 key 追加 `'|cf'+weaveCornerFillMul().toFixed(2)`。
- **防抖**：`input` 只写 `habitat.cornerFill` + 更新读数；停手 **90 ms** 后再 `invalidateWeaveRasters()`，拖动过程不卡。
- **存档取值改口径**：两处 export 原来写 `weaveCornerRimK()` / `weaveCornerFillMul()`（= 当前档位下的生效值），在 natural 档存档会写成 0 → 切回方正就丢设置。改成写 `habitat.cornerRim` / `habitat.cornerFill` 原值（clamp 0–3）。这条同时修了 r49z-25b 遗留的同一个坑。
- **实测**：单格 300 单位 / 521 px，四角各 15% 方块平均 alpha **0% 72.7 / 100% 73.2 / 200% 75.9 / 300% 79.7**；整格像素差 0↔100 mean 0.15（max 37）、100↔200 mean 0.65（max 101）、0↔200 mean 0.80（max 130）。200 格拖滑条：重烤那一趟 p95 75 ms / max 98（一次性），松手后 **6.0 ms/帧**（p95 15.3）。
- **坑**：
  - `docs/index.html` 里「生长阶段」与「烤位图」两处 `const alpha = silkAlpha((p.a != null ? p.a : 0.4) * ...)` 文本几乎一样，且 **8 空格模式串是 12 空格行的后缀**（12 空格 = 4 + 8），单用 8 空格去 replace 会命中两次。必须先用「12 空格 + 下一行 `strokeRun(p, n0, n1, off, off,`」作唯一锚点改生长阶段，再改剩下那一处烤位图。
  - 存档别再写生效值（见上），否则 natural 档一存就归零。
  - 补角强度是**逐点乘 alpha + 改线宽**，不改几何、不改笔数；想“角更硬”还有两条路：块角档（几何）、边口强化（屏幕带）。
- **脚本**：`t102_fill_slider.js`（137px 三档）、`t103_fill_cell.js`（单格 + 帧时）、`t104_fill_measure.js`（单格 521px 三档出图）、`t105/t106_regress*.js`（默认 100% 与上一版逐像素回归）、`t107_fill300.js`（0/100/200/300 + 200 格帧时 + export）、`t108_fill_field.js`（197px 全场三档）、`t109_fill_func.js`（存读/切档/读数）。

### 20d. r49z-26：编组不再被清空 · 按块号批量 · 吸附阈值可调 · 取景框记忆

- **真 bug 1（编组消失）**：图层模块 `render()` 开头无条件
  `Object.keys(store.member).forEach(id => { if (!list.some(...)) delete store.member[id]; })`，
  而模块初始化末尾就 `refresh(true)`，此时 `habitat.agents` 还是空的（自动恢复要等 500 ms 后的 `importHabitat`）
  → **每次开页面都把 member 清空**。现改为 `if (list.length) { …清理… }`，空场地绝不清理。
- **真 bug 2（自动保存根本没跑）**：恢复用的 `setTimeout(…, 500)` 回调里 `if (!raw) return;` / `if (ageH > 24*7) return;`
  提前 return 会跳过末尾的 `autoReady = true`，于是**没有旧存档 / 旧档超 7 天的会话一次都不自动保存**（关网页全丢）。
  已改成 try 里只做恢复分支，`autoReady = true` 放在 try 之后无条件执行；超 7 天会提示一句。
- **真 bug 3（编号复用）**：`nextWeaveId()` 取最小空闲 `wv-N`，删块再建会复用被编组占着的号 → 新块插进老组。
  现 `while (used['wv-'+n] || (window.__habIdReserved && window.__habIdReserved('wv-'+n))) n++`，
  `__habIdReserved` 由图层模块提供（`store.member[id] && 该组存在`）。
- **新 UI（右栏图层列表上方）**：`#habPickNums`（文本框，`placeholder="1-6, 9, 12-15"`）+ `#habPickNumsSel`「选中」；
  第二行 `#habGrpTarget`（组下拉，首项「＋ 新建组…」）+ `#habGrpAddNums`「编号加入」；
  `#habGrpHint`（回报行）；`#habGrpSalvage`「找回编组」+ `#habGrpSalvageNote`。
  `parseNums()` 认 `, ， 、 ; ； 空格 换行`、`a-b/a~b`、裸数字、`wv-N`，去重后 ≤4000。
- **找回编组**：`salvageGroups()` 依次读 ① `silkworm-habitat-autosave/v1` 的 `doc.layerGroups`
  ② `silkworm-habitat-layer-groups/v2-prev` ③ 当前 `…/v2`，按「member 里能对上现有块的数量」排序取最好的一份，
  只补能对上的块、同 id 的组保留现名。分组 `save()` 覆盖前若新组员比旧的少，先写 `-prev`。
- **吸附**：`window.__habSnapPx`（3–24，默认 9），主程序 `snapWeaveDrag` 与模块 `snapDelta` 的 `thr = 9/(v.s||1)`
  都改成 `(Number(window.__habSnapPx)||9)/(v.s||1)`；`habitat.snapPx` 默认 9，`exportHabitat` 与手动存档都写，
  `importHabitat` 读并 `window.__syncSnapPx()`。左栏 `#habSnapPx` + `#habSnapPxVal` + 状态行 `#habSnapState`
  （开：绿字「吸附：开 · N px（拖动时出现粉色虚线＝已经吸住）」；关：琥珀色「吸附：关」）。
  **`exportHabitat` 以前没有 `snapDrag/snapCoincide`**，这轮补上（否则自动恢复后吸附开关跳回默认）。
- **取景框**：`exportHabitat` 补 `camGrab`（`cam/camShow/camFollow` 本来就有）。取景框跳回去的真因就是 bug 2（自动保存没写盘）。
  注意 `habitat.cam` 存的是**中心点**（`camRect()` 返回 `x - w/2`），别按左上角理解。
- **实测**（Playwright，`t110`~`t121`）：
  - 修复前：建 6 块编组后 3.6 s，`localStorage['silkworm-habitat-autosave/v1']` 仍为 null；重载后 agents=0、member={}。
  - 修复后：3 s 内写盘（13 agents / 组 / cam / snapDrag / snapPx）；重载后块 14 全回、组 2、组员 5、cam x −489.36 y −367.02 w 978.72 h 734.04 逐位一致、吸附 开·17 px。
  - 吸附阈值扫描（120 单位块，1.767 px/单位）：阈值 9 → gap 1/5/8 px 全吸到 err 0.00，gap 12 不吸；阈值 24 → gap 1~20 全吸、26 不吸；阈值 17 → 8/15/16 吸、20 不吸。拖动过程中 `__habSnapGuides` 2 条。
  - 编号批量：填 `1-4` → 「选中」4 行亮；「编号加入」新建「C组」4 块归位，下拉出现 C组。
  - 找回编组：把 `…/v2` 的 member 清成 `{}` 后点按钮 → 「从『上次自动保存』找回 4 块」，树里 C组 恢复 4 行。
  - 全程 console 0 error；`python tools/check-js.py` → `blocks 13 / bad 0`。
- **坑**：
  - Playwright 里点「编号加入」会弹 `prompt()`，MCP 会卡在 modal 且 `browser_handle_dialog` 有时报「无 modal」；正确做法是在页面里先 `window.prompt = () => 'C组'`。
  - `#habWorld` 的 `v.px()/v.py()` 返回**画布内局部坐标**，合成鼠标事件要加 `rect.left/top`，否则点到左面板（左边界 250 px）。
  - 世界坐标里 `a.x/a.y` 是**块中心**；`cam.cam` 也是中心。
  - `window.__studioHabitat` 不暴露 `drag/selected`，只能从 `agents()/view()/camRect()/repaint()` 侧证。
- **脚本**：`t115_roundtrip.js`（批量+编组+存档+重载）、`t116_snap_salvage.js`（找回编组）、`t118/t119_snap_scan*.js`（阈值扫描）、`t120_sweep.js`（面板截图）、`t121_final.js`（17px 阈值 + 刷新往返）。

### 20e. r49z-27：编辑一格时拖孔洞不再带着整组跑

- **真 bug**：图层模块 `worldEl` 的 **capture** `pointerdown` 负责「整组一起拖」。它的排除条件只有
  `if (inEditMode() && nearHandle(hit, p))` 和我们后来看到的
  `if (inEditMode() && sel.size < 2 && !groupOf(hit.id))` —— 而 `nearHandle()` 只认**块的 9 个矩形手柄**
  （中心 + 4 角 + 4 边中点）。孔洞青点（`islandMove`）、孔洞圆圈（`islandR/islandRy`）、缺口锚点
  （`notchMove/notchR/notchV/notchMid`）、壁顶点（`wallV`）、丝路顶点（`pathV`）、外框顶点（`outlineV`）
  **全在块内部、离矩形手柄几十像素**，于是被判成「拖这一块」→ `moveSet()` 把同组全带上 → 拖孔洞整组挪。
- **改法**（一行）：`marquee = null;` 之后直接
  `if (inEditMode()) { pending = null; own = null; return; }`，编辑态一律交回主程序
  （主程序 `weaveEdit` 分支认得所有内部手柄，点到别的块会 `beginAgentDrag` 单块拖）。
  `nearHandle()` 因此变成未被调用的死代码（保留，无害）。
- **取舍**：编辑态不再支持「拖整组」。要整组移动：点场地空白退出编辑，再拖任一成员（非编辑态照旧整组 + 吸附按组外框）。
- **实测**（两块 260、同组、进第一块编辑，拖孔洞 60 px）：
  - 修前（`docs/index.r49z25c.bak.html`）：wv-1 −135 → −101.06、wv-2 135 → 168.94（整组各挪 33.94），孔洞 −143.4 → −75.5（等于没跟手）。
  - 修后：wv-1/wv-2 **完全不动**，孔洞 −105.2 → −74.1（+31.1，跟手）；拖孔洞圆圈半径 −14.8 → 2.2、块仍不动；`Ctrl+Z` 半径回 −14.8。
  - 内部手柄抽查：`notchMove` 拖动 −179.1 → −156.5、块不动；`unitMove` 拖动只动 wv-1（−135 → −118.03）；`unitCorner` 只改 wv-1 尺寸（260×260 → 276.9×271.3）。
  - 回归：退出编辑后拖成员，−135 → −157.63 / 135 → 112.37（整组 −22.63）。
  - 截图：拖孔洞前后孔与孔里丝当场重排，块边缘黄框位置不变。
- **坑**：`H.toClient(x,y)` 给的是 viewport 坐标（已含 `rect.left/top`），能直接喂 `page.mouse`；
  `H.handles(id)` 返回全部手柄（含 `islandMove/islandR/notchMove` 等），是这套测试的入口。
  旧版（r49z-25c 及以前）没有 `H.toClient` 时用 `v.px/v.py + rect`。
- **脚本**：`t130_hole_drag.js`（孔洞拖拽 + 整组回归）、`t131_before_after.js`（新旧版本对照，注意旧版选层用 `__layerSel.set`）、`t132_hole_visual.js`（拖孔洞/拖半径/撤销 + 前后截图）、`t133_other_handles.js`（缺口/中心/角手柄抽查）。

### 20f. r49z-28：界面全记忆 · 退出前提醒 · 自动保存改「有变化才写」

- **需求**：① 每次退出网页时提示编辑者保存工程；② 只要没清浏览器缓存，回来所有设定/版面/操作痕迹都在；③ 检查所有 bug 并优化；④ 全部记住也不能卡。
- **字段差集**（`cmp_fields.py` + 赋值扫描）：`exportHabitat` 原来只存 32 键，`habitat` 里这些**调过也不存**：
  `showGrid / dimOthersWhileEdit / hideBodies / hideSilkAll / wormSize / holeShape / holeRatio / densMode / weaveEdit`；
  `agents` 缺 `hideSilk / hideBody / locked`（图层的眼睛与锁刷新即丢）；`tool` 存了但 `importHabitat` 里被 `habitat.tool = 'worm'` 硬覆盖；
  视角 `habViewport.zoom/panX/panY`、导出面板（`habLedRes/Frames/Fps`、`habVidRes/Sec/Fps/Bit/Kf/Clip/W/H`）、多选 `__layerSel` 全部没进存档。
- **改法**：
  - 新增 `uiSnapshot()`（一处汇总全部界面设定）+ `EXPORT_UI_IDS/exportUIState/applyExportUIState`（面板值原样存、原样回，并派发 change 让「自定义宽高」行联动）；
    `exportHabitat()` 与手动「保存工程」doc 都用 `...uiSnapshot()` 展开，两处一致。
  - `exportHabitat` 的 agent 加 `hideSilk/hideBody/locked`，`importHabitat` 读回；`importHabitat` 不再覆盖 `tool`。
  - 新增 `applyUiMemory(data)`：读档后逐个还原 habitat 与面板控件（只在该字段存在时应用，旧工程不被硬塞默认值）。
  - 新增 `window.__applyHabView(v)`（视角还原 + `repaintStaticLayers`）、`window.__habEditAt(agentId, ix, iy, tool)`（直接回到上次编辑的那一块那一格，`bindWeaveEditUI` 内暴露）、`window.__syncHoleUI`（孔形/扁度回面板，**顺手修了 `sync()` 不写 `sel.value` 导致下拉显示 circle 的 bug**）。
  - 存档格式：丝点从 `{x,y,t}` 压成 `[x,y,t]`（两位小数），`packSilk/unpackSilk`，读档兼容旧格式；体积约减半。
  - 退出提醒：`beforeunload` 先 `autoSaveNow()` 再判断；`prefs.warnLeave`（默认 true）+ `sessionEdited`（打开 2 秒后的 fingerprint 变化才置位）+ 保存失败也拦。文案由浏览器统一显示，不可自定义。
  - 偏好持久化：`silkworm-habitat-prefs/v1` = `{autoSec, warnLeave, panels:{left,right}}`（跟浏览器走，不跟工程走）；左栏新增「关掉页面前提醒我存一份工程」+「自动保存间隔 1/3/10 秒」。
  - 恢复：`setTimeout(…, 500)` → **120 ms**；恢复后 320 ms 内两次把 `lastSaveFp` 对齐（`settleFp`），避免刚打开就判成「有未保存改动」。
  - 去掉「存档超 7 天不恢复」的限制（改为永久恢复，超 30 天在 toast 里点名日期）。
- **性能改法（关键）**：`autoSaveNow` 从「每 3 秒无条件全量序列化 + 写盘」改成**指纹脏检测**：
  `autoFingerprint()` = 每个 weave 块的 `id/x/y/w/h/flags/rot/u(10% 粒度)/geomHash(custom+outline)` + 蚕的 `silk.length + 末点` + 全部设定 + 组 + 视角 + 导出档；
  每 900 ms 算一次，**与 `lastSaveFp` 相同就直接 return（不序列化不写盘）**，不同且距上次写盘 ≥ `prefs.autoSec` 才写。
  写盘失败不再 `clearInterval`（以前一次 QuotaExceeded 就永久停自动保存），改为 8 秒节流提示、继续重试。
- **实测**：
  - 24 块：指纹 0–0.3 ms / 写一次 0.3–0.4 ms / 17 KB；66 块：0–0.3 ms / 0.5–0.7 ms / 44 KB；66 块 + 4000 丝点：写一次 5 ms / 122 KB。
  - 静置 5.2 s：写盘 **0 次**（改前 3 秒一次 = 2 次）；66 块帧间隔中位 6.1 ms。
  - 往返实测（2 块 + 全设定）：格线关、压暗开、隐藏蚕体开、蚕大小 1.30、孔椭圆 0.60、密度 bright、导出 2560×1920/60fps/28Mbps/取消剪辑副本、视角 144%+pan(37,−21)、编辑 wv-1 第 (1,0) 格工具 hole、多选 wv-1+wv-2、wv-1 hideSilk、wv-2 locked —— **刷新后逐项一致**（`editingId`、`layerSel`、`groups.member`、块坐标全同）。
  - `beforeunload` dispatch 实测 `defaultPrevented = true`（编辑过后）；关掉开关后 `prefs.warnLeave=false` 持久化、不再拦。
  - 60 天前的存档：能恢复，toast 追加「（这是一个月前的存档）」。
- **脚本**：`t140_memory.js`（全设定往返 + 卸载拦截）、`t141_diag.js`（指纹稳定性）、`t142_perf.js`（24 块写盘次数/耗时）、`t143_quiet.js`（关掉提醒避免自动化卡在原生 dialog）、`t144_old_archive.js`（60 天旧档恢复 + 截图）、`t145_heavy.js`（66 块 + 4000 丝点 + 帧率）。
- **坑**：① Playwright 的 `page.reload()` 会因 `beforeunload` 弹原生 dialog 卡住自动化——测试前先在页面里把 `#habWarnLeave` 取消勾选；② `page.screenshot({clip})` 的裁切区必须在视口内，面板深处要先 `scrollIntoViewIfNeeded()`；③ 指纹里**不能**放蚕的 x/y（一直在爬）和 `simTime`，否则永远「脏」。
- 三副本 `994,337 B / SHA256`（见提交记录）；说明书第 28 节；页脚 r49z-28。

### 20g. r49z-28b：恢复大场地不再白屏/卡顿 · 重开回到上次那一片

- **真因（两条，都在恢复路径上）**：
  1. `importHabitat` 内对每个 weave 已 `buildWeave`，恢复回调里又 `habitat.agents.forEach(... cache=new Map(); buildWeave(a))` 整场重建一次 —— 64 块白花 ~3 秒。
  2. `paintWorld` 对「还没 build 的块」会顺手懒建：分批恢复时每 paint 一次就把画面里没建好的块一起建掉，某帧实测 **1530 ms**（这就是“鼠标都不动了”的来源）。
- **改法**：
  - `importHabitat(data, opt)` 增加 `opt.deferBuild`；defer 时给块打 `_pendingBuild = true` 并推进 `opt.queue`。
  - `buildWeave()` 首行 `agent._pendingBuild = false`（抛错也已清，不会永远不画）。
  - `paintWorld` 的 weave 分支开头 `if (agent._pendingBuild) return;`。
  - 恢复流程改为 `const buildQ=[]; importHabitat(pack.doc,{deferBuild:true,queue:buildQ})`，随后 `stepBuild`：每帧 ≤24 ms 干活、`setTimeout(…,0)` 让路，每批后 `paintWorld()`；全部建完再 `renderList()` + `lastSaveFp = autoFingerprint()`（避免刚打开就判成“有未保存改动”）。
  - 手动「载入工程」路径同样去掉重复 rebuild。
  - 新增 `atHabitatArea()`，`uiSnapshot()` 记录 `at: 'habitat'|'tracer'`；恢复时若 `at==='habitat'` 且块数 >0，`#habitat.scrollIntoView({block:'start'})`（40 ms 后，瞬时、不调 `syncMeasured`）。
  - 恢复后 260 / 900 ms 各补一次 `paintWorld()`（兜底：画布可能还停在内联 300×150）。
- **诊断口**：`window.__restoreLog` = `[['import',ms],['renderList',ms],['slowPaint',ms,'bi=n'],['buildTotal',ms,'worstBuild=..','worstPaint=..']]`；`window.__habDebug` 仍是 `{fp,lastFp,bytes,saveMs,fpMs}`。
- **实测（8×8=64 块 · 90px · 满丝 · 新 context 关页再开）**：
  - 打开到画面全出：**7.9 s → 3.9 s**；`buildTotal` 6.7 s → **2.7–3.1 s**。
  - 单帧最长绘制：**1530 ms → 2 ms**；全页最长停顿 1666 ms → **339 ms**。
  - 单块建织路 63–101 ms（成本没变，只是不再重复）。
  - 4 块（2×1·260px·满丝·编辑第 1 格孔洞）：重开后 2.6 s 内画面 + 编辑态 + 压暗 + 组 + 144% 视角全就位（`z331-after-reload.png`）。
  - 存档 `at:"habitat"`、64 块 42.8 KB；重开 `scrollY 1039`、`habTop 0`（自动滚回蚕室）。
- **回归**：`t140_memory.js` 全设定逐项一致（含 view/editing/sel/layerSel/groups/hideSilk/locked/导出档）；`t130_hole_drag.js` 孔洞拖拽块位移 0、整组 −135→−150.71 正常；`t146_shots.js` 4 块编辑态往返一致。
- **脚本**：`t149_restore_speed.js`（新旧版对照）、`t150_batch_restore.js`、`t151_reopen_speed.js`、`t152_clean_reopen.js`、`t153_restore_breakdown.js`（阶段打点）、`t154_scroll_memory.js`（位置记忆 + 1.5 s/3.7 s 截图）。
- **坑**：① `page.reload()` 遇 `beforeunload` 会卡死自动化（结果丢失）；测「关掉再打开」要用 `browser.newContext()` + `page.close({runBeforeUnload:false})` + 同 context 新开页面；② 同一 context 里 `localStorage.clear()` 太晚（恢复在 120 ms 就跑完），块会一轮轮累积（64→128→192），必须开新 context；③ `window.__habDebug` 是对象不是函数，`Object.assign({}, …)` 取快照。
- 三副本 `997,946 B / SHA256 84209E74…`；说明书第 29 节；页脚 r49z-28b。

### 20h. r49z-29：效果预览（缩略）——调孔洞/轮廓时直接看成品

- **需求来源**：用户说「现在的预览只能看路径，没法看孔洞、调整形状」。事实核查：顶部 900×900「蚕吐丝运动预览」画的是路径带 + 格子框（`projectPoint` 带 yaw/tilt 透视），**不是**块的织状；场地主画布与成品预览才是真实渲染（`drawWeave`）。所以不动顶部预览，改在场地右下角加独立缩略。
- **为什么不能塞进顶部预览**：两套坐标系不兼容——顶部是 mm/px 项目坐标 + 透视（`worldToScreen` + `yaw/tilt` + `persp`），`drawWeave` 内部按线性 `v.px/py` 裁剪；硬映射会出边缘裂缝、孔洞变形、亮度与导出不符。
- **实现（只加不改）**：
  - HTML：`#habWorldWrap` 内新增 `.hab-mini#habMini`（标题 + `#habMiniMode`（cell/all）+ `#habMiniHide` + `#habMiniCv` 348² 内部分辨率/CSS 232² + `#habMiniNote`）。
  - CSS：右下 12px、`z-index:9`；**关键坑**：`.hab-world canvas { position:absolute; inset:0; width:100%; height:100% }` 会把 `#habMiniCv` 也撑满整场并盖住按钮，必须在 `#habMiniCv` 里写 `position:static; inset:auto; max-width:none; max-height:none` 覆盖。
  - JS（插在 `paintWorld` 之后，同作用域）：`habMiniPick/habMiniBounds/habMiniList/habMiniSigOf/habMiniDraw/habMiniTick/habMiniSchedule`。绘制用**伪造的 v**（`{w,h,s,cx,cy,px,py}` 线性投影）直接调 `drawWeave`，与导出同源；不写第二套近似画法。
  - 按织满画：绘制时临时把 `a.u=1`（含 `seamGroupFor(a).master`），`try/finally` 一定还原。
  - 触发：`frame()` 里 `if ((__idleTick & 7) === 0 && habVisible) habMiniTick();`，靠签名（mode + 块几何 + 全局参数 + `JSON(custom)`）去重，不变不画；另有 `habMiniSchedule()` 给切档/展开用。
  - 成品预览：`syncPreviewUI()` 里 `#habMini.style.display = finalPreview ? 'none' : ''`。
  - 记忆：`uiSnapshot().mini = { mode, show }`，`applyUiMemory()` 读回（旧工程无该字段则不动）。
  - 恢复期让路：`window.__habRestoring` 在 `stepBuild` 期间为 true，`habMiniTick` 首行直接 return。
- **实测（Playwright）**：
  - 单块 300px + 孔：cell 模式缩略 lit 65201（53.8%），all 模式 25947（21.4%），切档生效。
  - 拖 `islandR` 把孔从 135→191px：缩略图亮像素 48030→35830（黑洞变大），位置与主画布一致（`z374-mini-hole-grow.png`）。
  - 64 块：小窗收起帧间隔中位 6.0 ms / p95 28.6；展开整场 6.1 ms / p95 25.9 —— 无可测开销。
  - 点「开始」进成品预览：`#habMini` display `none`；点画布退出后恢复、内容不变。
  - 存档 `mini:{mode:'all',show:true}`，新开标签重开：档位 all、展开、孔形 ellipse、编辑态 wv-1 全部还原。
  - 回归：`t140_memory.js` 全设定往返逐项一致；`t130_hole_drag.js` 孔洞拖拽块不动、整组 −135→−157.63 / 135→112.37；`t153_restore_breakdown.js` 64 块恢复 `worstPaint` 3–4 ms（无 1.5 s 尖峰）。
- **脚本**：`t160_mini_preview.js`、`t161_mini_live_perf.js`、`t162_mini_vs_preview.js`、`t163_mini_preview_mode.js`。截图 `z370…z376`。
- **坑**：`.hab-world canvas` 的通配定位会污染新 canvas；`page.click` 会被覆盖层拦截（正是这个 bug 的表现）。测试「关页再开」仍要用新 context，否则 `localStorage.clear()` 太晚、块会累积。
- 三副本一致（见提交）；说明书第 30 节；页脚 r49z-29。

### 20i. r49z-30：把效果预览再查一遍（五个真 bug + 一处缓存隔离）

**怎么查的**：不靠读代码猜，直接构造场景跑 Playwright 抓像素（`t170/t171` 找问题，`t172/t174` 验收）。

| 问题 | 现象（实测） | 根因 | 修法 |
|---|---|---|---|
| 转过的块被裁角 | 转 30° 后亮像素顶到画布四边，余量 19px → 0 | `habMiniBounds` 只按正放矩形算外接框 | 按 `weaveRotOf` 算旋转外接框；同一场景修后余量 24px（四边一致） |
| 接成一片时缩略停在半织 | 组内 u=0.35 的缩略与 u=1 的缩略不是一张图 | 缩略只把当前块 `u=1`，但 `seamGroupFor` 的 `u` 取全组最小 | 把同 `seam` 的所有块一起顶到 1（`try/finally` 还原）；修后两图**哈希完全一致** |
| 单元样式改了缩略不动 | 改一块 `style{silkGain,silkWidth,mode}`，缩略亮像素 42322 不变 | 签名只带 `silkDefaults` 全局，没带 `a.style` 等 | 签名补 `a.style/tone/coverage/strata/worms/scaleK/seam/seamMode/gap/hideSilk/bodyVisible` 与 `silkBalance/soft/cross/bezier/cornerFill`；修后 42322 → 43493 |
| 编辑态的壁/顶点跑进缩略 | 有壁的块进编辑，缩略和主画布一样出现壁线 + 顶点 | `wallsVisible`/`eShow` 只看 `habitat.weaveEdit` | 新增 `habitat.__miniPass`，缩略期间两者都不画；实测进出编辑缩略只差 1 个亮像素（噪声级） |
| 缩略抢主画布的位图缓存 | 块多 + 接片时主画布偶发重烤 | 缩略小图塞进同一个 `content.__rmap`（每格上限 18 张） | 缩略单独 `content.__mrmap` + 键前缀 `M|`；配额用完先顶旧图、`__miniStarved` 标记，下一帧 `habMiniSchedule(80,true)` 补一张尺寸对的（最多 8 次） |
| 连点档位/收起丢一次重画 | 40ms 内切三次，最后一张可能不是当前档 | `habMiniSchedule` 有定时器就直接 return | 后到但更早的请求顶掉更晚的；`force` 透传 |

**性能/回归（同一台机器）**：64 块，缩略收起 8.0ms 中位 / p95 28；展开整场 8.5 / 26.9（上一轮 6.0/6.1，差异来自机器负载，差 0.5ms 级）；孔洞拖拽缩略 72426 → 55736 跟手；64 块恢复 `buildTotal 4407ms / worstBuild 105ms / worstPaint 4ms / maxGap 361ms`；`t130` 孔洞拖拽块位移 0、整组拖动 −135→−157.63 / 135→112.37 与旧版一致；`t173` 关页重开档位/展开/孔形/编辑态全部还原。

**脚本**：`t170_bughunt.js`、`t171_bughunt2.js`、`t172_verify.js`、`t173_memory_safe.js`、`t174_rot_all_toggle.js`。截图 `z380-rot-fixed.png`、`z381-seam-cell-fixed.png`、`z382-style-fixed.png`、`z383-wall-edit.png`、`z384-restore30.png`、`z385-rot-all.png`。

**坑（新的）**：
- `t140_memory.js` 里那句合成 `beforeunload` 派发会真的弹出原生对话框，`page.reload()` 随即卡死并把结果一起吞掉——测「关页再开」一律用 `newContext` + `close({runBeforeUnload:false})` + 同 context 新开页面。
- 改 `a.style` / `a.custom` 之后必须自己 `H.repaint()`；测试里别指望 UI 事件。

### 20j. r49z-31：全黑事故——两条隐藏开关同时开

**用户现象**：想「只留丝 / 只留蚕」，先勾一条，再勾另一条，场地全黑（只剩格线与取景框）；Ctrl+Z 也回不来。

**原因（代码事实）**：`#habHideAllBody` 写 `habitat.hideBodies`，`#habHideAllSilk` 写 `habitat.hideSilkAll`，两者独立；
`paintWorld` 里 weave 的 `hideSilk = habitat.hideSilkAll || a.hideSilk`、蚕的 `hideBody = habitat.hideBodies || a.hideBody`，
两条都真 → 一笔都不画。撤销栈只装几何/结构（`pushUndo` 由编辑动作调用），显示开关从来没进去过。

**修法**：
- 两条互斥：勾一条时若另一条为真，自动取消另一条（含 checkbox 与 habitat 字段），并 `hint` 说明。
- 新增 `#habShowAll`「全部显示」按钮：清 `hideBodies / hideSilkAll` + 每个 agent 的 `hideSilk / hideBody`，重画 + 提示。
- 恢复守卫：`applyUiMemory` 里若 `hideBodiesAll && hideSilkAll` 都为真（旧存档），自动把 `hideSilkAll` 放掉，800ms 后 `hint` 一句。
- 左栏按钮旁写明「两条都勾＝场上只剩格线」。

**实测（Playwright，`t176` / `t178` / `t179`）**：
- 先勾蚕体、再勾丝迹：第二条把第一条自动取消（body=false, silk=true），画面不再是全黑（亮像素 46878，蚕可见）。
- 「全部显示」：两条都归零、屏幕亮像素 235930（接近基线 234198–257212，差异为蚕位置/时间所致）。
- 图层眼睛逐层隐藏两块丝（hidden=2，亮像素 46841）→ 「全部显示」一次恢复（hidden=0，259255）。
- 旧存档注入 `doc.hideBodiesAll=true & hideSilkAll=true`，重开：body=true / silk=false / 2 块都在 / 亮像素 290766，状态栏出现「存档里…已自动恢复显示丝迹」。

**坑**：图层眼睛是监听 **pointerdown**（`#habAgents` 捕获阶段），`el.click()` 不会触发；测试要 `dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))`，且 `renderList()` 会重建 DOM，每点一次要重新 querySelector。

### 20k. r49z-32 —— 全黑的真凶：`bodyVisible=false` 让整块连丝消失

- 现象：用户四块 145×145、两条全局隐藏都没勾、时钟停在 236s，画布只剩格线 + 取景框，Ctrl+Z 无效。
- 真凶：`docs/index.html` 第 10099 行 `if (agent.bodyVisible === false) { ctx.restore(); return; }`。`#habHide`（左栏「隐藏蚕体」）对织网单元直接写 `a.bodyVisible = false` → 整块（丝/孔/壁/选中框/手柄）全不画；该赋值**没有 pushUndo**，所以撤销无效；图层卡片仍写「丝：显示中」。
- 修法：
  1. `#habHide/#habShow` 先 `pushUndo()`；对 `kind==='weave'` 的块给明确 hint（整块不画、点显示蚕体回来）。
  2. `showAllLayers()`（「全部显示」）里补 `a.bodyVisible = true`。
  3. `renderList()`：`wholeOff = a.bodyVisible === false`；织网单元卡片写「整块已隐藏」，丝眼睛写「丝：整块关」并加了 title。
  4. `#habAgents` 的 `.mini[data-act="silk"]` pointerdown：若 `agent.bodyVisible === false` → 一并置 true + `hideSilk=false`（点眼睛＝要看东西）。
  5. 新增 `habAudit()`（逐块：视野内/NaN/丝藏/整块关/进度）＋ `drawBlankNotice()`（画布中上部琥珀面板逐条写原因，通往 `window.__habBlankAudit`）；150ms 节流；`finalPreview`、`composing` 一律不画；「刚铺完块 + 时间轴在起点 + 没点开始」不打扰。
  6. 新增 `#habFitBlocks`「框住全部块」= `habFitToBlocks()`（按旋转外接框居中缩放，`window.__habFitBlocks`）。
- 实测（Chromium，4 块 145px 织满，`#habWorld` 亮像素）：基线 157083 → 隐藏 1 块 130519（卡片「整块已隐藏·丝：整块关」）→ 四块全隐藏 53389（＝只剩格线+取景框）→ Ctrl+Z 155471 → 「全部显示」157083。块推到 +40000px：6493 → 框住全部块 38671（133%）。时间轴 0.4s：出「4 块进度 0%」提示，30s 自动消失。四块推到视野外/全部藏丝均出对应提示，恢复后提示消失。
- 文件：三副本 `1,022,728 B / BCBDF8CA2605F4F22CEF1C9A73BB3E4DE9335C43CCE0CE599595321ADEDF3A90`；说明书 `2,178,638 B / 5F1F3644A77F820DAFE4087FA4885E0613BAB8D02AE0230B2C8F2188E4CFBE2E`（第 33 节，页脚 r49z-32）。
- 教训：凡是「点了就看不见东西、且不进撤销栈」的显示状态，一律要么进撤销栈、要么给后悔药、要么在画布上直接说明——别让用户自己猜。


### 20l. r49z-33 —— 取景框默认 2240×2240，尺寸记忆修好

- 用户报：每次刷新回到 2048×1536（4:3），改成 2240×2240 也不保留；希望默认就是 2240×2240，且自定义优先级最高。
- 真因两条：①`#habLedRes` 默认档是 `2048x1536`（HTML 里 selected）；②在 `#habVidW/H` 里填数字时，`syncVidResUI('dims')` 走 `mirrorRes(vidResSel, ledResSel)`，而下拉还停在预设档 → `ledResolve()` 不读宽高，填了等于没填；`habVidDims()` 也只在 `custom` 时读输入框，所以 `dims` 分支读出来还是预设值。
- 修法：
  1. 两处下拉加 `<option value="2240x2240" selected>2240×2240（1:1 作品）</option>`；`habVidW/H` 默认 2240；`ledResolve` 兜底改 2240×2240；`habVidDims` 兜底改 2240。
  2. 新增 `resKeyFor(W,H)`；`syncVidResUI('dims')` 直接读输入框（不用 `habVidDims`），能对上某档就选那档、对不上切 `custom`，两处下拉同步。
  3. `uiSnapshot()` 增 `stageCap`（`#habCanvasHeight`）；`applyUiMemory` 调 `window.__applyStageCap` 还原；`autoFingerprint` 增 `habVidW/habVidH/habCanvasHeight`，改了必触发自动保存。
  4. 新增 `window.__uiRestoring` 守卫：`applyExportUIState` 期间不触发 dims→custom，避免读档把用户明确选的预设顶成自定义。
- 实测（Chromium，关页同 context 重开）：新开＝两处 2240×2240、1:1、输出 2240×2240；填 2000×1200 → 两处变自定义、取景框 1.67:1（532×319 世界单位）；高度上限 600 → 重开仍是 600；选回 2048×1536 → 重开仍是 2048×1536（未被宽高数字抢回）；成品预览读数 `2240×2240 · 1:1`。
- 文件：`1,025,369 B / 9E5D5C3952491E28E67A587B7D639D4D260BECD2132B956195E083BE3528971D`（三副本一致）；说明书第 34 节，页脚 r49z-33。


### 20m. r49z-34 —— 导出尺寸统一到取景框；模拟区间可直填

- 用户诉求：①图片/视频导出的尺寸必须和取景框一致（统一）；②模拟区间「起点好填，终点很难填，敲完不变还多出一截前缀」。
- 真因（①）：`ledExportImage()` / 录视频 / 帧序列 ZIP 都走 `habVidDims()`（读 `#habVidRes` 那个下拉），而取景框走 `ledResolve()`（读 `#habLedRes` + 自定义宽高）。两个下拉各自独立 → 框是 1:1、导出还是 4:3。另：`habVidDims` 在 custom 分支与 `ledResolve` 互相调用，直接改成"后者读前者"会无限递归。
- 真因（②）：`#habTlEnd` 是 number 输入，点进去光标落在旧值最前面，接着敲就变成 `11360` → 超 600 被夹成 600；且每按一键就 `timelineChanged → rewindSim`，观感像"填了没反应"。
- 修法：
  1. 新增 `customDims()`（只读 `#habVidW/H`），`ledResolve()` 的 custom 分支改用它，`habVidDims()` 在跟随模式下直接返回 `ledResolve()` 的 w/h —— 断开递归。
  2. 新增 `#habExportFollow` 勾选框（默认勾）：跟随=导出与取景框同一个数；取消=原来那排档位回来，且 `syncVidResUI` 不再互相搬档（改导出档位不会把屏体顶成 custom，改屏体也不会动你选的试片尺寸）。`habExportFollow` 进 `EXPORT_UI_IDS`。
  3. `#habCamLive` 移出「自定义」行（跟随模式下也能看到取景框读数）；独立档位时补一句「导出另按 W×H px（独立档位）」。
  4. 模拟区间拆成「区间起点 / 区间终点」两行；`#habTlEnd`、`#habTlStart` 改 `type=text`（去掉 number 的 ±0.5 spinner），focus 自动全选（配 mouseup 兜一次），支持 `113` / `113.5` / `1:53` / `0:30`；input 防抖 450ms，回车/失焦立即提交；新增终点 `−1s` / `+1s`。
  5. 顺手修掉 `#habVidSec` 有两个 `selected`（默认显示成「10 秒」）的旧毛病。
- 实测（Chromium）：默认 PNG 画布 2240×2240；屏体换 2048×1536 → PNG 2048×1536；取消跟随选 1280×720 → PNG 1280×720 且取景框仍 2048×1536（读数写明独立档位）；终点采纳 113 后点进去敲 60 → 值 60、时间轴 max 60；`1:53` → 113.0；`999` → 600 + 提示；起点 `0:30` → 30；起点 10 时终点填 5 → 提示并落 10.5；成品预览 1:1 正常；无 pageerror。
- 文件：`1,031,306 B / D32986113EADCD75ECCB024A80F3A767ED2141EFDBE67C864EA12BA232ADBEC8`（三副本一致）；说明书第 35 节，页脚 r49z-34。


### 20n. r49z-35 —— 取景框可以写数字

- 用户报：「取景框没法自定义写数字进去」——他点的是「导出分辨率＝取景框（2048×1536）」里的那串数字，那只是标签。取景框原本只能拖角/拖框。
- 修法：`#habCamFit/#habCamReset` 下面加两行数字框（`#habCamX/#habCamY` 中心、`#habCamW/#habCamH` 宽高，世界单位）。
  - 比例锁死：`habitat.cam` 只存 `{x,y,w}`，`h=w/camAspect()`；填高则先 `W=H*asp`，所以永远不变形。
  - 提交＝focus 全选 + input 防抖 420ms + change/blur/Enter 立即提交；提交后 `camFollow=false`（手动锁定）。
  - 读数回填：`syncCamUI()` 里补四个框；另外因 `syncCamUI` 只在事件里调用，新增 `camReadoutsTick()`（挂在 `paintWorld()` 开头，300ms 节流，值不变不写 DOM），保证块一加/一拖数字立刻是当前值。
  - 「导出分辨率＝取景框（当前 …）」补「当前」二字，避免再被当成输入框。
- 实测：2×2 块群自动回填 0 / 0 / 319.1 / 319.1；填宽 400 → 高 400；换 2048×1536 填高 120 → 宽 160；PNG 导出 2048×1536；重开还原 160×120 且 follow 未勾；无 pageerror。
- 文件：`1,036,168 B / 1B4C1B5C69C78A8BC6E7F6C1039310AD00DF423AEF2BBDCB152E75EA4CB9374E`（三副本一致）；说明书第 36 节，页脚 r49z-35。


### 20o. r49z-36 —— 取景框加「画面精度」（px / 世界单位）

- 用户要「按像素填」。取景框≡成片，所以「框宽多少 px」恒等于成片宽度，没有可调的余地；真正有意义的像素口径是**每 1 世界单位占多少 px**。
- 新增 `#habCamPx`（+ `#habCamPxNote` 换算说明）：`框宽 = 成片宽 / 精度`，写回 `habitat.cam = {x,y,w}`（`h=w/asp`）；`camFollow=false`。
- 读数回填：`syncCamUI()` 里 `setNum('habCamPx', r.w / c0.w)`，并刷新换算行。
- 实测：2×2 块群 1:1 档自动 7.02 px/单位、框宽 319.1；精度 8 → 280×280；2048×1536 档精度 4 → 512×384；反向框宽 100 → 精度回填 20.5、框 100×75；无 pageerror。
- 文件：`1,038,842 B / 7D07FCAD025CB5657FD8F5DF29CAC0B038688856398235D3268FE06503A6736F`（三副本一致）；说明书第 37 节，页脚 r49z-36。


### 20p. r49z-37 —— 缩放织网格时，孔洞/缺口/外框/壁/丝路一起缩放

- 现象：把「格子宽 / 格子高」200 → 400，网铺满了、丝重织了，**孔洞还是原 px**，相对变大后洞显得越来越小。根因：`a.custom.shapes['ix,iy']`、`a.outline`、`custom.walls` / `custom.paths` 存的都是**块内局部 px**，改尺寸只写 `a.w/a.h`，这些坐标没人动。
- 新增 `scaleWeaveOverrides(a, sx, sy)`（放在 `ensureShapeOverride` 前）：
  - islands：`cx *= sx`、`cy *= sy`；`r` → `rx = r*sx, ry = r*sy` 并 `delete r`（宽高不等比时圆孔合理变椭圆）；已有 `rx/ry` 同样分别乘；`pts` 逐点乘。
  - `notch`：cx/cy 分别乘，`r *= √(sx·sy)`（只有一个半径，按面积开方；用 `min(sx,sy)` 会在宽高来回拉时被一次比一次压小）。
  - `notchPts`、`sh.outline`、`a.outline`、`custom.walls` / `custom.paths` 的线点（`[[pts]]` 与 `{pts}`/`{points}` 两种形态）逐点乘；最后 `a.cache.clear()`。
  - 顺手挂 `window.__habScaleOverrides = scaleWeaveOverrides`：框选整组缩放的 `scApplyGeom()` 在另一个闭包里，够不到这个函数（第一版直接调用 → `ReferenceError: scaleWeaveOverrides is not defined`）。
- 四个调用点：
  1. `bind('habWeaveW')`：`scaleWeaveOverrides(a, a.w / w0, 1)`（`w0` 是改动前的 `a.w`）。
  2. `bind('habWeaveH')`：`(a, 1, a.h / h0)`。
  3. 拖角/拖边（`h.kind === 'unitEdge' || h.kind === 'unitCorner'`）：`scaleWeaveOverrides(a, nw / a.w, nh / a.h)`，**必须用当前 `a.w` 做增量比**。`h.__g` 是起手快照（`a.w/a.h/x/y` 都不再更新），拿 `g.w` 当分母＝每帧把累计比又乘一次，越拖越离谱。
  4. `scApplyGeom()`（框选整组缩放）：`scCapture()` 里多存 `cust: scClone(a.custom)`、`outline: scClone(a.outline)`（新增 `scClone()`，JSON 深拷贝）；每次 apply 先还原基准再按 `nw/s.w, nh/s.h` 缩放。因为 `scPreview`/`scCommit` 反复用**同一次调整的基准**算出不同 k，不还原就会叠加。
- 实测（Chromium）：
  - 200×200 孔 `(0,0) r40` → 宽 400：`rx 80 / ry 40`；→ 高 300：`rx 40 / ry 60`。
  - 拖右下角手柄 12 步：块 200 → 261，孔 r40 → 52.23（261/200 = 1.305，比值精确一致）。
  - 偏心孔 `(30,−20) r30` + 椭圆孔 `(−40,40) 18×42` + 缺口 `(45,−45) r25` + 一条壁：宽 400 → `(60,−20) 60×30`、`(−80,40) 36×42`、缺口 `(90,−45) r35.4`、壁端点全部 ×2。
  - 整组缩放 200% → 400×400 / `rx80 ry80`；150% → 300×300 / 60×60；100% → **精确回到 `r40`**（不加累积漂移）；300% → 600×600 / 120×120。
  - 无 pageerror。
- 文件：`1,042,916 B / 6F45F6A970C951040129F930F143680A624DA1D0B689F0B26D26B31B743D36B6`（三副本一致）；说明书第 38 节，页脚 r49z-37。
- 注意：`custom.shapes[...].holes` 只在「接成一片」的并集 master 上临时合成，不是用户手写字段，**不要**跟着缩放（缩了会双倍）。


### 20q. r49z-38 —— 取景框按「导出像素」填 + 全场文案瘦身

**用户诉求**：① 不想用世界单位，取景框的宽高想按导出像素填（或至少要标注换算）；② 整场文字注释太多、版面冗余，只留必要提示；③ 每轮改完自己排查 bug，别反复返工。

**取景框语义（关键，别再改回去）**：取景框＝成片整幅（`ledComposeFrame(g, scene, T, false, W, H, [])` 把 `camPreviewRect()` 映射到 `exportW×exportH`），所以「框宽×高」填的数字天然就是导出像素。填 3360 只是出图更高分辨率，构图不变；填小数没用。

- `#habCamW/#habCamH` 现在显示/提交的都是导出像素：
  - `applyExportPx(W,H)`：写 `#habVidW/#habVidH`，**跟随开**时才把 `#habLedRes` 切 `custom`（否则会偷偷改屏体，这是本轮自引入的 bug）；不跟随只切 `#habVidRes=custom`；最后 `dispatchEvent(new Event('input'))` 让 `syncVidResUI('dims')` 走原有链路。
  - 上下限：宽 320–3840、高 240–2880，**两边一起夹并按比例缩回**（`k = min(1, 3840/W, 2880/H)`），否则 3000×3000 会被压成 3000×2880 把取景框拉扁。
  - `#habCamX/#habCamY` 仍是世界单位（位置没有像素意义）。
  - `#habCamPx`（精度 1 单位＝N px）保留，作用反过来：改它＝反推 `cam.w = expW / N`；注意 `habVidDims()` 返回 `{W,H}`（大写），第一版按 `r.w` 取值拿到 undefined → 改了没反应。
- `refreshCamNumbers()`（syncCamUI 顶部调用；`paintWorld()` 里的 `camReadoutsTick()` 每 300ms 也调）负责回填：中心世界单位、宽高导出 px、精度、以及 `#habCamConv` 那行换算「框 319.1×319.1 世界单位 · 1 单位 7.02 px · 输出 2240×2240 px」。值不变不写 DOM。
- 删掉 `#habCamPxNote`（原「成片 X px 宽＝框宽 Y 单位」那行被换算行取代）。

**文案瘦身**：
- 新增 `#habFoldNotes`（左栏顶部「收起长说明」，默认勾上，`localStorage['silkworm-habitat-foldnotes/v1']`）：`applyFoldNotes(on)` 把 `#habitat .hab-note` 里**没有 id**且纯文本 >46 字的段落 `display:none`，原文写进 `title`；动态读数都带 id 所以不受影响。实测 78 条里收起 16 条。
- 改短的 fixed 文案：导出跟随标签、框内拖动、框跟着块群走、剪辑副本、habVidStatus、导出当前帧、比例提示（`syncVidResUI` 里的 note）、`WT_HINT` 六条、编辑 HUD 去掉常驻「虚线框只是辅助」那句、识别卡片 `.hab-rec-sum`、`habDensTip`、`habWeaveScaleKNote`、`habRotStat`、`habDrive`、铺块后的 `hint()`、`habCamInfo`。

**自验**：默认 2240×2240 / 1 单位 7.02 px；填 3000 → 2880×2880（比例保持）；填高 1500 → 1500×1500 且 PNG 实测 1500×1500；换 2048×1536 → 框宽高跟着变、1 单位 4.81 px；精度填 4 → 框 375×375、输出仍 1500；取消跟随填 1280 → 导出 1280、屏体保持 2240、框不动；关页重开 1200×1200＋场地高度 600＋折叠开关全还原；孔洞缩放（宽 400 → rx80/ry40）、藏丝琥珀自查、无 pageerror。

**文件**：`1,044,179 B / 13E66A6B08302CE074DEECE0AA101DD2DCA1528E287F61C337AD2CF69E586C77`（三副本一致）；`使用说明.html` `2,197,219 B / B321965C9257E0F03A3EEC0FA339521AA807FA1CF4C379585866B98781025ABC`（第 39 节，页脚 r49z-38）。
**线上核验坑**：`使用说明.html` 直连多次 `WinError 10054 / 读超时`，走 `tools/gh-tunnel.py` 的 CONNECT 代理（`HTTPS_PROXY=http://127.0.0.1:8899`）一次拿全、哈希一致。

### 20r. r49z-39 · 格子尺寸上限 1200→4000 + Shift 拖角等比

**用户原话**：「这个单元格 1200*1200 最高限制去掉，加一个 Shift 键等比放大的快捷键，快速解决」。

**改了三处**：
1. `#habWeaveW` / `#habWeaveH` 的 `max` 1200 → 4000，两处滑条写值 clamp 同步 1200 → 4000；拖角/拖边分支里的 `SIZE_MAX` 从 1200 提到 4000。四条入口（滑条、数字框、拖角拖边、框选整组）共用同一常量，不再错位。
2. `unitCorner` 分支加 Shift 等比：先取原始 `wRaw / hRaw`，`ev.shiftKey` 时 `k = max(wRaw/g.w, hRaw/g.h)`，`wRaw=g.w*k, hRaw=g.h*k`，再统一按 `SIZE_MAX` 夹、触到 80 下限时按比例退，最后 `f2x/f2y` 用新宽高。
3. **关键坑**：`world` 的 pointerdown 里 `ev.button===1 || ev.shiftKey` 先开「平移视图」——按住 Shift <em>再</em>按下鼠标时，按下那一下被平移吃掉，拖拽根本没开始（两轮实测块尺寸纹丝不动）。修法：新增 `shiftResizeOnHandle(ev)`，在平移判断前用 `weaveHandles()` 做一次手柄命中（容差 `12/v.s`，只认 `unitCorner/unitEdge`），命中就跳过平移分支。现在「先按 Shift 再拖」和「拖起来再按 Shift」两种手速都对，Shift 压空白处仍是平移。

**自验（Playwright，1560×1020）**：
- 滑条 3000 → 块宽 3000、跟随取景框 3191；数字框填 5000 → 夹回 4000，块 4000×4000，无报错。
- 400×200 自由拖左上角 → 422×206（比例 2.05）；按 Shift 同方向拖 → **476×238，比例 2.000**。
- Shift 压空白处拖 → 块尺寸不变（还是平移）；`errs` 全程为空；`check-js` blocks 13 / bad 0。

**文件**：`docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`，`1,045,869 B / 4B5236D5BF58A510724E60E965B85CF7118AE23911B497C427447ED87DA6F94B` 三份逐字节一致。
**说明书**：新增第 40 节，页脚改 `r49z-39`；`2,200,242 B / DEF8F0CF8E44131E89D8435D8CCDA4A13E09C092DC16F6AF1129E8D275E06483`。
**未做**：4000 之上的尺寸没有开口子（要更大走框选整组缩放）；孔洞在 3000+ 的坐标比例沿用 r49z-37 的比值算法，未单独复测。

### 20s. r49z-40 · 撤销链路修通（排缝 / 编组 / 视野兜底）

**起因**：用户「编组编的有问题之后按了组内间隙，后来它就乱了，Ctrl+Z 也回不去了」。

**查到三个独立原因**：
1. `window` 的 keydown 有 `if (typingTarget(ev.target)) return;` —— 改完组内间隙光标停在 `#habSeamGap`（`input[type=number]` 也算 typingTarget），**Ctrl+Z 被输入框吃掉**，几何一动没动。实测：改 gap → 焦点在框里按 Ctrl+Z → 位置不变、撤销计数不减。
2. `seamGapLiveApply` 的 burst 窗口只有 0.7 s，而撤销栈只有 24 步：边试边改几分钟，栈里全是排缝中间态，排缝前那一步被 `shift()` 挤掉。
3. `pushUndo/snapshotNow` 只序列化 `agents + orphans`，**不含编组**（`store.groups/member`），所以「编组编错」这一步根本不在撤销里。

**改动**：
- `snapshotNow()` 增加 `layer: window.__layerStore.dump()`；`restoreSnapshot()` 结尾 `__layerStore.load(data.layer)` 把组一起回退（兼容老快照，`data.layer` 为空则跳过）。
- 撤销/重做深度 24 → 60（三处：pushUndo / undoStep / redoStep）。
- `__studioHabitat` 追加 `snapshot()`、`restoreSnap(j)`，给图层闭包用。
- keydown：`inHabField = ev.target.closest('#habitat')`，蚕室参数框内照常走撤销/重做，别处输入框不变。
- 排缝 burst 窗口 700 → 2500 ms（一串连续调数字只记一步）。
- 新增 `seamBefore / seamBeforeAt / seamMarkBefore(force) / seamBackToBefore()`：每条排缝路径（应用按钮、组菜单两项、实时输入）在动手前留一份快照；HTML 增加 `#habSeamGapBack`「还原到排缝前」按钮（初始 disabled，排过一次才可点）。
- 编组类操作前 pushUndo：`habLayerGroup / habLayerUngroup / habLayerMerge / habGrpAddNums`。
- `restoreSnapshot` 末尾 `setTimeout(90)`：若 `__habAudit()` 显示 `off > 0 && !drawn`，调用 `__habFitBlocks()` 把视野挪回块上并 toast——以前这时画面全黑，看起来像「撤销把东西弄没了」。

**实测**（Playwright 1560×1020）：
- 焦点在 `#habSeamGap` 按 Ctrl+Z → 位姿回到排缝前，撤销计数 2 → 1。
- 4×4（16 块）排缝后点「还原到排缝前」→ 坐标逐块一致。
- 全选 16 块「编组所选」→ `groups=1 / member=16`；Ctrl+Z → `0 / 0`，块仍在。
- 110 块（11×10）排缝后撤销 → `off` 从 80 → 0（视野自动跟到块上）。
- 110 块 pushUndo <1 ms、整组重排 28 ms；`check-js` blocks 13 / bad 0；无 pageerror。

**文件**：`docs/index.html` = 两份 editor 副本，`1,049,258 B / E404F1AD7EB1A25A28218770F14573C8DD0E81E8B8C1CD132118DE84AB508DCF`。
**说明书**：第 41 节，页脚 r49z-40，`2,203,596 B / 1F625139E0FC0106FCD288A509C87C0741D784E1C619F56F9FA42DC1F0B483F2`。
**未做**：撤销栈不落盘（刷新即清空），所以用户若已刷新，那一次排缝无法回滚；「按编号重排回方阵」的急救按钮没做。

### 20t. r49z-41 · 组内间隙跨组提醒 + 透明底导出

**用户要求**：「加一个不在同组内提醒不在同一组内不要使用组内间隙，并且增加透明底导出选项」。

**① 组内间隙跨组守卫**
- 新增 `seamCrossGroups(ws)`：判据是**组**不是「堆」——统计选中块落在几个 `store.member` 组里、还有几块未编组。全未编组或全在同一组 → 返回 null（不提醒）；≥2 组，或 1 组 + 有未编组 → 返回 `{groups, free, names, text}`。
- 实时路径 `seamGapLiveApply`：命中就**不排**，把 `#habSeamGapNote` 改黄字说明（列出各组块数），并明说「当前 X pt 还没生效」。
- 「应用」`#habSeamGapGo`：命中就 `confirm()` 二次确认，写清各堆块数与被覆盖的风险；取消则不改任何坐标。
- 组行「⋯」菜单的「按 X 只排这一组」本来就只吃这一组的块，不走守卫。
- 早期版本用 `seamGapPartitions` 的分堆数做判据，结果**误伤**：排缝把块拉开到 28 单位以上后，同一堆未编组的块会被切成多个簇 → 正常用法也弹提醒。所以改成按组判断。

**② 透明底 PNG**
- `ledComposeFrame(g, scene, T, isLoop, W, H, cache, transparent)`：`transparent` 时 `clearRect` 代替铺黑。
- 新增勾选框 `#habExpAlpha`「透明底（PNG 只留丝）」，默认不勾。
- `ledExportImage`：勾上则 `getContext('2d',{alpha:true})`、compose 传 transparent，文件名带 `_alpha`，状态栏注明「透明底」。
- `ledExportFrameZip`：同样读开关，但只在 `fmt === 'png'` 时生效（JPEG 无 alpha）；两处 compose 调用都传 `transparent`。
- 视频（WebM）保持黑底，未改编码路径。

**实测（Playwright）**
- 3 块全未编组填 20 pt → 照常实时重排（无提醒）。
- 组 2 块 + 未编组 1 块填 30 pt → 实时不排、黄字「组 2 块 · 未编组 1 块」；应用→弹窗→取消坐标不变（`b0 === snap()` true）→再应用接受则改动。
- 只选组里 2 块填 12 pt → 直接排、无弹窗。
- PNG alpha：不勾 → 颜色类型 2（RGB）；勾上（800×800，跑到 3 s）→ 颜色类型 6（RGBA），四角 alpha＝0，alpha>8 的丝像素 7317 个，最大 alpha 36。文件名 `weave_still_800x800_3s_alpha.png`。
- `check-js` blocks 13 / bad 0；无 pageerror。

**文件**：`1,052,541 B / 0620DCCCC3F08922BD2C1A9EE36A8B60463273F6831D9BB6159CBFBF6217CDA1`（三副本一致）。
**说明书**：第 42 节，页脚 r49z-41，`2,206,432 B / 9AEAA59EBDA1190C144D7839CEEB083C477A54D255FE1B2CA11D62AF4B8655D1`。

### 20u. r49z-42 · 透明视频（浏览器做不到，改为 PNG 序列 + ffmpeg 一行命令）

**用户要求**：r49z-41 里只做了透明 PNG，视频仍黑底；用户回「要」，即要透明视频。

**先做可行性实测（结论：浏览器编码器写不出 alpha）**
- `MediaRecorder` 录 VP9 透明画布 → ffprobe `pix_fmt=yuv420p`，无 alpha 平面（画的透明区域全变黑）。
- `VideoEncoder.configure({ alpha: 'keep' })` → `NotSupportedError: Alpha encoding is not currently supported.`（VP9 与 VP8 均如此；`isConfigSupported` 返回 supported:false）
- `MediaRecorder.isTypeSupported('video/webm;codecs=vp9,alpha')` → false。

**做法（不改编码链路，只加导出桥）**
- UI：`#habFramesStatus` 下方加一行两个按钮 `#habAlphaVidWebm` / `#habAlphaVidMov`，提示段落 `#habAlphaVidNote`。
- `habAlphaVideoCmd(kind)`：按当前 `habVidDims()` 与 `#habVidFps` 拼命令——
  - WebM：`ffmpeg -framerate <fps> -i f_%05d.png -c:v libvpx-vp9 -pix_fmt yuva420p -auto-alt-ref 0 -crf 28 -b:v 0 -row-mt 1 out_alpha_<W>x<H>.webm`
  - MOV：`ffmpeg -framerate <fps> -i f_%05d.png -c:v qtrle -pix_fmt argb out_alpha_<W>x<H>.mov`
- `habCopyText()`：`navigator.clipboard.writeText` → 失败退回 textarea + `execCommand('copy')`（file:// 下也可能被拦，所以有兜底并提示）。
- `habAlphaCmdGo(kind)`：复制后把命令整行显示在 `#habAlphaVidNote`；若帧格式是 JPEG 或没勾「透明底」，追加黄字提醒（不阻断复制，尊重用户当下选择）。
- `ledExportFrameZip`：新增 `localCmd`，透明底时状态栏改为给 WebM 命令（不再给 libx264，H.264 不写 alpha）。

**实测**
- 命令逐字复现跑真帧：WebM 流标签 `alpha_mode=1`；`-c:v libvpx-vp9` 解码首帧 → 四角 alpha=0、alpha>8 像素 7431（原图 7317）、最大 36→40。
- MOV：qtrle 解出的 alpha 直方图与原图完全一致（max 36 / 7317 / mean 10.3）。
- 对照坑：`prores_ks 4444` 的 alpha 会被拉满（max 255、54044 个像素），所以不用 ProRes。
- 解码 WebM 必须指定 `-c:v libvpx-vp9`，否则默认 vp9 解码器忽略 alpha 平面，误判「没有透明」。
- 序列出帧路径（alpha canvas + `toDataURL('image/png')`）实测 PNG 颜色类型 6。
- `check-js` blocks 13 / bad 0；无 pageerror。

**文件**：`1,056,649 B / 8B35CE0A1B2A300CC5097C8A9302E3B8D63EB3ED05411D68F7C1DBD898E42202`（三副本一致）。
**说明书**：第 43 节，页脚 r49z-42，`2,209,528 B / FD06BFD30B68332D70E5D870244C9D114F68B527780EBCEC584246DECE3B0043`。

**遗留**：没做「浏览器内直接出透明 WebM」——技术上不可能（见上）；短视频若真要网页内透明，只能出 APNG（体积大、剪映不吃），目前不做。

### 20v. r49z-43 · 录制按钮下面加「要透明底？」引导

**用户要求**：录制按钮旁边加一行小字，点了直接把人引到透明流程。

**做法**
- HTML：`#habVidStatus` 后面加 `#habVidAlphaHint`（一句「这里录出来一定是黑底」+ 内联链接按钮 `#habVidToAlpha`「走透明 PNG 序列 →」，无边框、下划线、绿色）。
- `habVidAlphaJump()`：`scrollIntoView({block:'center', behavior:'smooth'})` 到 `#habAlphaVidNote`，`focus()` 到 `#habAlphaVidWebm` 并给 2px 琥珀描边、1.4 s 后撤掉（不常驻，避免视觉噪音）；toast 把当前该改的设置念一遍（勾没勾透明底、帧格式是不是 JPEG）。
- **不改用户设置**：只提示，不自动勾「透明底」、不自动切 PNG——参数控制权留在操作者手里。
- 绑定 `on('habVidToAlpha', ...)`。

**实测**：点击后 `#habAlphaVidWebm` 从视口外(btnTop 2937)滚到 716、`document.activeElement.id === 'habAlphaVidWebm'`、`boxShadow` 为 `rgb(255,210,122) 0 0 0 2px`；`habExpAlpha.checked` 仍 false、帧格式仍 png（设置未被改动）；无 pageerror。

**文件**：`1,058,191 B / 9EBD61F9335341545F30E2A9BBE7FC900A1C678B6D5FB6DF63E4BE7964694EAB`（三副本一致）。
**说明书**：第 43 节末尾补一条 tip，页脚 r49z-43，`2,209,806 B / 1CFFFA348425E3DF2E7664693595CD7E158C6FFED80F265895914BC985455834`。

**踩坑**：`使用说明.html` 的 s43 段是压在一行里的（`</div></section>` 之间没有换行），按「带换行」的锚点替换会断言失败；改锚点后再写。


### 20w. r49z-44 · 说明书瘦身：内联图改外链（2.11 MB → 194 KB）

**用户报障**：「为什么说明书这么卡加载不出来」。

**诊断（实测）**
- 原文件 `docs/使用说明.html` 2,209,806 B，其中 **1,961 KB（89%）是 4 张内联 base64 截图**；gzip 后仍 1,597,570 B（base64 几乎压不动）。
- **更要命的是 3 张图本身是坏的**：2160×1350 那三张 IDAT 的 zlib adler 校验失败（`Error -3 ... incorrect data check`），Chrome 报 `naturalWidth 2160×1350 / complete:true`，但把像素画到 canvas 只有顶部约 50 px 有内容、其余全白。也就是白背着 1.9 MB 换一堆空白。
- 只有第 4 张（图层面板 500×340，51 KB，`data URI`）是完好的。
- 本地 file:// 打开本来只要 826–1171 ms（不算卡），线上 `Pages` 走公网 gzip 仍 1.6 MB，慢网下就是「一直转圈」。

**做法**
1. 3 张坏图重新截：Playwright 起 1440×1000 无头页 → 铺 4×3 共 12 块（`#habMosaicCols/Rows/Tile` + `#habAddMosaic`）→ `#habStart` 跑 9 s 让丝长出来 → `#habPause` → 用 `__studioHabitat.toClient(x,y)`（**返回 `{clientX, clientY}`，不是 x/y**）算块中心 → 点一下进编辑态（`#habEditHud` 显示）→ 右键出菜单。
2. 4 张图全部落到 `docs/figs/`：三张界面图缩到 1120 宽存 **WebP q90**（85/117/116 KB），图层面板保持 **PNG**（51 KB，文字清晰）。
3. HTML 里 `src="data:image/png;base64,…"` → `src="figs/…"`，`<img>` 补 `width/height/loading="lazy"/decoding="async"`（有宽高就不跳版）。
4. 图注 3 改成与实际界面一致：**四角琥珀色方点是锚点，边上的小白方点是边中点**（原来写「白色方点是锚点」）。
5. 加 `tools/pack-doc.py`：需要发给别人「只有一个文件」时跑一次，把 figs 重新内联成 `docs/使用说明-单文件版.html`（194 KB → 687 KB，四张图都验证可解码）。**源文件始终是外链版**，不要两份同时手改。

**实测（file:// 1440×1000 无头）**：`wall 54 ms`（原 826–1171 ms）、`DCL 25 ms`、`load 40 ms`；`data:image` 计数 0；四张图全部 `complete && naturalWidth>0`（1120/1120/1120/500）；无 pageerror。滚到底再回顶，滚动顺畅。

**线上核验**：`Range 0-29999` 与本地逐字节相等（`198,820 B`，`16b4473`）；四张图 HTTP 200 且字节数精确 87,472 / 120,026 / 119,228 / 51,835，Content-Type 为 `image/webp` × 3 + `image/png`；公网 gzip 后 **78,423 B**（原 1,597,570 B，约 1/20）。

**踩坑**：Python `open(..., 'w')` 在 Windows 把 `\n` 写成 `\r\n`，工作区于是 199,191 B、和线上 blob（LF）比对会「假 DIFF」；用二进制读写 + `replace(b'\r\n', b'\n')` 归一，再 `git hash-object` 对齐 blob sha 才算过。

### 20x. r49z-45～51 · 点选/急救/撤销/多缺口/feather/镜头轨 + 编组收缝与镜头板

**45–50**（已单独提交 `601fdd9`）：点选精度、按编号重排方阵、蚕室撤销不串描图器、一格多缺口、孔/缺口 feather、`camTrack` 运镜。12 个 `docs/*.bak.html` 已 `git mv` 到 `backup/`（`34309b2`）。

**51（本版）**：用户否定「编组锁死缝宽」和旋转。改成编组内块在 `habitat.join.{t0,t1}` 区间**逐渐贴无缝**（`refreshJoinPose` / `ax,ay`），不重织格内丝路；边界用 joinBlend 去缝搭丝。摄像机/关键帧收到 `#habFilmDock`（默认收起）。预览宽度 `#previewScale`、缩略 `#habMiniScale`。

接手简报改读 **`CURSOR_HANDOFF_r49z51.md`**。说明书尚未同步这些 UI。

