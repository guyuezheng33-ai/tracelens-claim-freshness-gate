# TraceLens demo v4 — 可复现归档

本目录是 v4/v6 演示视频的合成器、真实素材与录屏脚本归档，使评委/owner 能从仓库重新合成成片。

> 状态（2026-12-10 更新）：历史成片 `../tracelens-demo-v4.mp4`（v4 无声版，79.2s / 约 7.55MB）已从当前版本移除（git 历史可恢复，或用下方 `build_video_v4.py` 重新生成）；当前推荐成片是下方 **v6.3 pageis 修复版**有声片 `../tracelens-demo-v6.mp4`（文件名不变；v6.3 仅重截修复 Export self-check 两处 “pageis” 粘连错别字，旁白/字幕/时长/时间轴/音轨与 v6.2 完全一致，音轨复用 v6.2；线上 YouTube <https://youtu.be/r3bhrClsV1g>，GitHub Pages 直链为同一文件）。

## 当前推荐：v6.3 pageis 修复版有声片（2026-12-10 晚；文件名仍为 tracelens-demo-v6.mp4）

当前成片是 `../tracelens-demo-v6.mp4`（v6.3 pageis 修复版，2026-12-10 晚；103.2s / 1600×900 / 25fps，14 段云端神经 TTS 英文旁白 + 12 条逐 cue 对齐烧录字幕，6,136,778 bytes，SHA256 `76118C73405206E424323C367E2213983859C643BD0F3DC39E935F4B410AC3BF`；v6.3 仅重截 s2-home 与 s6b 两处 Export self-check 画面修复 “pageis” 错别字，素材为 `assets/home-fixed.mp4` 与 `assets/ui-scan-selfcheck.png`，旁白/字幕/时长/时间轴不变，音轨复用 v6.2；v6.2 曾改 S7 复现命令并补仓库根 `demo_summary.py`）。复现顺序（用仓库 venv；`make_voiceover_v6.py` 需联网从 `vo_urls_v6.json` 下载 14 段 TTS，原始片段缓存于 `build_v6/vo_cloud`）：

```powershell
cd trace-lens/demo/v4
..\..\.venv\Scripts\python.exe build_video_v6.py      # 9 个固定机位片段 -> build_v6/，concat 出无声 ../tracelens-demo-v6.mp4
..\..\.venv\Scripts\python.exe make_voiceover_v6.py    # 下载/缓存 TTS -> 混音 -> mux，覆盖为有声 ../tracelens-demo-v6.mp4
```

- 真源与全局时间轴：`vo_script_v6.json`（9 个场景、14 段旁白窗口）；TTS URL：`vo_urls_v6.json`。
- `build_v6/` 是中间产物目录（片段、无声片、混音、TTS 缓存），已被本目录 `.gitignore` 忽略，不入库。
- 下文“成片与字幕 / 重新合成 / 真实性边界”主要描述 **v4 无声归档**（`build_video_v4.py`，79.2s，无音轨）；v6.x（v6.1/v6.2）与 v4 共用 `assets/` 真实素材。

## 成片与字幕

- `../tracelens-demo-v4.mp4`（v4 无声归档，79.20s / 1600×900 / 25fps / H.264 yuv420p / 无音轨 / 烧录英文字幕，约 7.55 MB）：**已从当前版本移除**，可由 `build_video_v4.py` 重建或从 git 历史恢复。
- `../voiceover.srt`：14 条字幕，与烧录字幕逐帧一致（由 `gen_srt.py` 从场景定义生成）。

## 目录内容

- `build_video_v4.py`：合成器（Pillow + imageio-ffmpeg rawvideo 管道，逐帧叠加底部字幕栏）。所有输入走相对路径 `assets/`，中间产物输出到 `build/`；全量渲染后 concat 并复制到 `../tracelens-demo-v4.mp4`。
- `gen_srt.py`：从 `build_video_v4.build_scenes()` 生成全局时间轴 SRT。
- `contact.py`：抽取指定时间点拼成带时间戳的联系表（逐帧自检用）。
- `render_terminal_v4.py`：终端段高保真重绘器（从真实实跑文本生成终端视频；其输入 `real-outputs/` 来自本轮实跑，仓库内对应 `docs/scan-verdict.json` 等已提交判定文件）。
- `record_ui.js` / `capture_final.js`：Playwright + 系统 Chrome 对在线 graph explorer 的真实录屏 / 高清截图脚本（重新生成 `assets/record-ui.mp4` 与 `assets/ui-*.png`；需 `playwright-core` 与本机 Chrome）。
- `assets/`：合成器直接使用的真实素材。
  - `record-ui.mp4`：在线产品真实交互录屏（77.32s，Playwright 驱动系统 Chrome headless，按真实按钮点击/滚动）。
  - `scan-sample.mp4`：真实 CLI 输出的高保真重绘终端段（S4；命令与数字均来自实跑，画面内标注 "real output re-rendered for readability"）。
  - `ui-pr-block.png`：真实 GitHub PR #1 截图（S1）。
  - `ui-scan-selfcheck.png`：真实"导出自检 7/7 PASS"面板截图（S6）。
  - `ui-prov-q6.png` / `ui-conv-q9.png` / `ui-home.png`：Q6 / Q9 / 首屏备选高清截图（素材证据；合成主流程的 S2/S3/S5 用的是 `record-ui.mp4` 视频段）。

## 重新合成

使用仓库 venv（含 Pillow、imageio-ffmpeg）：

```powershell
cd trace-lens/demo/v4
..\..\.venv\Scripts\python.exe build_video_v4.py                      # 全量 8 场景 + concat + 复制到 ../
..\..\.venv\Scripts\python.exe build_video_v4.py --only s2-home,s3-q6,s5-q9,s7-close
..\..\.venv\Scripts\python.exe gen_srt.py
```

- 全量渲染约 8–10 分钟（约 2115 帧，纯 CPU x264 编码）。
- `--only` 只渲染指定场景到 `build/`，**不**自动 concat/复制；全量模式才会写 `build/concat.txt`、拼接并复制到 `../`。
- 渲染依赖 Windows 字体（Segoe UI / Consolas，`C:/Windows/Fonts`）；在其他 OS 上需替换 `font()` 内字体名。

## 真实性边界（评委可能问）

- 在线 graph 段与 PR 段是真实页面 / 真实截图；合成只叠加底部字幕栏、章节标签与（图片场景的）浏览器框，**不修改任何产品像素或数据**。
- 终端段是真实输出的高保真重绘（非实时屏幕录制），画面内已明确标注。
- 【v4 无声归档】v4 成片无库存视频 / 音乐 / 图片，无 TTS、无克隆声音，无音轨 + 烧录英文字幕；当前 v6.3 有声片的旁白沿用 v6.1 的 14 段云端神经 TTS（通用合成音色，非真人录音、非真人声纹克隆；v6.2 未重跑 TTS，直接复用 v6.1 的 AAC 音轨以保证旁白零变化），见上方“当前推荐：v6.3 pageis 修复版有声片”。
