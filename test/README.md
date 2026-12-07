# 本地试验（不上 GitHub Pages）

这个目录**不在** `docs/` 里，Pages 站点根是 `docs/`，所以这里的 HTML 不会上线。

当前：`block-motion-sandbox.html` —— 块位移（**只平移 x/y，不旋转、不改尺寸**）的 C 方阵→现状 / A 关键帧对照。用来看编组、接缝、C 落点后再决定写不写进主程序。

实测图和视频：`C落地实测.md` 与 `out-c-landings/`。

本地打开：

```
cd H:\tool\silkworm-trajectory\test
python -m http.server 8767
```

浏览器访问 `http://127.0.0.1:8767/block-motion-sandbox.html`
