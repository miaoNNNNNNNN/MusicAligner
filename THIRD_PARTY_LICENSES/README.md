# 第三方许可证文本 / Third-Party License Texts

本目录是 **MusicAligner 0.3.0** 随附的第三方许可证文本汇编，与仓库根目录的 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) 配套使用。覆盖范围：

- `requirements.lock.txt` 锁定的全部运行/开发依赖（42 个发行包）以及 `requirements.lock.all.txt` 额外包含的 `pip`、`setuptools`、`wheel`、`uv`，合计 **46 个 PyPI 发行包**；
- OCR 模型相关的上游项目许可：PaddleOCR、RapidOCR、Multilingual_PureJS_Based_OCR；
- PyInstaller 产物中内嵌的 **CPython 3.12.10** 运行时许可；
- 生成安装包所用的 **NSIS 3.13** 许可文本。

> 本汇编**不是法律意见**，也不改变任何上游许可证。若本页摘要与许可证正文不一致，以各目录中的正文为准。本目录不包含 MusicAligner 自身源代码（采用 MIT，见根目录 [LICENSE](../LICENSE)），也不包含 `resources/examples/` 与 `docs/screenshots/examples.png` 里的第三方播放器界面/专辑封面（**不属于 MIT 许可范围**，见 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) 第 3 节）。

## 目录结构

```text
THIRD_PARTY_LICENSES/
├── README.md                 本说明
├── manifest.json             机器可读清单：包名、版本、许可证、上游、目录、文件列表
├── packages/                 46 个 Python 发行包，每个发行包一个 <Name>-<Version>/ 目录
│   ├── PySide6-6.12.1/       LGPL / GPL / 商业许可参考 + Qt-LICENSE-NOTICE.md
│   ├── numpy-2.6.0/          含其捆绑组件的嵌套许可文本
│   ├── pip-26.3.1/           含 src/pip/_vendor/ 下各 vendored 组件许可
│   └── ...
├── models/                   OCR 模型上游许可（3 份许可正文 + 说明）
├── runtime/                  CPython 3.12.10 运行时许可
└── tools/                    NSIS 3.13 安装器工具许可
```

## 文件从哪里来

