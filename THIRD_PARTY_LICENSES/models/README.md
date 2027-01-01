# OCR 模型许可文件 / Model licenses

本目录包含与 `models/` 中 OCR 模型和字典相关的上游许可文本：

- `PaddleOCR-LICENSE.txt`：PaddleOCR 官方 Apache License 2.0 文本；适用于来自 PaddleOCR 的检测、中文/日文/英文识别模型上游。https://github.com/PaddlePaddle/PaddleOCR
- `RapidOCR-LICENSE.txt`：RapidOCR 官方 Apache License 2.0 文本（含 RapidOCR Authors 版权声明）；`rapidocr_onnxruntime` wheel 及其内置模型来自此处。https://github.com/RapidAI/RapidOCR
- `Multilingual_PureJS_Based_OCR-LICENSE.txt`：ISC 许可；英文识别 ONNX 模型的社区镜像仓库 https://github.com/VrajVyas11/Multilingual_PureJS_Based_OCR 声明。

## 日文模型（rec_ja）特别说明

`rec_ja/japan_PP-OCRv3_rec_infer.onnx` 与 `japan_dict.txt` 来源于 https://github.com/jahu00/PaddleOCR-JP-ONNX 。该仓库在 2027-01-01 获取时没有声明许可证文件（GitHub API license 为空），其 README 只说明该文件由 PaddleOCR 的 `japan_PP-OCRv3_rec_infer` 转换得到。上游 PaddleOCR 模型采用 Apache License 2.0（见本目录 PaddleOCR-LICENSE.txt），但转换仓库的再分发条款未明确；若需公开发布或商用，请向该仓库作者确认许可，或改用自行由官方 PaddleOCR 模型转换的 ONNX。

所有模型文件的 SHA-256 与来源链接见 `../../models/manifest.json`。
