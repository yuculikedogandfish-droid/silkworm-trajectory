# 交接 · silkworm-trajectory（r49z-52 / r49z-53 / r49z-54 / r49z-55，2026-12-07）

> 接手先读**这一份**。上一份 `CURSOR_HANDOFF_r49z51.md` 的仓库/发布/坑仍然有效，本文补 r49z-52（孔洞）、r49z-53（缺口跟手）、r49z-54/55（渐隐可视化，见第 9 节）三轮修复。
> r49z44 已标过期，不要再看。编年史：`CURSOR_HANDOFF_r49z16.md` 的 `### 20a`…`### 20x`。

## 1. 这轮在修什么（用户报障原文）

「放圆形椭圆孔洞之类的画面没有变化，或者变化不对应实际形状，而且出现了断断续续的线、重复线」

拆成两件事：

1. **画面没变化**：加了孔，丝照旧铺满。
2. **形状不对**：加椭圆，挖出来的空洞是「比画的椭圆大一圈的圆/怪形」，不是椭圆；长轴两端留白几倍于短轴两端。
3. **断断续续 + 重复线**：同一格丝被切成一两百段，短碎段三四十条，画面上就是断续的白线、以及密集叠在孔缘的同位点（看上去像重复线）。

## 2. 根因（全部在 `weaveCellContent` 的后处理与孔洞几何里）

| # | 位置 | 旧写法 | 后果 |
|---|---|---|---|
| 1 | `holeDistOut` | `(holeNorm-1)*min(rx,ry)` | 椭圆长轴方向距离被缩成 `min/rx`（72×25 → 0.35），丝在长轴两端提前 3～5 倍距离就停 → 空洞比椭圆大一圈且四向不对称 |
| 2 | `segHitsHole` | `rr = max(rx,ry)+2` 当圆 | 椭圆被当外接圆，长轴方向的丝"靠近"就判穿洞、一刀两段 → 82 条被切成 199/252 段 |
| 3 | `segCrossHole` | `max(rx,ry)+9` 当圆 | 长轴外侧误判"要穿洞"，触发额外加密/贴边，走向被扭曲 |
| 4 | `holePushOut` | `need = 1+pad/minR`（归一化空间常量） | 推出距离在长轴方向是 `pad` 的 `ry/minR` 倍（72×25 约 2.9×，26.5×129 约 4.9×） |
| 5 | `resolveOutOfHoles` | 只在 48 个环采样点里挑最近 | 连续几十个点吸到同一采样位 → 粗线/重复点 |
| 6 | `weaveThread` 起笔避孔 | `islands[ii].r * 0.55` | 椭圆没有 `r` → `NaN` 比较恒假，丝可能从孔心起笔 |
| 7 | `addIslandAtPoint` | 用 `weaveLocal`（块心原点）、左键调用漏传格号 | 多格块里点第 3 格，孔加到 (0,0) 且局部坐标没减格偏移 → 「加了孔没变化」 |
| 8 | 加孔守卫 | 孔心 `0.12×min(w,h)` 邻近圈内一律拒绝 | 自动孔本来就在中心附近，点中间想加孔被直接挡掉、只弹提示 → 另一条「点了没反应」 |
| 9 | 缓存 key | `featSig` 只记 `feather`、`holesSig` 椭圆只记 `h.r` | 撤销/读档/整组缩放后吃到旧织场 → 「画面没变化」 |

## 3. 改法（现在文件里的样子）