- **大多数发行包**：直接从项目虚拟环境中与 lock 文件版本一致的已安装 wheel 元数据提取——`.dist-info/licenses/` 下的全部文件（保留嵌套目录，例如 `numpy`、`pip` 的 vendored 组件与 `PyWavelets` 的 `licenses_bundled/`），以及 `.dist-info/` 顶层的 `LICENSE*`、`COPYING*`、`NOTICE*`、`AUTHORS*`（如 `opencv-python` 的 `LICENSE-3RD-PARTY.txt`、`Shapely` 的 `LICENSE_GEOS`/`LICENSE_win32`、`Pygments` 的 `AUTHORS`、`altgraph` 的 `LICENSE`）。文件内容未作改动。
- **`onnxruntime`**：wheel 未在 `.dist-info` 放置许可，取自包根目录的 `onnxruntime/LICENSE`（MIT）与 `onnxruntime/ThirdPartyNotices.txt`。
- **`rapidocr-onnxruntime`**：wheel 内没有任何许可文件；使用上游仓库 [RapidAI/RapidOCR](https://github.com/RapidAI/RapidOCR) 的 `LICENSE`（Apache-2.0，含 RapidOCR Authors 版权行）。
- **`PySide6*` 与 `shiboken6` 六个包**：wheel 的 `.dist-info/licenses/` 只带 `LicenseRef-Qt-Commercial.txt`。本汇编另行加入 SPDX 标准正文 `LGPL-3.0-only.txt`、`GPL-2.0-only.txt`、`GPL-3.0-only.txt`，并保留 wheel 自带的商业许可参考文件；每个目录另有 `Qt-LICENSE-NOTICE.md` 说明。
- **OCR 模型许可**：取自各上游仓库的 `LICENSE` 原文。
- **Python / NSIS**：分别取自发布构建所用 CPython 3.12.10 安装自带的 `LICENSE.txt` 与 NSIS 3.13 自带的 `COPYING`。
- 外部获取文件的精确 URL 记录在 [manifest.json](manifest.json) 的 `license_text_sources` 字段中。SPDX 标准正文来自 <https://github.com/spdx/license-list-data>。

## PySide6 / Qt（重点）

涉及 6 个发行包：`PySide6` 6.12.1、`PySide6_Addons` 6.12.1、`PySide6_Essentials` 6.12.1、`PySide6_Pdf` 6.12.1.140、`PySide6_WebEngine` 6.12.1.140、`shiboken6` 6.12.1。

- 元数据许可表达式为 **`LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`**。Qt for Python 与 Qt 库的版权归 The Qt Company Ltd. 及其他 Qt 贡献者所有；Qt 同时提供商业许可。
- 每个 PySide6/shiboken6 目录均包含：`LGPL-3.0-only.txt`、`GPL-2.0-only.txt`、`GPL-3.0-only.txt`（三份完整正文）、`LicenseRef-Qt-Commercial.txt`（wheel 自带，仅为商业许可的参考说明，**不代表本项目购买了商业许可**）以及 `Qt-LICENSE-NOTICE.md`。
- MusicAligner 0.3.0 的二进制产物以 **LGPL-3.0-only** 选项分发其所含 Qt 库：未修改 Qt/PySide6 库；PyInstaller onedir 产物把 Qt 动态库作为独立文件放在 `_internal/PySide6/`（如 `Qt6Core.dll`、`Qt6Gui.dll`、`Qt6Pdf.dll` 等），没有静态链接进 `MusicAligner.exe`，用户可以用自行编译或兼容版本的 Qt DLL 替换。
- Qt/PySide6 对应源码可从官方仓库获取：<https://code.qt.io/cgit/pyside/pyside-setup.git/>（PySide6/shiboken6）与 <https://code.qt.io/cgit/qt/>（Qt 各模块）；源码归档与构建脚本也可在 Qt 官方发布渠道获得。
- **仍需你复核的事项**：PySide6 wheel 并未随附 Qt 库内部所嵌入第三方组件（例如 Qt 源码树 `qtbase/LICENSES/` 等列出的组件）的完整声明；本汇编未擅自生成该清单。若正式商用或严格再分发，请按实际用到的 Qt 模块，从 Qt 源码树各模块的 `LICENSES/` 目录（例如 <https://code.qt.io/cgit/qt/qtbase.git/tree/LICENSES>）补齐对应声明，并核对 LGPLv3 的告知、源码获取与可替换/重新链接等义务。若选择 GPL 选项，则按 GPL 的相应条款执行。

## 发行包许可一览（46 个）

下表版本与两个 lock 文件一致（Windows x64 / Python 3.12.10 环境验证）。`pytest`、`pytest-qt`、`Nuitka`、`pip`、`setuptools`、`wheel`、`uv` 等仅用于开发、测试或打包流程；PyInstaller 的 bootloader 被用于生成 EXE，其许可（含 bootloader exception）同样收录。摘要仅便于检索，具约束力的是各目录中的许可证正文。

| 发行包 | 版本 | 许可摘要 | 许可证文本 | 上游 |
|---|---:|---|---|---|
| altgraph | 0.17.5 | MIT | [packages/altgraph-0.17.5](packages/altgraph-0.17.5/) | <https://github.com/ronaldoussoren/altgraph> |
| annotated-types | 0.9.0 | MIT | [packages/annotated-types-0.9.0](packages/annotated-types-0.9.0/) | <https://github.com/annotated-types/annotated-types> |
| colorama | 0.4.6 | BSD-3-Clause | [packages/colorama-0.4.6](packages/colorama-0.4.6/) | <https://github.com/tartley/colorama> |
| flatbuffers | 26.12.11 | Apache-2.0 | [packages/flatbuffers-26.12.11](packages/flatbuffers-26.12.11/) | <https://github.com/google/flatbuffers> |
| ImageHash | 5.0.3 | BSD-2-Clause | [packages/ImageHash-5.0.3](packages/ImageHash-5.0.3/) | <https://github.com/JohannesBuchner/imagehash> |
| iniconfig | 2.3.1 | MIT | [packages/iniconfig-2.3.1](packages/iniconfig-2.3.1/) | <https://github.com/pytest-dev/iniconfig> |
| Nuitka | 4.5.1 | AGPL-3.0-or-later（或商业许可） | [packages/Nuitka-4.5.1](packages/Nuitka-4.5.1/) | <https://github.com/Nuitka/Nuitka> |
| numpy | 2.6.0 | BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0 | [packages/numpy-2.6.0](packages/numpy-2.6.0/) | <https://numpy.org> |
| onnxruntime | 1.32.0 | MIT（另含 ThirdPartyNotices.txt） | [packages/onnxruntime-1.32.0](packages/onnxruntime-1.32.0/) | <https://github.com/microsoft/onnxruntime> |
| opencv-python | 5.1.0.95 | Apache-2.0（另含 LICENSE-3RD-PARTY.txt） | [packages/opencv-python-5.1.0.95](packages/opencv-python-5.1.0.95/) | <https://github.com/opencv/opencv-python> |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | [packages/packaging-26.4](packages/packaging-26.4/) | <https://github.com/pypa/packaging> |
| pefile | 2024.8.26 | MIT | [packages/pefile-2024.8.26](packages/pefile-2024.8.26/) | <https://github.com/erocarrera/pefile> |
| pillow | 13.0.0 | MIT-CMU | [packages/pillow-13.0.0](packages/pillow-13.0.0/) | <https://python-pillow.org> |
| pip | 26.3.1 | MIT（含 vendored 组件许可文本） | [packages/pip-26.3.1](packages/pip-26.3.1/) | <https://pip.pypa.io/> |
| pluggy | 1.7.0 | MIT | [packages/pluggy-1.7.0](packages/pluggy-1.7.0/) | <https://github.com/pytest-dev/pluggy> |
| protobuf | 7.37.1 | BSD-3-Clause | [packages/protobuf-7.37.1](packages/protobuf-7.37.1/) | <https://github.com/protocolbuffers/protobuf> |
| pyclipper | 1.4.0 | MIT | [packages/pyclipper-1.4.0](packages/pyclipper-1.4.0/) | <https://github.com/fonttools/pyclipper> |
| pydantic | 2.14.4 | MIT | [packages/pydantic-2.14.4](packages/pydantic-2.14.4/) | <https://github.com/pydantic/pydantic> |
| pydantic_core | 2.50.5 | MIT | [packages/pydantic_core-2.50.5](packages/pydantic_core-2.50.5/) | <https://github.com/pydantic/pydantic-core> |
| Pygments | 2.21.1 | BSD-2-Clause | [packages/Pygments-2.21.1](packages/Pygments-2.21.1/) | <https://pygments.org> |
| pyinstaller | 6.22.3 | GPL-2.0-or-later WITH PyInstaller bootloader exception | [packages/pyinstaller-6.22.3](packages/pyinstaller-6.22.3/) | <https://pyinstaller.org> |
| pyinstaller-hooks-contrib | 2026.11 | GPL-2.0-or-later（标准 hooks）+ Apache-2.0（runtime hooks） | [packages/pyinstaller-hooks-contrib-2026.11](packages/pyinstaller-hooks-contrib-2026.11/) | <https://github.com/pyinstaller/pyinstaller-hooks-contrib> |
| PySide6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/PySide6-6.12.1](packages/PySide6-6.12.1/) | <https://pyside.org> |
| PySide6_Addons | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/PySide6_Addons-6.12.1](packages/PySide6_Addons-6.12.1/) | <https://pyside.org> |
| PySide6_Essentials | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/PySide6_Essentials-6.12.1](packages/PySide6_Essentials-6.12.1/) | <https://pyside.org> |
| PySide6_Pdf | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/PySide6_Pdf-6.12.1.140](packages/PySide6_Pdf-6.12.1.140/) | <https://pyside.org> |
| PySide6_WebEngine | 6.12.1.140 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/PySide6_WebEngine-6.12.1.140](packages/PySide6_WebEngine-6.12.1.140/) | <https://pyside.org> |
| pytest | 9.2.0 | MIT | [packages/pytest-9.2.0](packages/pytest-9.2.0/) | <https://docs.pytest.org/en/latest/> |
| pytest-qt | 4.5.0 | MIT | [packages/pytest-qt-4.5.0](packages/pytest-qt-4.5.0/) | <https://github.com/pytest-dev/pytest-qt> |
| PyWavelets | 1.10.0 | MIT AND BSD-3-Clause（含捆绑 numpy/scipy 许可） | [packages/PyWavelets-1.10.0](packages/PyWavelets-1.10.0/) | <https://github.com/PyWavelets/pywt> |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause | [packages/pywin32-ctypes-0.2.3](packages/pywin32-ctypes-0.2.3/) | <https://github.com/enthought/pywin32-ctypes> |
| PyYAML | 6.0.5 | MIT | [packages/PyYAML-6.0.5](packages/PyYAML-6.0.5/) | <https://pyyaml.org> |
| RapidFuzz | 4.0.1 | MIT | [packages/RapidFuzz-4.0.1](packages/RapidFuzz-4.0.1/) | <https://github.com/rapidfuzz/RapidFuzz> |
| rapidocr-onnxruntime | 1.4.4 | Apache-2.0 | [packages/rapidocr-onnxruntime-1.4.4](packages/rapidocr-onnxruntime-1.4.4/) | <https://github.com/RapidAI/RapidOCR> |
| scipy | 1.18.1 | BSD-3-Clause | [packages/scipy-1.18.1](packages/scipy-1.18.1/) | <https://scipy.org> |
| setuptools | 84.2.1 | MIT | [packages/setuptools-84.2.1](packages/setuptools-84.2.1/) | <https://github.com/pypa/setuptools> |
| shapely | 2.2.0 | BSD-3-Clause | [packages/shapely-2.2.0](packages/shapely-2.2.0/) | <https://github.com/shapely/shapely> |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only | [packages/shiboken6-6.12.1](packages/shiboken6-6.12.1/) | <https://pyside.org> |
| six | 1.17.0 | MIT | [packages/six-1.17.0](packages/six-1.17.0/) | <https://github.com/benjaminp/six> |
| tinytag | 2.3.4 | MIT | [packages/tinytag-2.3.4](packages/tinytag-2.3.4/) | <https://github.com/tinytag/tinytag> |
| tqdm | 4.70.2 | MPL-2.0 AND MIT | [packages/tqdm-4.70.2](packages/tqdm-4.70.2/) | <https://github.com/tqdm/tqdm> |
| typing-inspection | 0.4.5 | MIT | [packages/typing-inspection-0.4.5](packages/typing-inspection-0.4.5/) | <https://github.com/pydantic/typing-inspection> |
| typing_extensions | 4.16.0 | PSF-2.0 | [packages/typing_extensions-4.16.0](packages/typing_extensions-4.16.0/) | <https://github.com/python/typing_extensions> |
| uv | 0.14.0 | MIT OR Apache-2.0 | [packages/uv-0.14.0](packages/uv-0.14.0/) | <https://github.com/astral-sh/uv> |
| wheel | 0.48.0 | MIT | [packages/wheel-0.48.0](packages/wheel-0.48.0/) | <https://github.com/pypa/wheel> |
| zstandard | 0.26.0 | BSD-3-Clause | [packages/zstandard-0.26.0](packages/zstandard-0.26.0/) | <https://github.com/indygreg/python-zstandard> |

