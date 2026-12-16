# 法律法规库（离线法规检索 + 本地 MCP）

Windows 10/11 x64 离线法规检索桌面应用，自带本机只读 MCP 服务，可接入支持 stdio 的 AI 客户端。

- 当前版本：**2.0.2（脱敏版）**
- 发布页：https://github.com/2361025371-wq/law-library/releases/tag/v2.0.2
- 安装包附件名：`law-library-2.0.2-windows-x64-installer.exe`（约 1.61 GB，本地原文件名 `法律法规库-2.0.2-脱敏版-Windows-x64-安装包.exe`；GitHub 附件名不含中文，故用英文名）
- SHA-256：`3b92c6f8340664427ed4aeddb82e707db1264f1666326f3e606c5d69c6a9e548`
- 数据快照：32,383 份入库原件、32,343 个文本版本、1,412,062 个正文单元；其中 540 件指导案例已脱敏

## 功能

- 全文检索、法名/条号定位、版本对照、分类浏览（宪法、法律、行政法规、司法解释、监察法规、地方法规、指导案例）、收藏
- 完全离线运行，默认仅监听 `127.0.0.1`
- MCP 工具（只读）：`search_laws`、`get_law`、`get_article`、`list_versions`、`compare_versions`、`get_catalog`

## 安装与使用

1. 在 Releases 下载安装包，双击安装并选择安装目录（完整安装约 3.3 GiB，建议磁盘至少空余 6 GiB）。
2. 从桌面或开始菜单打开“法律法规库”，程序会在默认浏览器打开本地工作台。
3. 接入 AI 客户端：打开安装目录中的 `mcp-config.json`，或在“MCP 接入 → 本地接入”复制配置，合并到客户端的 MCP 配置中。
4. 移动安装目录后，运行一次 `law-mcp.exe --write-config`，再重新复制配置。
5. 从开始菜单“停止法律法规库”停止网页服务；卸载可用安装目录中的 `Uninstall.exe` 或 Windows“已安装的应用”。

详细说明见 `docs/安装使用说明.txt`。

## MCP 配置示例

安装或启动时按**实际安装目录**自动生成 `mcp-config.json`，不含任何开发机路径。数据目录与原件参数为相对路径：

```json
{
  "mcpServers": {
    "national-laws-local": {
      "command": "<实际安装目录>\\law-mcp.exe",
      "args": ["--transport", "stdio", "--data-dir", "data", "--source-root", "sources"]
    }
  }
}
```

无须安装 Python、Node 或 pip 依赖。

## 脱敏说明

- 540 件指导案例的当事人、机构名称等在正文与来源原件中同步替换为化名。
- 原始姓名与化名的映射对照表（1,321 条）不随安装包或本仓库分发。
- 脱敏只针对指导案例；法律法规正文未改动。
- 已知遗漏核验与残留扫描均通过，但规则与已复核词表不能保证识别所有未知姓名，详见 `docs/安装包验收报告.json`。

## 验收情况（2.0.2 安装包）

- 73 项单元测试通过
- 32 项端到端静默安装验收通过：安装/卸载、MCP 6 个工具、页面文案、相对路径参数、脱敏数据库 SHA-256、32,383 份原件逐一 SHA-256 校验
- 详细结果见 `docs/安装包验收报告.json`

## 仓库结构

```
work/installer/                源码、构建脚本与说明
  app/                         程序代码、网页工作台、测试
  build_release.py             总构建脚本（PyInstaller + payload + NSIS）
  installer.nsi                安装程序脚本
  test_installed.py            安装验收脚本
  构建说明.md                  完整构建步骤与本次改动说明
docs/                          安装使用说明、验收报告、校验值
NOTICE.md                      来源与权利说明
```

大体积数据（SQLite 索引、原件、安装包）不进入 Git 仓库，通过 Releases 分发。

## 构建

参见 `work/installer/构建说明.md`。需要 Windows x64、Python 3.11+、PyInstaller 与 NSIS 3。

## 声明

- 本仓库暂未附开源许可证，默认保留所有权利；如需他人复用代码，请先补充 LICENSE。
- 安装包未做代码签名，首次运行可能出现 Windows SmartScreen 提示。
- 法律数据及权利说明见 `NOTICE.md`。