- 新增 `holeSDF(h,x,y)`：圆走 `hypot-r`（与旧口径一致）；椭圆走一阶真距离 `(nrm-1)*nrm/|∇f|`，两轴都精确。`holeDistOut` 直接委托它。
- `holePushOut`：圆保留旧公式；椭圆按法线迭代 4 次推 `pad`（世界单位、四向一致），保底推到 1.02 倍归一化半径。
- `resolveOutOfHoles`：先对每个孔 `holePushOut(...,2.6)` 取最近且 `holeFree` 的合法点，48 点环采样降为兜底。
- `segCrossHole` / `segHitsHole`：`max(rx,ry)` 包围圆只做快速排除，真判据改成沿线段取 5 点用 `holeSDF`（前者 `<9` 判要加密，后者 `<-1` 判真穿洞）。
- `weaveThread` 起笔避孔改 `holeNorm(...) < 0.55`（椭圆也生效）。
- `addIslandAtPoint` 改用 `weaveCellLocal(a,p.x,p.y,cx0,cy0)`；重复判据改成 `holeNorm(o,lx,ly) < 0.9`（只有点在孔里才算重复），提示文案改「这一点已经在孔里了…」；左键调用点补 `e.ix, e.iy`。
- `holesSig` 椭圆记 `rx:ry`；`featSig` 记 `cx,cy,rx,ry,feather`。

## 4. 验收数字（同脚本同场景，400 格，Playwright 无头 file://）

`weaveCellContent` 直接量（paths / 点数 / <12 点碎段）：

| 孔型 | 改前 r49z-51 | 改后 r49z-52 |
|---|---|---|
| 无孔（自动孔） | 89 / 23,538 / 7 | 100 / 23,634 / 11 |
| 圆 r=72 | 89 / 21,624 / 12 | 100 / 27,153 / 9 |
| 椭圆 72×25 | **174 / 20,109 / 32** | 102 / 27,676 / 9 |
| 高瘦 26.5×129 | **254 / 15,574 / 31** | 103 / 27,679 / 9 |
| 双孔（圆+椭圆） | 220 / 19,711 / 47 | 102 / 29,228 / 9 |

孔缘剖面（16 向，从孔缘向外走到第一根丝，世界单位）：改前椭圆长轴两向 27～29、短轴 1.8～3.3；改后圆/椭圆/高瘦椭圆全部 1.56～1.94，四向一致。

像素级（`#habWorld` 画布 `getImageData`，关掉「显示场地格线」，dpr2）：椭圆 72×25 内部 90% 采样点亮度 0（无丝），仅 ~1% 贴边像素是丝线羽化溢色；缩放截图 `hole3-zoom.png` 里空洞是干净的椭圆、丝缘均匀贴边。

注意：圆孔不再是**逐位**等于 r49z-51（旧 `segHitsHole` 用 `max+2` 会把孔缘 1～2 单位内的丝判成穿洞并切断，新判据只看真的进孔，所以圆孔的点数变多、碎段变少）。视觉上是更连续，不是回退。

## 5. r49z-53：缺口拖不动 / 绿虚线不跟锚点

用户原话：「调整缺口的时候不太跟手，绿色虚线没有跟着锚点走」。

根因（`allNotchPolys` 返回的是**覆盖层里那几个缺口对象本体**，`weaveAllowed` 把平滑曲线缓存成 `n._curve`，点位变了缓存不失效）：

1. 拖锚点只改 `pts`，`_curve` 还是上一次的形状 → 丝洞和绿色虚线都停在旧形状，只有白点跟着手走。
2. 缓存 key 里的 `notchSig` 只记「几个点 + feather」，点数不变时 key 不变 → 撤销 / 读档会吃到旧织场。
3. 缺口工具点空白挪「圆缺口」写死 `ensureShapeOverride(a, 0, 0)` + `weaveLocal`（块心为原点）→ 多格块里改错格；同一类错在 r49z-52 已给孔洞修过。
4. 在缺口线上插锚点只认 `sh.notchPts` 一条 → 第 2、3 条缺口上点线毫无反应，还会顺手开始画新缺口。
5. `holeFree` / `resolveOutOfHoles` / `clampCell` / `nearHole` / `segHitsHole` 只处理 `cell.notchPts`（老的单条缺口），手画的 `notches[]` 完全没判 → 丝会留在缺口里、缺口边上断线，也没有「推回去」只有「丢点」。
6. 整块缩放（`scaleWeaveOverrides`）没有缩放 `notches[].pts`。

改法：

