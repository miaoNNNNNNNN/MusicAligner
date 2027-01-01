# Third-Party Notices / 第三方声明

MusicAligner 0.3.0 的**项目源代码**采用 [MIT License](LICENSE)，Copyright (c) 2027 @miaoNNNNNNNN。
本文件汇总项目使用或分发的第三方软件、模型和素材来源，供合规审查与再分发参考；它不是法律意见，具体以各上游项目的许可证正文为准。

## 许可证正文汇编

完整许可证正文已随仓库收录在 **[THIRD_PARTY_LICENSES/](THIRD_PARTY_LICENSES/README.md)**，并在 Release 中提供 `MusicAligner-0.3.0-third-party-licenses.zip`：

- [THIRD_PARTY_LICENSES/README.md](THIRD_PARTY_LICENSES/README.md)：总览、Qt/PySide6 许可路径说明、46 个发行包与许可文本的对应表及文本来源；
- [THIRD_PARTY_LICENSES/packages/](THIRD_PARTY_LICENSES/packages/)：`requirements.lock.txt` 的 42 个发行包，以及 `requirements.lock.all.txt` 额外包含的 `pip`、`setuptools`、`wheel`、`uv`，共 **46 个发行包**的许可正文（含嵌套的捆绑组件许可）；
- [THIRD_PARTY_LICENSES/models/](THIRD_PARTY_LICENSES/models/)：PaddleOCR、RapidOCR、Multilingual_PureJS_Based_OCR 的上游许可；
- [THIRD_PARTY_LICENSES/runtime/](THIRD_PARTY_LICENSES/runtime/) 与 [THIRD_PARTY_LICENSES/tools/](THIRD_PARTY_LICENSES/tools/)：CPython 3.12.10 运行时、NSIS 3.13 安装器工具许可；
- [THIRD_PARTY_LICENSES/manifest.json](THIRD_PARTY_LICENSES/manifest.json)：机器可读清单（包名、版本、许可证、上游、目录、文件）。

## 1. 运行时 Python 依赖

版本锁定见 `requirements.lock.txt` / `requirements.lock.all.txt`，顶层依赖见 `requirements.in` 与 `pyproject.toml`。

| 组件 | 版本 | 许可证（SPDX / 元数据） | 上游 |
|---|---:|---|---|
| PySide6 / shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only（Qt for Python 双/三选一） | https://pyside.org / https://code.qt.io/cgit/pyside/pyside-setup.git/ |
| Pillow | 13.0.0 | MIT-CMU | https://python-pillow.org / https://github.com/python-pillow/Pillow |
| numpy | 2.6.0 | BSD-3-Clause（附 0BSD / MIT / CC0-1.0 部分） | https://numpy.org |
| opencv-python | 5.1.0.95 | Apache-2.0 | https://github.com/opencv/opencv-python |
| onnxruntime | 1.32.0 | MIT | https://onnxruntime.ai |
| rapidocr_onnxruntime | 1.4.4 | Apache-2.0 | https://github.com/RapidAI/RapidOCR |
| RapidFuzz | 4.0.1 | MIT | https://github.com/rapidfuzz/RapidFuzz |
| SciPy | 1.18.1 | BSD-3-Clause | https://scipy.org |
| tinytag | 2.3.4 | MIT | https://github.com/tinytag/tinytag |
| pydantic / pydantic_core | 2.14.4 / 2.50.5 | MIT | https://github.com/pydantic/pydantic |
| PyYAML | 6.0.5 | MIT | https://pyyaml.org |
| ImageHash | 5.0.3 | BSD-2-Clause | https://github.com/JohannesBuchner/imagehash |
| colorama | 0.4.6 | BSD-3-Clause（元数据为 BSD） | https://github.com/tartley/colorama |
| flatbuffers | 26.12.11 | Apache-2.0 | https://google.github.io/flatbuffers/ |
| protobuf | 7.37.1 | BSD-3-Clause | https://developers.google.com/protocol-buffers |
| pyclipper | 1.4.0 | MIT | https://github.com/fonttools/pyclipper |
| Shapely | 2.2.0 | BSD-3-Clause | https://github.com/shapely/shapely |
| tqdm | 4.70.2 | MPL-2.0 AND MIT | https://github.com/tqdm/tqdm |
| six | 1.17.0 | MIT | https://github.com/benjaminp/six |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | https://github.com/pypa/packaging |
| PyWavelets | 1.10.0 | MIT AND BSD-3-Clause | https://github.com/PyWavelets/pywt |
| typing_extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions |

