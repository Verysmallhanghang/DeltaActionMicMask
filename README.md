# DeltaActionMicMask

MicMask 音色模型仓库（RVC v2 流式 ONNX）。**社区维护**，与 MicMask App 官方无隶属关系。

## 内容

- `base/` — 所有音色共用：`hubert_dyn8.onnx`（768 维特征）、`rmvpe_q8.onnx`（音高）；可选 `fcpe_q8.onnx`（MIT）
- `models/<音色id>/` — 每个音色一个目录，含 `<id>_stream_qdq.onnx`（标准档 0.35s）、`<id>_stream_b50_qdq.onnx`（省电档 0.55s）、`info.json`
- `previews/` — 音色试听（`source/` 为原始录音，`<id>/` 为转换结果）
- `tools/` — 转换、切片、清单生成脚本
- `file/`、`tts/`、`sounds/` — 文件变声、TTS、音效包

## 规则

- 只收 RVC v2 模型（v1 的 256 维特征 App 不支持）
- 每个音色必须带 `info.json`，`gender` 填 `male`/`female`/`anime`/`other`；`license` 写清授权，来源不明写「第三方模型，使用前请确认授权」
- 音效只收 CC0 / 可再分发素材，来源与协议写在 `LICENSES.md`
- `*.onnx`、`*.bin`、`*.refbin`、`parts/**` 走 Git LFS；试听 `.m4a`/`.wav` 走普通 Git
- 增删文件后必须重新生成 `models.json` 再提交

## 清单

`models.json` 由 `tools/gen_manifest.py` 生成，**不要手改**。GitHub 上 `--lfs-base` 不需要，用 `--host github` 模式生成相对路径即可。

## 自建仓库

任何人都可以按本规范建自己的仓库（GitHub / CNB 均可），把地址发给朋友在 App 里添加。请同样在首页写明来源、授权和「社区维护」声明。

## 授权

各音色授权见对应 `models/<id>/info.json` 的 `license` 字段；音效见 `sounds/LICENSES.md`；试听原始录音见 `previews/source/README.md`（CC0-1.0）。
