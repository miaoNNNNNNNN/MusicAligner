# 本地 OCR 模型

这些模型随安装包/仓库本地分发，运行时只通过 ONNX Runtime 在本机 CPU 推理，不联网、不下载。

| 目录 | 文件 | 用途 |
|---|---|---|
| `det/` | `ch_PP-OCRv4_det_infer.onnx` | 通用文本行检测（中日英共用） |
| `cls/` | `ch_ppocr_mobile_v2.0_cls_infer.onnx` | 文本方向分类（共用） |
| `rec_zh/` | `ch_PP-OCRv4_rec_infer.onnx`、`ch_dict.txt` | 中文/中英混合识别 |
| `rec_ja/` | `japan_PP-OCRv3_rec_infer.onnx`、`japan_dict.txt` | 日文假名/汉字识别 |
| `rec_en/` | `en_PP-OCRv4_rec_infer.onnx`、`en_dict.txt` | 英文/拉丁识别 |

每个文件的字节数、SHA-256 与下载/来源见 [manifest.json](manifest.json)。

## 许可证与来源摘要

- `det`、`cls`、`rec_zh`：来自 `rapidocr_onnxruntime==1.4.4` wheel，上游 PaddleOCR（Apache-2.0）/ RapidOCR（Apache-2.0）。
- `rec_ja`：`jahu00/PaddleOCR-JP-ONNX` 转换自 PaddleOCR 日文 PP-OCRv3；原模型为 PaddleOCR（Apache-2.0），但**转换仓库未声明 License**，公开再分发前请核实或替换。
- `rec_en`：`VrajVyas11/Multilingual_PureJS_Based_OCR`（仓库声明 ISC）中的 PaddleOCR PP-OCRv4 英文识别 ONNX。

完整信息与上游链接见仓库根目录 `THIRD_PARTY_NOTICES.md`。

许可正文（PaddleOCR、RapidOCR 的 Apache-2.0，英文镜像的 ISC，以及 `rec_ja` 来源说明）见 `THIRD_PARTY_LICENSES/models/`；每个模型的字节数与 SHA-256 见 `models/manifest.json`。
