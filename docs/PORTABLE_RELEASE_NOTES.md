# macOS / Linux 便携包

发布说明版本：1.0.0。要求 Python 3.11+（含 SQLite FTS5）；这是 Python 便携包，不是 `.app`、`.deb` 或 `.rpm` 安装包。

每个平台包分为 4 个分卷上传：

- macOS：`law-library-1.0.0-macos-portable.tar.gz.part-01` 至 `part-04`
- Linux：`law-library-1.0.0-linux-portable.tar.gz.part-01` 至 `part-04`

下载同一平台的 4 个分卷放到同一目录，运行 `sh ./merge-parts.sh <完整包名.tar.gz>`，再按包内 README 操作。

- 分卷校验：`law-library-portable-SHA256SUMS.txt`
- 合并脚本：`law-library-merge-parts.sh`
- 简要说明：`law-library-portable-readme.txt`
