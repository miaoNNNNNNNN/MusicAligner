# Contributing

感谢你愿意改进 MusicAligner。

1. Fork 本仓库，从 `main` 创建分支。
2. 开发环境与命令见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)。
3. 提交前请运行：

   ```powershell
   python -m pytest -q
   python scripts\verify_env.py
   ```

4. 若修改匹配/编号/文件操作逻辑，请补充对应的自动化测试，尤其覆盖缺失歌曲、重复内容、原编号冲突和两种编号方式。
5. 若修改界面，请保持：完全离线、浅蓝/淡粉主题、左侧 352px 配置栏 + 右侧 stretch 表格 + 底部固定操作条、四种主次按钮对比、需复核黄色徽章与选中行淡粉区分。
6. 请勿加入联网、遥测、云 OCR、自动下载模型或绕过用户确认的自动改写；本项目执行后不提供回滚，必须保持计划预览与明确确认。

提交 issue 时请说明 Windows 版本、Python/软件版本、复现步骤与截图（请先打码个人路径或歌单信息）。

作者：[@miaoNNNNNNNN](https://github.com/miaoNNNNNNNN)
