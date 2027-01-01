# 开发与打包指南

## 环境要求

- Windows 10 / 11 x64
- Python 3.12（开发与发布环境：3.12.10 x64）
- 可选：Git、PyInstaller 6.22.3、NSIS 3.13（`makensis.exe` 在 PATH 中）
- 无需 GPU：ONNX Runtime 默认使用 CPUExecutionProvider

测试与界面图像渲染使用 Windows 系统字体：Microsoft YaHei（`msyh.ttc`）、Yu Gothic（`YuGothM.ttc`）、Arial（`arial.ttf`）。项目不随仓库分发字体文件。

## 从源码运行

```powershell
git clone <your-fork-or-repo-url> MusicAligner
Set-Location MusicAligner

py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.lock.txt
pip install -e . --no-deps
```

启动：

```powershell
python -m music_aligner gui
# 或安装后的控制台入口
music-aligner gui
```

`requirements.lock.txt` 是开发机 Python 3.12.10 / Windows x64 上实际验证的精确版本集合；`requirements.in` 列出顶层依赖，`pyproject.toml` 的 `dependencies` 是运行时依赖声明。`requirements.lock.all.txt` 额外包含 pip/setuptools/wheel/uv。

## OCR 模型

模型已放在 `models/`，无需运行时下载：

```text
models/
├── cls/ch_ppocr_mobile_v2.0_cls_infer.onnx
├── det/ch_PP-OCRv4_det_infer.onnx
├── rec_zh/ch_PP-OCRv4_rec_infer.onnx + ch_dict.txt
├── rec_ja/japan_PP-OCRv3_rec_infer.onnx + japan_dict.txt
├── rec_en/en_PP-OCRv4_rec_infer.onnx + en_dict.txt
└── manifest.json   # bytes / sha256 / 来源
```

`src/music_aligner/paths.py` 在开发时读取仓库根的 `models/` 与 `resources/`，冻结后读取 PyInstaller 的 `_MEIPASS`。可通过环境变量 `MUSIC_ALIGNER_MODELS_DIR` 或 `MUSIC_ALIGNER_BUNDLE` 覆盖。模型来源与许可状态见 `THIRD_PARTY_NOTICES.md` 和 `models/README.md`。

## 第三方许可证维护

`THIRD_PARTY_LICENSES/` 收录 `requirements.lock.txt` / `requirements.lock.all.txt` 中全部发行包的许可正文、Qt/PySide6 的 LGPL/GPL/商业许可参考、OCR 模型上游许可、CPython 运行时与 NSIS 许可。升级依赖或打包工具后，请同步更新该目录与 `manifest.json`，并核对 `THIRD_PARTY_NOTICES.md`、模型许可状态与 Release 的 `MusicAligner-0.3.0-third-party-licenses.zip` 附件。说明见 `THIRD_PARTY_LICENSES/README.md`。

## 自检与测试

```powershell
python scripts\verify_env.py     # 依赖导入、ONNX加载、PySide6离屏渲染、三语OCR冒烟
python -m pytest -q              # 35 项测试
```

测试包括：

- `test_core.py`：文本归一化、标题/歌手相似度、版本标记
- `test_library.py`：文件名与音频扩展名解析、旧三位/新四位前缀
- `test_matching.py`：模糊评分、同名不同歌手、Remix/原版、缺失/多余、需复核
- `test_planning.py`：四位编号、两种编号策略、跳过缺失、复制、原位循环改名、冲突、重复哈希
- `test_gui_smoke.py`：PySide6 离屏界面、布局/徽章/按钮阶段/图标/软件简介/无回滚警示等
- `test_pipeline_ocr.py`：**使用合成中日英歌单截图加载真实本地 OCR 模型**的复制与原地改名端到端测试

测试使用 `tests/synthetic.py` 生成合成截图（不需要真实账号或网络）。

## 使用 PyInstaller 打包

```powershell
python -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller packaging\music_aligner.spec
```

- 入口：`packaging/launcher.py`
- `packaging/music_aligner.spec` 自动带入 `models/`、`resources/`、`LICENSE`，设置 `resources/icon.ico` 与 `packaging/version_info.txt`（FileVersion/ProductVersion 0.3.0，版权 @miaoNNNNNNNN）
- 输出：`dist\MusicAligner\MusicAligner.exe` 及 `dist\MusicAligner\_internal\...`（onedir 便携版）
- 不使用 Nuitka；`nuitka` 只作为可选开发依赖列在 `requirements.in` / lock 中

## 生成 NSIS 安装包

需 NSIS 3.13 且 `makensis.exe` 在 PATH 中。`packaging/installer.nsi` 使用 `${__FILEDIR__}` 解析仓库根，无需修改绝对路径：

```powershell
makensis packaging\installer.nsi
# 输出 dist\MusicAlignerSetup_0.3.0.exe
```

安装包行为：

- 默认安装到 `%LOCALAPPDATA%\Programs\MusicAligner`，可在安装向导中选择目录
- 创建桌面与开始菜单快捷方式；快捷方式图标与卸载信息 `DisplayIcon` 指向 `$INSTDIR\MusicAligner.ico`（安装器从 `resources/icon.ico` 复制），避免覆盖安装后 Explorer 沿用旧 EXE 路径图标缓存
- 安装结束调用 `shell32::SHChangeNotify` 通知 Windows 刷新图标缓存
- 安装包顶部/欢迎页/卸载程序使用上传 Logo；附带 `LICENSE.txt`
- 卸载会删除 `INSTDIR`（其中包含 `_internal` 模型）和快捷方式、注册表项

## 修改代码时的注意事项

- 默认四个编号宽度：`planning.py` 中 `digits=4`，`models.py` 中 `NumberingMode`（REORDER / CONTINUE）。
- `library.PREFIX_RE` 同时识别四位（新）与三位（旧）前缀；新输出永远为四位。
- 不引入任何运行时联网服务、遥测、云 OCR 或遥测 SDK。
- 不要将真实用户目录/截图/个人路径提交到仓库；示例截图来自项目作者上传的已允许公开示例。
- 版本号同时出现在 `src/music_aligner/__init__.py`、`pyproject.toml`、`packaging/installer.nsi`、`packaging/version_info.txt` 与 NSIS 输出文件名中；发布新版本时统一更新。
