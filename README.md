<div align="center">
  <img src="resources/icon.png" width="180" alt="MusicAligner icon">
  <h1>MusicAligner</h1>
  <p><strong>本地离线的歌单截图识别与音乐文件编号工具 · Windows x64</strong></p>
  <p>Version 0.3.0 · MIT License · Author <a href="https://github.com/miaoNNNNNNNN">@miaoNNNNNNNN</a></p>
</div>

> **完全本地运行、不联网**：OCR 模型随安装包分发，不上传截图、音频或文件路径，不需要账号，断网可用。
>
> **执行后不提供回滚 / 撤销**：请先仔细查看确认页面中的完整文件清单。

![主界面：匹配结果](docs/screenshots/main_results.png)

## 功能特性

- **多张参考截图**：按歌单顺序上传手动裁切后的截图，支持缩略图列表、上移、下移、移除。
- **通用版面识别**：不依赖播放器模板；通过标题文字行投影、稳定行距与封面列结构定位每一行歌曲，可从前后行距补齐颜色异常而漏检的标题行。
- **本地三语 OCR**：RapidOCR + ONNX Runtime；中文 PP-OCRv4、日文 PP-OCRv3、英文 PP-OCRv4 识别模型共用检测模型；每行保留多模型候选参与匹配。
- **多语种模糊匹配**：Unicode 归一化、括号翻译别名、RapidFuzz 相似度、歌手辅助分、Remix / Live / English ver. 等版本标记惩罚；低置信度进入“需复核”。
- **全局唯一匹配**：带未匹配虚拟节点的 SciPy 匈牙利算法，一行最多对应一个文件，一个文件最多使用一次；缺失歌曲与本地多余文件会明确列出。
- **人工复核**：结果表彩色状态徽章；可对选中行“改选所选行匹配...”、“跳过所选行”或“恢复自动匹配结果”；被跳过的行不占编号。
- **四位数编号 `0001`–`9999`**：
  - **忽略原编号，按图片顺序重新编号**：丢弃旧编号，按上传截图顺序从 `0001` 开始；
  - **续接现有编号**：自动从相关目录现有最大编号 + 1 开始（复制模式取目标目录，原位改名取音乐目录）；兼容读取旧版三位编号。
- **两种输出方式**：
  - **复制为新的带编号文件**：原始文件保持不变，新编号副本写在目标目录，SHA-256 校验，不覆盖同名目标，并提示与已有文件内容相同的重复项；
  - **直接覆盖原始文件**：在原目录把旧文件名替换为编号名，不改写音频字节；冲突或编号循环用临时名称中转并校验哈希。
- **完整预检**：源文件缺失、目标重名、非计划文件占用、编号溢出（>9999）等在执行前阻止。
- **PySide6 桌面界面**：淡蓝 + 淡粉主题、左侧紧凑配置栏、右侧自适应匹配表、底部固定状态与阶段主按钮。

更多界面截图：[空状态](docs/screenshots/main_empty.png) · [软件简介](docs/screenshots/software_intro.png) · [二次确认警示](docs/screenshots/confirm_no_rollback.png) · [截图示例](docs/screenshots/examples.png)

## 下载与安装

请前往本仓库的 **Releases** 页面下载 v0.3.0 附件：

| 附件 | 说明 |
|---|---|
| `MusicAlignerSetup_0.3.0.exe` | Windows x64 安装包：创建桌面/开始菜单快捷方式，可选安装目录（默认当前用户的 `%LOCALAPPDATA%\Programs\MusicAligner`） |
| `MusicAligner-0.3.0-windows-x64-portable.zip` | 免安装便携版，解压后运行 `MusicAligner.exe` |
| `MusicAligner-0.3.0-third-party-licenses.zip` | 第三方许可证正文汇编：46 个发行包、Qt/PySide6 的 LGPL/GPL 全文、OCR 模型上游许可、CPython 运行时与 NSIS |
| `THIRD_PARTY_NOTICES.md` | 第三方组件、模型、素材的来源与许可摘要 |
| `LICENSE` / `PRIVACY.md` | 项目 MIT 许可 / 离线与隐私说明 |
| `RELEASE_NOTES_v0.3.0.md` | 版本发布说明 |
| `SHA256SUMS.txt` | 附件校验和 |

安装后桌面/开始菜单快捷方式显示上传的粉蓝图标，主窗口标题为 `MusicAligner0.3.0`。

## 使用方法

1. **① 参考截图**：点击“+ 添加截图”，选择按歌单顺序手动裁切后的截图；可用“上移 / 下移 / 移除”调整。
2. **② 本地音乐目录**：选择要整理的音乐目录。只扫描该目录的直接子文件，不进入子文件夹。
3. **③ 开始识别并匹配**：本地 OCR 识别并与文件名匹配；低置信度项目标为“需复核”。
4. **④ 匹配结果**：双击或点击“改选所选行匹配...”手动校正；也可跳过某行或恢复自动结果。
5. **⑤ 输出设置**：选择输出方式（复制 / 原位改名）、复制目标目录（复制模式）、编号方式（忽略原编号重排 / 续接现有编号）。
6. **⑥ 生成计划预览并执行...**：查看完整计划 → 确认执行。执行后不提供回滚，请核对目录和清单。

### 截图准备