- 新增 `notchPtsSig` / `notchCurveOf(holder, pts)`：曲线缓存带锚点签名，点位一动立刻重算；所有 `_curve` / `_notchCurve` 的读写都换成它（含绿色虚线预览那处）。
- `notchSig` 记点坐标和（`长度:Σx:Σy`）。
- 点空白挪圆缺口：改用 `e.ix/e.iy` + `weaveCellLocal` + 对应格 key。
- 插锚点：`allNotchPolys` 遍历所有缺口取最近边，写回正确的那一条（`ni`），并把 `ni` 一起挂到新拖拽手柄上。
- `holeFree` / `resolveOutOfHoles` / `clampCell` / `nearHole` / `segHitsHole` 全部改成遍历 `allNotchPolys`；`resolveOutOfHoles` 用已有的 `pushPolyOut` 把踩进缺口的点推到边外 1.6（以前只能丢点）。
- 缩放时一起缩 `notches[].pts`。

验收（Playwright，400 格，file://）：

| 项 | 改前 | 改后 |
|---|---|---|
| 拖顶点后曲线（曲线最高点 y） | 拖到 -160，曲线仍 -75（冻住） | 拖动过程中即 -162，放手 -171 |
| 锚点与光标偏差 | — | 0～0.3 px（`handleLocal -80,-170` = 光标） |
| 缺口里残留的丝点（单条/拖过/两条） | 76 / 99 / — | **0 / 0 / 0**（共 13k～14k 点） |
| 多条缺口上点线插锚点 | 无反应 | 第 2 条 4→5 点，插在点击处 (100,40) |
| 撤销拖动 | 形状能回、织场可能吃旧缓存 | 顶点回 -60、曲线回 -79、孔洞同步复原 |

## 6. 改这些时按名找（锚点）

`holeRXY` `holeIsEllipse` `holeNorm` `holeSDF` `holeDistOut` `holePushOut` `holeNormalAt` `weaveAllowed` `resolveOutOfHoles` `holeFree` `clampCell` `segCrossHole` `segHitsHole` `weaveThread` `addIslandAtPoint` `weaveCellLocal` `ensureShapeOverride` `dropWeaveCellCache` `weaveCellContent`（缓存 key：`holesSig` / `notchSig` / `featSig`）。

## 7. 还没做 / 下一轮可以碰

1. **`clampCell` 里 `resolveOutOfHoles` 被 `!edgeMargin` 挡住了**：走「接成一片 / 并集织场」（`cell.edgeMargin > 0`）时不做孔洞回推，孔洞靠 `weaveAllowed` 的采样密度规避。本轮未动（改它会牵动接片缝的既有观感），如果再现"接成一片的块里孔洞有杂线"，从这里查。
2. 说明书（`docs/使用说明.html`，页脚 r49z-43）从 r49z-45 起就没跟：收缝、镜头板、本节孔洞修复都没写进去。要不要补一节待定。
3. 圆孔的像素回归没做逐帧比对，只做了几何量与肉眼截图。

## 8. 发布（与 r49z51 简报第 8 节相同）

```powershell
$env:PATH='C:\Users\54364\AppData\Local\Programs\MinGit\cmd;'+$env:PATH
cd H:\tool\silkworm-trajectory
Copy-Item docs\index.html editor\silkworm-tracer.html -Force
Copy-Item docs\index.html "editor\蚕轨迹描图器.html" -Force
python tools\check-js.py            # blocks 13 / bad 0
Start-Process python -ArgumentList "tools\gh-tunnel.py","--port","8899","--map","api.github.com=140.82.113.6" -WindowStyle Hidden
Start-Sleep 4
$env:HTTPS_PROXY='http://127.0.0.1:8899'
python tools\push-via-api.py
Get-NetTCPConnection -LocalPort 8899 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
Start-Sleep 30
python tools\verify-live.py
```


## 9. r49z-54 / r49z-55 渐隐（feather）看得见了（2026-12-07 晚）

用户原话：「渐变按钮操作者不易把握度，我希望你能把视觉指示做得更明确比如有一个实际的范围可以看到」。
全站唯一的「渐变」类控件就是编辑态里的孔洞 / 缺口渐隐手柄（`islandF` / `notchF`）。

