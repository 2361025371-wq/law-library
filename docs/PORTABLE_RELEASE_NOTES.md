# macOS / Linux 通用便携包

发布说明版本：1.0.0。要求 macOS 11+（Intel/Apple Silicon）或 Linux x64/arm64，Python 3.11+（含 SQLite FTS5）。这是 Python 便携包，不是 `.app`、`.deb` 或 `.rpm` 安装包。

同一平台包分为 4 个分卷：

- `law-library-1.0.0-macos-linux-portable.tar.gz.part-01` 至 `part-04`

下载 4 个分卷放到同一目录，运行 `sh ./merge-parts.sh law-library-1.0.0-macos-linux-portable.tar.gz`，再按包内 README 操作。

- 分卷及完整包校验：`law-library-portable-SHA256SUMS.txt`
- 合并脚本：`law-library-merge-parts.sh`