补充说明：

- `pyinstaller-hooks-contrib` 为混合许可：标准 hooks 为 GPL-2.0-or-later，runtime hooks（`_pyinstaller_hooks_contrib/rthooks`）为 Apache-2.0，详见其 `LICENSE`。
- `PyWavelets` 目录下有 `LICENSE`、`licenses_bundled/LICENSE_numpy.txt`、`licenses_bundled/LICENSE_scipy.txt`。
- `opencv-python` 目录下有 `LICENSE.txt` 与 `LICENSE-3RD-PARTY.txt`；`numpy` 与 `pip` 保留了各自 vendored/捆绑组件的嵌套许可文本；`Shapely` 含 `LICENSE_GEOS`、`LICENSE_win32`。
- `Nuitka`（AGPL-3.0-or-later / 商业许可）只是可选备选打包器，**0.3.0 发布构建未使用 Nuitka**；其许可文本为完整起见仍收录。

## OCR 模型（`models/`）

模型本体位于仓库根目录 `models/`，各文件的 SHA-256 与来源见 [models/manifest.json](../models/manifest.json)，来源与许可摘要见 [models/README.md](../models/README.md)。本目录的 `models/` 收录以下上游许可：

| 文件 | 适用组件 | 许可 |
|---|---|---|
| [PaddleOCR-LICENSE.txt](models/PaddleOCR-LICENSE.txt) | PaddleOCR 项目（检测/中文/日文/英文模型的上游） | Apache-2.0 |
| [RapidOCR-LICENSE.txt](models/RapidOCR-LICENSE.txt) | RapidOCR 项目；`rapidocr_onnxruntime` 及其内置 `det`/`cls`/`rec_zh` 模型 | Apache-2.0（含 RapidOCR Authors 版权行） |
| [Multilingual_PureJS_Based_OCR-LICENSE.txt](models/Multilingual_PureJS_Based_OCR-LICENSE.txt) | `rec_en` 英文识别 ONNX 的社区镜像仓库 | ISC |
| [models/README.md](models/README.md) | 模型许可映射与日文模型特别说明 | — |