完整的 46 个发行包（包括表中未单列的 `altgraph`、`annotated-types`、`iniconfig`、`pefile`、`pluggy`、`Pygments`、`pip`、`setuptools`、`wheel`、`typing-inspection`、`pyinstaller-hooks-contrib` 等传递/构建依赖）的版本、许可摘要、上游链接与许可文本目录，见 [THIRD_PARTY_LICENSES/README.md](THIRD_PARTY_LICENSES/README.md) 的“发行包许可一览”。

> **PySide6 / Qt 注意**：发布 PyInstaller 安装包或便携版等二进制产物时，Qt for Python 的 LGPLv3 路径要求保留版权与许可声明、允许用户以修改后的 Qt 库重新链接等。PySide6/shiboken6 六个发行包的目录中已收录 `LGPL-3.0-only.txt`、`GPL-2.0-only.txt`、`GPL-3.0-only.txt` 全文、wheel 自带的 `LicenseRef-Qt-Commercial.txt`（商业许可参考）与 `Qt-LICENSE-NOTICE.md`（见 [THIRD_PARTY_LICENSES/packages/](THIRD_PARTY_LICENSES/packages/)）。0.3.0 产物未修改 Qt 库，并保留独立 Qt DLL（`_internal/PySide6/`）。**仍需复核**：PySide6 wheel 未随附 Qt 库内部第三方组件的完整声明，正式商用/严格再分发前请按实际用到的 Qt 模块，从 Qt 源码各模块的 `LICENSES/` 目录补齐对应声明并核对 LGPLv3 义务。仓库源码本身不包含 Qt 源码。

### 开发 / 测试 / 打包工具（不链接进应用运行时逻辑）

| 工具 | 版本 | 许可证 | 说明 |
|---|---:|---|---|
| pytest / pytest-qt | 9.2.0 / 4.5.0 | MIT / 见上游 | 仅测试使用 |
| PyInstaller | 6.22.3 | GPL-2.0-or-later **with bootloader exception** | 用于生成独立程序；其特殊例外允许分发非 GPL 应用 |
| zstandard | 0.26.0 | BSD-3-Clause | PyInstaller/Nuitka 辅助依赖 |
| Nuitka | 4.5.1 | AGPLv3-or-later（或商业许可） | 可选备选打包器，**0.3.0 发布构建未使用 Nuitka** |
| uv | 0.14.0 | 见上游（MIT/Apache-2.0 双许可） | 仅开发期依赖管理 |

## 2. 本地 OCR 模型与字典

所有模型文件位于 `models/`，SHA-256、字节数与下载来源见 `models/manifest.json`。模型随仓库分发，运行时仅在本机 ONNX Runtime CPU 推理，不会联网。