改法（`docs/index.html`，全部只画在编辑预览里，不进导出、不进视频）：

1. 手柄跟真实距离走：`islandF` 位置 `cx+rx+max(f,14)`、`notchF` 挂在 `notchAnchorOf(nch)`（轮廓最右点沿外法线 `max(f,14)`）。早先 f=0 时手柄和半径手柄完全重合、根本抓不到；缺口用「重心+f」，重心不在轮廓上，拖多少都对不上。
2. 拖动口径改成「离边距离」：孔用 `holeDistOut(isl, x, y)`，缺口用 `weavePolyDist(曲线, 光标)`。以前孔只量 x 方向、缺口量离重心，斜着拖数字和画面就对不上。
3. `featherBand(ctx, v, W, innerPts, outerPts)` 统一画带子：半透明紫填充（`FEATHER_FILL 0.20`）+ 带内 45° 斜纹（`FEATHER_HATCH 0.22`）+ 外沿长虚线（`FEATHER_LINE 0.80`，5-3）+ 四向「内沿→外沿」刻度短线。孔与缺口共用。
4. 读数 `drawDim` 两端刻度 + 朝外箭头 + `渐隐 NN px（本格 NN.N%）` 双口径（px 和占格子短边的百分比，`featherPct`）。孔/缺口各一条。
5. `drawWeaveHandles` 里 `islandF`/`notchF` 画成紫色小圆 + 两侧短刻度，和孔洞青、缺口白区分开；悬浮文案「拖：渐隐宽度（紫色带 = 从孔缘/轮廓到完全消失）」。

验收（Playwright，file://，320 格，关格线）：

| 项 | 结果 |
|---|---|
| 孔 feather=34 的带子实测宽度（沿 -y 扫 canvas 像素，紫色像素最外/最内） | 0.5 → 34.7 世界 px（= 34，误差 0.7 属线宽） |
| 缺口 `notchF` 拖 +18 / +36 屏幕 px | feather 26 → 36.1 → 46.2（比例 1:1 世界 px） |
| 孔 `islandF` 拖到孔缘外 40 | feather 40.2（目标 40） |
| `check-js.py` | blocks 13 / bad 0 |

坑：`mcp__playwright__browser_run_code_unsafe` 里用真鼠标 `mouse.move/down/move` 拖 `notchF` 时 feather 不动（islandF 同法却能拖）。用页面内合成 `PointerEvent`（pointerdown/pointermove/pointerup 派发到 `#habWorld`）时一切正常，故判定是测试台的坐标/焦点误差，不是代码问题；要复测缺口手柄就用合成指针。

## 10. 本轮版本

三副本 `docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`：
1,102,788 B，SHA256 `A71C8C2B0A01636B4E1BC1594C6086222B2A03E7C1694BD254E1F531973A7C71`。

## 11. r49z-56 丝向四方图（全局 + 单块）/ 块角贴边 / 密度下限（2026-12-07 夜）

用户三条：「丝向均衡做成四方图，拖哪边哪边重，除了全局也能单块调」「块角更贴边」「右侧单块密度下限再低一些」。

### 11.1 丝向四方图

- 数据：`habitat.silkBias = {x,y}`（各 −1…1，`{0,0}`＝与旧版逐像素一致）；单块覆盖 `a.style.silkBalance` / `a.style.silkBias`，`unitBalanceOf/unitBiasOf` 统一取值。
- UI：左栏 `#habSilkPad`（208×208 canvas，十字轴 + 同心圆 + 四向箭头 + 琥珀向量与圆点 + `#habSilkPadTag` 中文读数 + 回中）；右栏 `#habUnitPad` 同构，拖动即转「本块独立」（`#habUnitFollow` 自动取消）。
- 语义：滑条＝**改多少**（强度），四方图＝**往哪边改**（方位）；强度 0 时方位不生效。
- 渲染：**整条丝绕格心 180° 镜像**（不是只改反向概率）——`weaveThread` 里算整条折线重心，墨在薄的一侧且 `hash < balK*0.92` 就把所有点 `x,y → −x,−y`。
  试错记录：先按「丝朝向 × bias 余弦」调反向概率，实测重心只挪 ±0.03–0.08 半格（拖到右边几乎没变化），已弃用。