> **日文模型 `rec_ja` 的许可状态仍未明确**：`japan_PP-OCRv3_rec_infer.onnx` 与 `japan_dict.txt` 取自 `jahu00/PaddleOCR-JP-ONNX`，该转换仓库没有声明许可证文件；其上游 PaddleOCR 模型为 Apache-2.0。本汇编只附上上游 PaddleOCR 的 Apache-2.0 正文供参考，**不表示转换仓库或 ONNX 文件已由该许可授权**。公开再分发或商用前，请向该仓库作者确认许可，或改为自行从官方 PaddleOCR 模型转换，并同步更新 `models/manifest.json` 与本汇编。

## Python 运行时与构建工具

- **CPython 3.12.10**：`runtime/Python-3.12.10-LICENSE.txt` 为 PSF License Agreement 及软件历史（含标准库中第三方组件的许可说明）。PyInstaller 生成的安装包/便携版内嵌了该 Python 运行时与标准库。
- **Microsoft Visual C++ 运行库**：发布产物内同时带有 `msvcp140.dll`、`vcruntime140.dll`、`vcruntime140_1.dll` 等 DLL（由 PySide6 / numpy / Shapely 等 wheel 及 Python 安装带入，位于 `_internal/` 及其子目录）。它们适用 Microsoft 的 Visual C++ Redistributable 许可条款（参见 <https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist>）；本汇编未收录 Microsoft 的许可文本。
- **PyInstaller 6.22.3**：`packages/pyinstaller-6.22.3/COPYING.txt`，GPL-2.0-or-later **with bootloader exception**；bootloader 被嵌入生成的 EXE，该例外允许分发非 GPL 应用。`pyinstaller-hooks-contrib` 的混合许可见上。
- **NSIS 3.13**：`tools/NSIS-3.13-COPYING.txt` 为 NSIS 安装器工具自带 `COPYING`（主要为 zlib/libpng，另含 bzip2 与 LZMA 的 Common Public License 1.0）。`MusicAlignerSetup_0.3.0.exe` 由 NSIS 3.13 生成。

