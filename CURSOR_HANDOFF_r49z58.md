# r49z-58 交接：镜头时间轴 v2（视觉与可读性）

> 这一版**没有上线**（用户明确要求：本版先不上线，完善 + 校验通过后先征求同意）。
> `docs/index.html` = `editor/silkworm-tracer.html` = `editor/蚕轨迹描图器.html`，三副本逐字节一致：
> 1,180,229 B，SHA256 `E56735E36449CDCDD03470C1EF4CFA056CC3B0FCE034825AFD7157DE854C0113`。
> `python tools/check-js.py docs/index.html` → blocks 13 / bad 0。

## 一、这一版解决的问题

r49z-57 的时间轴功能全在，但**看不清、不敢点**：头部十几个按钮挤成一行、轨道 22 px、检查器文字互相压、标尺右端数字溢出、键太小。

r49z-58 只动**外观、排布、光标与文案**（交互语义、数据格式、导出链路一律没变）：

1. **头部两行式**：标题 + 大号播放头读数 → `＋ 打帧（镜头）`/复制到此刻/删键 → 适配键/全区间/‑/+ → 视窗范围 → 三个开关 → 汇总。按钮按「动作组」分包，危险按钮单独配色。
2. **一行快捷键提示**（`.hab-seq-hint`）：打帧、改时刻（← →，Shift 一次 1 s）、删键、看动画，四条各一句。
3. **行头带色点**：镜头橘 / 收缝绿 / 块缝蓝，选中轨加描边高亮；块缝行头直接显示「第 N 块 · k 键」。
4. **画布重画**：标尺 26 px + 次刻度 + 网格线，刻度数字超出右边界就不画（不再压边）；菱形 6.5 px、选中加白描边和光晕；缓动档位和缝宽数值改成带底的小胶囊；收缝条变成圆角条 + 两端抓手 + 条内文字「有缝 → 无缝 · 0.5→2.6s」；播放头改成橘色气泡显示 `1.4s`。
5. **键属性卡**（右栏）：标题写明「框越小＝推得越近」这类判断口径；每个字段是 `标签 + 输入 + 单位` 的小胶囊，不再错位；块缝键多一个「作用于：第 N 块」下拉，可直接换块。

## 二、顺手修掉的三个真 bug

| 现象 | 根因 | 修法 |
| --- | --- | --- |
| 连续打三个镜头帧，三帧框宽一模一样 | `#habCamPx` 输入后有 420 ms 去抖，而帧循环里的 `refreshCamNumbers` 在这段窗口把输入框改回旧读数，`camCommitPx` 读到的是旧值 | 输入时把原始值挂到 `el.dataset.pending`，`refreshCamNumbers` 遇到 pending 不回写，提交后清掉 |
| `camRect(t)` 给死时间也返回「手上这一框」 | r49z-57 的 `camDirty` 分支没区分「问当前」和「问某一秒」，导致导出取帧也锁成同一个框 | 只在 `tAbs == null` 时走 dirty 分支 |
| Delete 删键时把整块织网一起删了 | 页尾还有「捕获态 Delete＝删选中织块」的 window 监听；同一节点上的监听器 `stopPropagation` 拦不住 | 改 `stopImmediatePropagation` |

## 三、实测数字（Playwright，1700×1080）

- 镜头三键（用 `#habCamPx` 先 seek 再改框再打帧）：`w = 1018.2 / 487.0 / 287.2`；`camRect(t)` 采样 `0.4→1018.18, 0.6→935.18, 0.8→752.57, 1.0→569.96, 1.2→486.96, 1.7→387.07, 2.2→287.18`（`inout` 缓动生效）。
- 块缝两键 `[{t:0.6,g:12},{t:2.4,g:0}]`，`gapAtTime` 采样 `0.5→12, 1.5→6, 2.4→0, 3.0→0`；`export().agents[].weave.gapTrack` 长度 2。
- 交互回归：点菱形选中 → 检查器显示「镜头键」；拖键 `1.0 → 1.6`；检查器改缓动 → 只有该键变 `linear`；右键删键 `[0.2,1.6,3.0] → [0.2,1.6]`；块缝轨双击在 1.8 s 建键且取的是插值缝宽 `4.514`；Delete 后 `units` 仍为 1、只少一个键；滚轮缩放 `3.0 → 3.54`。全程无 console 错误。
- 版式：`#habitat` 内 `seq 212 px + .hab-time 48 px`，`timeBottom = 1080 = vh`，不裁切；1280 宽下头部自动折行但不溢出。

## 四、仍是「待定」的

1. 缓动只有 5 档预设（线性/缓入/缓出/缓入缓出/阶梯），**没有贝塞尔手柄曲线编辑器**。
2. 块缝轨作用于「当前选中的织块」，多块要逐块打；没有「一次给所有块打同一套缝宽」的批量键。
3. 「拖框自动打帧」默认开。
4. 收缝仍是整组 `habitat.join`，块缝是逐块 `gapTrack`，两套语义没合并。
5. 块缝动画的**像素级 A/B 对照没拍成干净图**：网格蚕室的织造进度绑模拟时间，用脚本强改 `duration` / 重导入会让块停在 0% 进度，截出空场。链路本身是 `drawWeave → gapAtTime(agent) → gapTrackSample(a, __tNow || simTime)`，代码层已核。

## 五、如果要接着改

- 按名 Grep：`seqDraw` `seqInspector` `seqSyncHead` `seqSyncHeads` `seqDiamondAt` `seqChipAt` `seqRoundRect` `seqField` `seqBindToolbar` `gapAtTime`。
- 回退：`C:\Users\54364\AppData\Local\Temp\old_r49z56.html`（r49z-56 全文）覆盖后重跑
  `pz_r49z57_seq_patch.py` + `b/c/d/e` 四个补丁即可回到 r49z-57；
  本轮的三个补丁是 `pz_r49z58_pending.py`、`pz_r49z58b_camrect.py`、`pz_r49z58c_v2.py`（均在 `C:\Users\54364\AppData\Local\Temp\`）。
- 上线流程见 `CURSOR_HANDOFF_r49z53.md`（tunnel → push-via-api → verify-live）。
