# macOS / Linux 便携包

发布说明版本：1.0.0。要求 Python 3.11+（含 SQLite FTS5）；这是 Python 便携包，不是 `.app`、`.deb` 或 `.rpm` 安装包。

- `law-library-1.0.0-macos-portable.tar.gz`（macOS 11+）
- `law-library-1.0.0-linux-portable.tar.gz`（常见 Linux x64/arm64）
- 校验值：`law-library-portable-SHA256SUMS.txt`

使用：`tar -xzf <包名>` → `cd law-library`（解压目录名以实际为准）→ `sh ./generate-mcp-config.sh` → `sh ./start-web.sh` → 浏览器打开 `http://127.0.0.1:8877`。前台按 Ctrl+C 停止；后台用 `sh ./start-web.sh --background` 与 `sh ./stop-web.sh`。MCP 接入使用生成的 `mcp-config.json`。详细声明见包内 `legal/`。