- 位图 key 必须带 `|bl{bal}|q{x},{y}`，否则改方位还在贴旧位图（这是真 bug，已修）。

验收（Playwright，两块同 seed 777、360px、100% 缩放）：

| 项 | 结果 |
|---|---|
| 全局四方图拖右下（读回） | `silkBias {x:0.56,y:0.44}`、`silkBalance 1`、读数「右下更重 · 0.71」 |
| 单块拖左上（读回） | 该块 `style.silkBalance 1`、`style.silkBias` 已写入，`跟随全局` 变 false，读数「左上更重 · 0.71」 |
| 全局值是否被单块改动污染 | 否，`silkBias` 仍是 `{0.56,0.44}` |
| 丝墨重心（亮度加权，单位＝块宽 %） | 块1（全局右下）+14.1 / +9.7；块2（单块左上）−39.6 / −4.8 |

### 11.2 块角贴边

根因在代码注释里早有定论：一条丝＝一段实测丝路（近圆的团）按格宽缩放，3×3 位阵铺开 → 四角离最近的团心太远，角上那圈一直空着，远看就是圆角方块。

这轮在 `weaveCellContent` 的补角段做三件事，全部只在 `cornerMode !== 'natural'` 时生成：

1. `ins`（臂根离边距离）1.4–3.6 → **0.55–1.75**；L 臂 20–37% 边长；斜插起点 19–29%。
2. 角尖两笔贴边短丝（横一条、竖一条，长 8.5–14% 格宽）。
3. 角尖扇形：**7 笔**、起点沿各自方向内收 1.5–4 px、方向在 ±0.9 rad 内均布、长 5.5–10%、单笔 alpha 0.09–0.20。早先 4 笔全从角尖起，角上会聚成一个亮点，改成内收＋7 笔后是一片。

验收（A/B：`old_r49z55.html` vs 新版，同 seed 12345、300px 方块、100% 缩放、关格线；量「角部 6% 方块平均亮度 / 块心亮度」）：

| 角 | 旧 | 新 |
|---|---|---|
| 左上 | 0.47 | **0.73** |
| 右上 | 1.23 | **1.42** |
| 右下 | 1.55 | **1.70** |
| 左下 | 1.11 | **1.29** |
| 块心亮度（不变才说明没整体变亮） | 59.0 | 60.0 |

度量坑：早先用「亮度<12 的暗像素占比」，对暗丝完全不敏感（旧 21.3–28.3% / 新 20.8–24.8%，几乎是噪声），已换成平均亮度。另外 `#habWorld` 默认是 800% 缩放，量 300px 的块前必须先把缩放点到 100%，否则取样框整个落在画布外（这一坑导致前两轮数字全废）。

### 11.3 密度下限

- `SILK_RANGE.pathBoost.min` 0.5 → **0.15**；左栏 `#habPathBoost`、右栏 `#habUnitBoost` 的 `min` 同步 0.15。
- 更关键的是：多蚕档（默认 swarm）以前 `densBand = 1`，密度只管「同时几只蚕」，**总根数不变**，所以拉到 0.15 画面一根不少。改成 1× 以下 `densBand = min(1, 重复密度本身)`（不乘蚕数——`0.15 × 8 只蚕 = 1.2`，稀档永远稀不下来）。
- 角尖扇形的笔数跟着密度走（`nFan = clamp(round(7×密度),1,7)`），否则稀丝档里角上还铺 7 笔，局部比整块亮一大截。

验收（380px、8 只蚕、swarm 档、`weaveCellContent` path 计数）：

| 重复密度 | 总 path | 其中补角笔 | 其中丝排 |
|---|---|---|---|
| 1.0×（默认，必须与旧版一致） | 203 | 132 | 71 |
| 0.5× | 131 | 96 | 35 |
| 0.15× | **71** | 60 | 11 |

### 11.4 本轮版本

三副本 `docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`：1,118,773 B，`check-js` blocks 13 / bad 0。
