法律法规库 macOS / Linux 通用便携版（发布说明版本 1.0.0）

要求：macOS 11+（Intel/Apple Silicon）或 Linux x64/arm64，Python 3.11+（含 SQLite FTS5）。这是 Python 便携包，不是 .app、.deb 或 .rpm 安装包。

1. 下载 4 个分卷（part-01 至 part-04）放到同一目录，运行：
   sh ./merge-parts.sh law-library-1.0.0-macos-linux-portable.tar.gz
2. 解压合并后的包并进入目录。
3. sh ./generate-mcp-config.sh
4. sh ./start-web.sh
5. 浏览器打开 http://127.0.0.1:8877
6. 前台运行按 Ctrl+C 停止；后台运行用 sh ./start-web.sh --background 与 sh ./stop-web.sh。
7. AI 客户端接入：把生成的 mcp-config.json 合并到客户端配置；命令为 python3，参数为包内 mcp_server.py 和数据目录。

数据为本地离线快照，仅供辅助检索与学习参考；法律适用请以有权机关正式公布的现行有效文本为准。详细声明见 legal 目录。
