# r49z-62 交接：点图层不再弹提示、预览标时间、查叠块、新建工程、时间轴可收起、更高码率

**状态：已上线。**（2026-12-08，用户点头后与 r49z-63 一起推送；远端 main = `5431eaf62f06f232f9c3a8e71535f63b0b93385e`，`verify-live.py` 6/6 PASS。）本地两个提交先 squash 成一个再推（远端此前停在 r49z-61），原两段历史保留在本地分支 `backup-r62-r63`。

## 一、六条诉求与落点

| # | 诉求 | 改动位置（按名 Grep 更稳） | 做法 |
|---|---|---|---|
| 1 | 点一下图层就弹「松手放到『w…』处」 | `#habAgents` pointerdown / window pointermove / pointerup | pointerdown 只记 `{x0,y0,moved:false,pid}` + `selectAgent`；pointermove 位移 > **6 px** 才 `moved=true`、才 `hint`、才 `updateGhost`、才 `setPointerCapture`；pointerup 若 `!moved` 直接 return（不 toast）；新增 `pointercancel` 收幽灵 |
| 2 | 预览图要标时间点 | `#habMini` 新增 `.hab-mini-time`（`#habMiniT` 徽标 + `#habMiniNow` 勾选）；`habMiniDraw` / `habMiniSigOf` / `bindHabMini` | 默认仍「织满」（末帧），徽标橙字「织满 · 末帧 443.0 s」；勾「跟当前时刻」则不 bump `u`，按 `habitat.simTime` 画，徽标「当前时刻 30.0 s · 未织满」；sig 加 `f<时间×10>` 触发重画 |
| 3 | 点阵 / 叠影 | 右栏图层按钮行新增 `#habDupCheck`；函数 `dupWeaveGroups()` | 按「同位置（±1.5 世界单位）+ 同尺寸」分组，报 `wv-1=wv-2` 与多出块数；无叠块时明说「是丝线采样点」 |
| 4 | 要有「新建工程」 | `#habNew` + handler（在 `#habLoad` 绑定之前） | `exportHabitat()` → 清 `agents/orphanSilk/camTrack/cam/reference/layerGroups/selected`、`simTime=0`、`join` 关、`timeline.rangeStart=0/rangeEnd=null` → `importHabitat`；另调 `__layerStore.load(null)` 清旧编组；温湿度/丝线外观/导出设置保留 |
| 5 | 镜头时间轴可收起 | `#habSeqFold`（head 末尾）+ `.hab-seq.folded` CSS + `bindSeqFold()` | `folded` 隐藏 `.hab-seq-hint` 与 `.hab-seq-body`；状态存 `localStorage['habSeqFolded']`；展开时 `refreshTimeline()` 重绘。左栏 4759 行「默认收起」文案改成「标题栏右端可『收起时间轴』，收没收起会记住」 |
| 6 | 更高码率 | `#expBit`（描图器 iframe 内）、`#habVidBit`、`vp9LevelsFor()` | 描图器 8/16/28/**40/60/80/120**；蚕室 8/16/28/40/80/120/**160**（160＝`Math.min(160,…)` 网页端上限，故不摆 200）；VP9 等级改成「分辨率＋码率」双条件：>20→5.1、>40→6.0、>80→6.1、>180→6.2/6.1/6.0 |

## 二、实测（本机 Chrome，8125 静态服务）

- **点图层 A/B**（同一份三块场景，直接派发 PointerEvent）：
  - r61：pointerdown 后 `#habGhost` display=`block`、文本「拖到画布范围内松手」、`#habHint` 被改写；pointerup 后 toast「没有放到场地里，「wv-1」保持原位。」
  - r62：display=`none`、hint 不变、toast 不变；卡片拿到 `on` 类、`H.state().selected` 正确切换；控制台无 `setPointerCapture` 报错。
- **拖动仍可用**：pointerdown + pointermove 30 px → ghost `block`、hint 变拖拽说明；松手在画布外 → 落点提示照旧。
- **预览徽标**：`织满 · 末帧 443.0 s` ⇄ 勾选后 `当前时刻 30.0 s · 未织满`（勾回后立即恢复）；`habMiniNote` 同步「按末帧织满画 / 按 30.0 s 这一帧画」。
- **查叠块**：把 wv-2 叠到 wv-1 → toast「有 1 处叠块，多出 1 块：wv-1=wv-2」；挪开后 → 「查了 6 块：没有两块叠在同一处…」。
- **时间轴**：点击 → `hab-seq folded`、body `display:none`、按钮变「展开时间轴」、localStorage=`1`；刷新页面后仍是收起态；再点 → 恢复 `flex`、`0`。
- **新建工程**（confirm 自动 accept）：6 块 + 温度 27 ℃ → 点击 → 0 块 0 卡片、`simTime` 0、编组 0、温度仍 27、回提示「已新建空工程…」；随后 `addWeave` 正常建块（`_pendingBuild` 全清）。
- **码率/等级**：`isConfigSupported` 扫描 4 分辨率（2048×1536、2240×2240、1920×1080、3200×2400）× 6 码率（16/40/60/80/120/160）＝ 24 组，**全部落在 VP9**，16 Mbps 仍选 `50`（默认档行为未变），无一组退 VP8。端到端：2240×2240 点「导出视频」时 `VideoEncoder.configure` 实测 `vp09.00.61.08 @ 160 Mbps 2240×2240`（本次只在 configure 后中断，未跑完整 48 帧；写出/封装链路本轮未改动）。
- `python tools/check-js.py docs/index.html` → `blocks 13 / bad 0`；三副本 SHA256 前缀一致 `5E295AC9B3946742`，1,216,207 B。

## 三、说明书

`docs/使用说明.html` 210,077 → 215,415 B：新增第 46 节（六条逐条说明 + 实测数字），目录加「新建工程、收时间轴、更高码率」，页脚 r49z-62。

## 四、还没做 / 已知限制

- **未推送、未上线**。上线要走：三副本 Copy-Item → `check-js` → `gh-tunnel.py 8899` → `push-via-api.py` → `verify-live.py` 6/6。
- **160 Mbps 全片编码未跑完**（2240×2240×48 帧，本机 2.5 分钟仍未结束，主动中断）：只验证了编码器配置就是 6.1/160 Mbps。若想更快的端到端凭据，可用 640×480、2 秒的档跑一次。
- 「点阵 / 叠影」仍需要用户提供**他那个工程**（本地 localStorage，agent 侧拿不到）或截图才能定论；本轮给的是自查工具 + 两类成因解释。
- 叠块判定的容差是 1.5 世界单位 / 尺寸差 1 px，只认「几乎完全重合」，不做“部分重叠”报告。

## 五、备份

- `C:\Users\54364\AppData\Local\Temp\old_r49z61.html`（r61 主程序，1,206,323 B）
- `C:\Users\54364\AppData\Local\Temp\使用说明_r49z61_backup.html`
- 补丁脚本：`pz_r49z62.py`（六条主改）、`pz_r49z62b.py`（去掉 200 档 + byBit 补 6.0）、`pz_r49z62c.py`（左栏文案 + 清编组）、`pz_help_r49z62.py`