| 文件 | 上游 / 来源 | 许可与备注 |
|---|---|---|
| `det/ch_PP-OCRv4_det_infer.onnx` | `rapidocr_onnxruntime==1.4.4` wheel；上游 PaddleOCR PP-OCRv4 检测模型 | PaddleOCR 项目 Apache-2.0；RapidOCR Apache-2.0 |
| `cls/ch_ppocr_mobile_v2.0_cls_infer.onnx` | 同上，方向分类模型 | 同上 |
| `rec_zh/ch_PP-OCRv4_rec_infer.onnx`、`ch_dict.txt` | 同上，中文/中英混合识别模型与字典（字典取自社区仓库镜像） | PaddleOCR Apache-2.0 |
| `rec_ja/japan_PP-OCRv3_rec_infer.onnx`、`japan_dict.txt` | `jahu00/PaddleOCR-JP-ONNX`（由 PaddleOCR 日文 PP-OCRv3 识别模型转换的 ONNX） | 原模型来自 PaddleOCR（Apache-2.0）。**转换仓库在下载时未声明许可证文件（GitHub API `license` 为空）**；公开再分发前请核实或替换为自行转换的官方模型。 |
| `rec_en/en_PP-OCRv4_rec_infer.onnx`、`en_dict.txt` | `VrajVyas11/Multilingual_PureJS_Based_OCR`（该仓库声明 ISC），为 PaddleOCR PP-OCRv4 英文识别模型的 ONNX 文件 | 原模型来自 PaddleOCR（Apache-2.0）；ISC 声明来自镜像仓库 |

上游地址：

- PaddleOCR：https://github.com/PaddlePaddle/PaddleOCR （Apache-2.0）
- RapidOCR：https://github.com/RapidAI/RapidOCR （Apache-2.0）
- 日文 ONNX：https://github.com/jahu00/PaddleOCR-JP-ONNX （下载时未声明 License）
- 英文 ONNX 镜像：https://github.com/VrajVyas11/Multilingual_PureJS_Based_OCR （ISC）

上述上游项目的许可正文已随仓库收录于 [THIRD_PARTY_LICENSES/models/](THIRD_PARTY_LICENSES/models/)：`PaddleOCR-LICENSE.txt`（Apache-2.0）、`RapidOCR-LICENSE.txt`（Apache-2.0，含 RapidOCR Authors 版权行）、`Multilingual_PureJS_Based_OCR-LICENSE.txt`（ISC）。其中 `rec_ja` 的转换仓库许可仍未声明，附上 PaddleOCR 的 Apache-2.0 仅为上游来源参考，**不表示转换仓库或 ONNX 文件已由该许可授权**。

## 3. 图标与截图示例

| 资源 | 来源 / 权属 | 说明 |
|---|---|---|
| `resources/icon_original.jpg`、`icon.png`、`icon.ico` | 项目作者 @miaoNNNNNNNN 提供的原创 Logo | 用于应用窗口图标、EXE 图标、安装器图标、快捷方式图标；随项目以 MIT 许可发布 |
| `resources/examples/recommended.jpg`、`not_recommended.jpg` | 项目作者上传的酷狗/QQ 音乐类播放器歌单截图示例，其中包含第三方播放器 UI、专辑封面、商标等 | **仅作为说明软件用法的示例，相关权利归原权利人所有，不属于本项目 MIT 许可范围**；公开发布前请确认有权再分发，或替换为自制/无版权素材 |
| `docs/screenshots/*.png` | 由本项目软件界面离屏渲染；其中 `examples.png` 含上述第三方示例截图 | 界面部分随项目 MIT；其中嵌入的第三方示例图同样仅用于演示 |

项目不捆绑任何字体文件。Windows 下界面/测试使用系统自带的 Microsoft YaHei、Yu Gothic、Segoe UI、Arial 等字体；这些系统字体不随仓库或安装包分发。

## 4. 其他说明

- 本项目与 酷狗音乐等第三方播放器/平台无关联，也未获得其背书；示例截图仅用于说明兼容的列表样式。
- 若你修改或再分发本项目，请保留 [LICENSE](LICENSE) 与本声明，并遵守上述第三方许可证；尤其注意 LGPLv3（PySide6）、模型转换仓库许可状态与示例截图版权。
- 第三方许可证正文汇编见 [THIRD_PARTY_LICENSES/](THIRD_PARTY_LICENSES/README.md)，与本声明配套使用；两者不一致时以许可证正文为准。
