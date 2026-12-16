# 功能回归与发布验收测试报告（2.0.3）

测试日期：2026-12-16 · 测试环境：Windows 11 x64（当前主机）、Python 3.13.12（miniconda）、Node.js 22.23.4、NSIS 3.04、PyInstaller 6.20.0

## 1. 测试汇总

| 测试类别 | 命令/位置 | 结果 |
|---|---|---|
| Python 单元测试 | `python -X utf8 -m unittest discover -s tests`（`work/installer/app`） | 73 项全部通过（3.795s） |
| 网页 UI 状态测试 | `node tests/test_ui_state.cjs` | 13 组断言全部通过（含 2.0.3 新增合规断言） |
| 2.0.3 安装包端到端验收 | 真实静默安装至 `D:\wb-qa\法律法规库 验收 & 空格`，见 `docs/安装包验收报告.json` | 41 项检查全部通过 |
| 构建产物校验 | payload 条目 32,417（其中 `legal/` 22 个文件）；数据库 SHA-256 一致 | 通过 |
| 法律声明一致性 | README/NOTICE/TERMS/PRIVACY/DATA_SOURCES/SECURITY/THIRD_PARTY_LICENSES 与应用内提示逐项核对 | 通过（人工对照） |

## 2. 端到端安装验收（41 项全部通过）

摘要：
- 静默安装（`/S /TESTMODE`，安装路径含中文、空格和 `&`）退出码 0；版本标记与 MCP `serverInfo.version` 均为 2.0.3。
- 安装后 `mcp-config.json` 的 command 指向本次安装目录的 `law-mcp.exe`，args 为 `--transport stdio --data-dir data --source-root sources`（相对路径）；HTTP `/api/mcp-config` 一致。
- 安装数据库 SHA-256 与脱敏快照一致（`cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f`）；`sources=32383`、`versions=32343`、`units=1412062`；metadata `data_version` 含 anonymized。
- 对 32,383 份来源文件逐一计算 SHA-256，与数据库记录一致；未随包出现映射表文件。
- 已知原始姓名在安装后的指导案例库中未检出；指导案例搜索正常。
- MCP 6 个工具均可调用：`search_laws`、`get_law`、`get_article`、`list_versions`、`compare_versions`、`get_catalog`。
- MCP 新字段验证：指导案例结果 `desensitized=True`、`compliance_info.desensitized=True`、含 `data_snapshot_date` 与 `legal_notice`；普通法规结果 `desensitized=False`，无误标。
- MCP 初始化无需 PATH 中存在 Python/Node（`PATH` 仅保留 `System32`）。
- 桌面启动器启动服务成功；端口占用时自动改用可用端口；`/api/health`、页面标题/品牌、首页合规声明、关于/法律链接、`/api/about`（版本 2.0.3、`official=false`、快照日期 2026-12-13）、`/api/legal`（terms/third_party 可读；未知/路径穿越 id 返回 404）、`/api/mcp-config`、原始来源文件下载均验证通过。
- 安装目录 `legal/` 包含声明文件与 `THIRD_PARTY_LICENSES/` 许可文本（共 22 个 `legal/` 条目）。
- 停止服务后无残留监听；静默卸载返回 0，删除可执行文件、数据库与 `legal/` 声明；卸载保留用户后来新增的 `sources/用户新增的验收文件.txt`。

详细检查清单见 `docs/安装包验收报告.json`。

## 3. 回归测试对照表

| 验收要求 | 测试方式 | 结果 |
|---|---|---|
| 软件启动 | 安装后 `law-library.exe --no-open` 启动本地服务并访问 `/api/health` | 通过 |
| 法律法规检索 | MCP `search_laws` 查询“民法55”“民法典1260条”“公司法55”等 | 通过 |
| 全文检索 | 同上数据库与 FTS 检索路径（索引计数与查询结果） | 通过 |
| 条文查询 | `get_article` 读取民法典第 55 条及第 1260 条 | 通过 |
| 版本对照 | `list_versions` 与 `compare_versions` 调用成功 | 通过 |
| 指导案例查询 | 540 件总数、指导案例搜索、脱敏标识与 `desensitized` 字段一致 | 通过 |
| 来源文件查看 | `/api/source` 下载成功；页面来源文件入口按是否脱敏显示提示 | 通过（HTTP 与 JS 状态测试） |
| MCP 接口 | 6 工具调用、stdio 无 Python 环境、HTTP 配置与字段验证 | 通过 |
| 数据库读取 | SQLite 只读连接拒绝写入（单元测试）；SHA-256 与计数核对 | 通过 |
| 离线运行 | 代码审查：无外联、无遥测、无自动更新；测试期间不依赖外网 | 通过（代码审查 + 运行验证） |
| 个人信息扫描 | DB 正文/标题/元数据/原始字节、540 DOCX 文本与元数据、Git 历史、发布附件扫描 | 通过（含已披露剩余风险） |
| 第三方许可 | 检查安装后 `legal/THIRD_PARTY_LICENSES` 文件存在与数量（14 份） | 通过；VC++/Unicode/图标授权待确认 |
| 安装与卸载 | 真实静默安装、启动、停服、卸载、保留用户文件 | 通过 |
| 法律声明 | 页面、about/legal 接口、安装目录 `legal/`、README/NOTICE 等交叉核对 | 通过 |
| 发布文件 | 检查 payload 条目：无 mapping/WAL/exe/log/未脱敏数据，无绝对开发机路径 | 通过 |
| SHA-256 校验 | 安装包校验值生成并复核；安装后数据库哈希一致 | 通过 |

## 4. 未测试或受限项目（如实标注）

| 项目 | 状态 | 原因 |
|---|---|---|
| 真实图形桌面点击与浏览器渲染截图回归 | 未测试 | 本次以 HTTP 内容断言与 Node UI 状态断言验证，未进行可见窗口人工操作与截图对比 |
| 2.0.2 覆盖升级至 2.0.3 的实机升级路径 | 未测试 | 本机未安装 2.0.2；版本号/安装目录/卸载键保持一致，建议发布前补测 |
| 代码签名与 SmartScreen 行为 | 未测试（无签名） | 无代码签名证书，已在安装程序与文档中提示核对 SHA-256 |
| 人工逐案法律文本校对与 11 个短词条人工判定 | 未测试 | 超出自动化范围，列为待人工复核事项 |
| 远程 HTTPS Streamable HTTP 部署实测 | 未测试 | 本次未部署公网/反向代理环境；相关代码路径沿用既有单元测试覆盖，生产部署前应按 SECURITY.md 复核 |
| macOS/Linux 运行 | 未适用 | 发行目标为 Windows x64 |

## 5. 构建与产物校验

- 构建：`build_release.py --source <脱敏暂存目录> --legal-dir <仓库根> --nsis ... --python-license ...`
- 安装包：`法律法规库-2.0.3-Windows-x64-安装包.exe`，大小 1,609,269,460 字节
- SHA-256：`b4ec1ea291cd95f997b86cd697e7099bb8476d95dd87cff957833a4293ea7995`
- 安装负载 ZIP 条目 32,417（含 `legal/` 22 个），未压缩 3,379,002,126 字节；数据库 SHA-256 与 2.0.2 相同（数据未变）。
- 本次构建在 C 盘空间紧张的条件下完成（payload 临时置于 D 盘、输出经 D 盘中转），未改动安装逻辑。

最后更新：2026-12-16