- 先把播放器皮肤切回**默认纯色背景**（默认浅色或深色均可），避免自定义人物、渐变、透明或动态背景。
- 只保留中间的**歌曲列表**：裁掉顶部状态栏、标题栏、搜索框、分类标签，以及底部播放控制条、迷你播放器、悬浮按钮和广告。
- 保证第一首和最后一首歌曲完整可见；关闭歌词、消息通知等遮挡。
- 多张截图按歌单顺序上传，尽量保持相同的窗口宽度、缩放比例和皮肤。
- 主界面【查看截图示例】提供推荐 / 不推荐示例；【操作说明】→【软件简介】介绍全部功能与隐私说明。

### 编号方式示例

假设本地目录已有旧编号 `001`–`295`，上传图片顺序为 `[新歌A, 新歌B, 新歌C]`：

| 编号方式 | 新歌A | 新歌B | 新歌C | 适用场景 |
|---|---:|---:|---:|---|
| 忽略原编号按图片顺序重新编号（`reorder`） | 0001 | 0002 | 0003 | 按新参考图彻底重排整个目录 |
| 续接现有编号（`continue`） | 0296 | 0297 | 0298 | 保留现有编号，把新歌追加到末尾 |

缺失行 / 人工跳过的行不占用编号，现有匹配项连续编号。续接模式下目录最大编号已到 `9999` 时会阻止并提示；若原位改名目录中原有的已编号文件也被选中改名，它们同样会被分配新号，因此“续接现有编号”通常用于把另一批歌曲复制进已有编号的曲库。

> 编号、复制/改名操作不会修改音频内容，也不会重新编码。请始终保留自己的原始音乐备份。

## 命令行

```powershell
# 只识别/匹配/预览，不修改文件
music-aligner analyze "example:\example\list1.png" "example:\example\list2.png" --folder "example:\example" --json analysis.json

# 忽略旧编号，按图片顺序从 0001 重新编号（原位改名）
music-aligner run "example:\example\list.png" --folder "example:\example" --mode inplace --numbering reorder --start 1 --yes

# 续接现有最大编号（目标目录已有 0295 则从 0296 开始），复制到目标目录
music-aligner run "example:\example\list.png" --folder "example:\example" --mode copy --target "example:\example\out" --numbering continue --yes

# 本地依赖 / 模型 / OCR / GUI 自检
music-aligner diagnose --gui --out "%TEMP%\MusicAligner-diagnose.txt"
```

## 从源码运行

环境：Windows 10/11 x64、Python 3.12（开发环境为 3.12.10）。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.lock.txt
pip install -e . --no-deps
python scripts\verify_env.py
python -m music_aligner gui
```

`models/` 中的 ONNX 模型与字典已随仓库提供，运行时无需下载。详见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。

## 打包发布

要求：PyInstaller 6.x、NSIS 3.x（`makensis` 在 PATH 中）、Windows x64。

```powershell
python -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller packaging\music_aligner.spec
makensis packaging\installer.nsi
```

产物：`dist\MusicAligner\MusicAligner.exe`（onedir 独立程序）和 `dist\MusicAlignerSetup_0.3.0.exe`。安装器会安装独立快捷方式图标 `MusicAligner.ico`、`LICENSE.txt`。详见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。

## 测试

```powershell
python -m pytest -q
```

仓库自带 35 项测试：核心算法/文件名解析/四位编号与两种编号策略/复制与原地改名/冲突与重复哈希，以及使用合成中日英歌单截图加载真实本地模型的端到端测试和 PySide6 offscreen GUI 测试。测试需要 Windows 自带字体 Microsoft YaHei（`msyh.ttc`）、Yu Gothic（`YuGothM.ttc`）与 Arial。

## 项目结构

```text
src/music_aligner/     核心代码 + PySide6 GUI
models/                本地 OCR 模型与字典（det / cls / zh / ja / en）
resources/             icon.ico / icon.png 与截图示例 resources/examples
tests/                 35 项自动化测试 + 合成截图生成器
scripts/verify_env.py  离线环境与三语 OCR 自检
packaging/             PyInstaller spec、NSIS 安装脚本、版本资源
docs/                  界面截图、开发与发布文档
THIRD_PARTY_LICENSES/  第三方许可证正文汇编与机器可读清单
```

## 许可证与声明

- 项目软件源代码采用 **MIT License**，Copyright (c) 2027 @miaoNNNNNNNN — 见 [LICENSE](LICENSE)。
- 第三方依赖、OCR 模型来源与资源的许可/权属说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- 第三方许可证正文汇编见 [THIRD_PARTY_LICENSES/README.md](THIRD_PARTY_LICENSES/README.md)：覆盖 `requirements.lock.txt` / `requirements.lock.all.txt` 的 46 个发行包、Qt/PySide6 的 LGPL-3.0 / GPL-2.0 / GPL-3.0 全文与商业许可参考、OCR 模型上游许可、CPython 3.12.10 运行时与 NSIS 3.13；对应 Release 附件 `MusicAligner-0.3.0-third-party-licenses.zip`。
- 本地离线与隐私说明见 [PRIVACY.md](PRIVACY.md)；版本记录见 [CHANGELOG.md](CHANGELOG.md)。

> `resources/examples/` 中的截图示例包含第三方音乐播放器界面与专辑封面，仅用于演示软件功能，其版权归原权利人所有，不在本项目的 MIT 许可范围内。公开发布前请确认你有权再分发这些示例，或替换为自制示例。

## 作者

**@miaoNNNNNNNN**