## 不在本目录范围内

- MusicAligner 自身源代码与原创图标：MIT License（[LICENSE](../LICENSE)）。
- `resources/examples/*.jpg`、`docs/screenshots/examples.png`：第三方播放器界面、专辑封面与商标，权利归原权利人所有，**不在 MIT 许可内**，本汇编也不包含其授权。
- 系统字体（Microsoft YaHei、Yu Gothic、Segoe UI 等）：不随仓库/安装包分发，不在本汇编内。
- Qt 库内部第三方组件的完整声明：见上一节“仍需你复核的事项”。

## 机器可读清单

[manifest.json](manifest.json) 列出每个发行包的 `name`、`version`、`license`、`upstream`、`directory` 与 `files`，以及 `runtime_components`、`tools` 和 `license_text_sources`，可用于自动核对。当前目录含：

- `packages/`：46 个目录、118 个文件；
- `models/`：4 个文件；`runtime/`：2 个文件；`tools/`：2 个文件；
- 本 `README.md` 与 `manifest.json`。

Release 附件 `MusicAligner-0.3.0-third-party-licenses.zip` 与本目录内容一致（另含更新后的 `THIRD_PARTY_NOTICES.md` 与 `LICENSE`）。若发现遗漏或上游更新了许可，请在仓库提交 issue 或 PR。
