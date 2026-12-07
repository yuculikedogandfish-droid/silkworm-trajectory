# 交接 · silkworm-trajectory（r49z-52，2026-12-07）

> 接手先读**这一份**。上一份 `CURSOR_HANDOFF_r49z51.md` 的仓库/发布/坑仍然有效，本文只补 r49z-52 这一轮的孔洞修复。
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

## 5. 改这些时按名找（锚点）

`holeRXY` `holeIsEllipse` `holeNorm` `holeSDF` `holeDistOut` `holePushOut` `holeNormalAt` `weaveAllowed` `resolveOutOfHoles` `holeFree` `clampCell` `segCrossHole` `segHitsHole` `weaveThread` `addIslandAtPoint` `weaveCellLocal` `ensureShapeOverride` `dropWeaveCellCache` `weaveCellContent`（缓存 key：`holesSig` / `notchSig` / `featSig`）。

## 6. 还没做 / 下一轮可以碰

1. **`clampCell` 里 `resolveOutOfHoles` 被 `!edgeMargin` 挡住了**：走「接成一片 / 并集织场」（`cell.edgeMargin > 0`）时不做孔洞回推，孔洞靠 `weaveAllowed` 的采样密度规避。本轮未动（改它会牵动接片缝的既有观感），如果再现"接成一片的块里孔洞有杂线"，从这里查。
2. 说明书（`docs/使用说明.html`，页脚 r49z-43）从 r49z-45 起就没跟：收缝、镜头板、本节孔洞修复都没写进去。要不要补一节待定。
3. 圆孔的像素回归没做逐帧比对，只做了几何量与肉眼截图。

## 7. 发布（与 r49z51 简报第 8 节相同）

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
