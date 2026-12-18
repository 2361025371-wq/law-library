# 法律法规库 Release Notes

> 当前发行标签：**v2.0.3**。历史文档中的 **1.0.0** 为对外说明版本，用户按下表选择本机系统即可。

发布日期：2026-12-16（说明版本 1.0.0；发布标签仍为 `v2.0.3`）
目标平台：Windows x64、Linux x64、macOS ARM64 / Intel x64
跨平台完整包上架日期：2026-12-18
数据快照：32,383 份来源文件、32,343 个文本版本、1,412,062 个正文单元；数据清单记录日期 2026-12-13

## 按系统下载

**每个包均独立包含程序、Python 运行时、数据库和来源文件。只下载自己系统的一个包即可，无需下载另外的系统或拼接分卷。**

| 你的电脑 | 只下载对应的一个完整包 | 使用方法 |
|---|---|---|
| Windows 10 / 11，64 位 | [下载（1.61 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-windows-x64-installer.exe) | 双击安装 |
| Linux x64，glibc 2.35+ | [下载（1.57 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-linux-x64.tar.gz) | 解压后运行 `./law-library` |
| macOS，苹果芯片 | [下载（1.56 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-arm64.tar.gz) | 解压后双击 `Start.command` |
| macOS，Intel 芯片 | [下载（1.56 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-x64.tar.gz) | 解压后双击 `Start.command` |

macOS 包在 macOS 15 验收，未做 Apple Developer ID 签名或公证；旧系统尚未验证。Linux 适用于 x86_64、glibc 2.35+（如 Ubuntu 22.04+）。建议预留至少 6 GiB 空间。校验值和验收报告见下方附件，普通用户无需下载源码。

Windows 是双击安装的 `.exe`；Linux / Mac 是解压后使用的 `.tar.gz` 完整便携包。[查看各系统下载、启动和 MCP 接入步骤](https://github.com/Chan-law/law-library/blob/main/docs/下载与使用.md)。

## 使用声明

本项目为个人独立开发的非官方法律法规检索工具，主要用于法律学习、学术研究及法规查询，不构成正式法律意见。

本版本采用离线法律数据快照，不保证资料的完整性、准确性及实时有效性，法律适用应以有权机关正式公布的现行有效文本为准。

部分指导案例已经脱敏处理，相关资料并非未经修改的官方原文，且不保证完全消除个人信息识别风险。

接入第三方人工智能服务时，请注意数据传输、个人信息保护及AI生成内容的准确性风险。

详细权利说明及免责声明参见项目 README.md 和 NOTICE.md。

## Windows 版本的历史更新内容（2026-12-16）

### 法律声明与文档
- 重写 `README.md` 与 `NOTICE.md`，新增 `DATA_SOURCES.md`、`TERMS_OF_USE.md`、`PRIVACY.md`、`SECURITY.md`、`THIRD_PARTY_LICENSES.md`、`THIRD_PARTY_LICENSES/`、`COMPLIANCE_REVIEW.md`、`CHANGELOG.md` 及测试/发布文档。
- 安装包内置 `legal/` 目录，涵盖完整声明、第三方许可与数据来源记录；开始菜单新增“法律声明与第三方许可”快捷方式。

### 界面提示（保持原有风格与功能）
- 首页底部：非官方法律法规检索工具｜本地离线数据｜法律适用请以官方现行有效文本为准。
- 新增“关于本工具”：版本、非官方性质、数据快照日期、开发者入口、声明列表、反馈方式。
- 指导案例卡片/阅读页显示“已脱敏”及“并非未经修改的官方原文”提示；普通法规不显示该标识。
- 来源文件弹窗按脱敏与未脱敏区分标题与提示。
- MCP 接入页新增第三方 AI 数据传输与生成内容准确性提示。

### MCP 与接口
- 六个只读工具保持兼容；结果新增 `compliance_info`（发布机关、发布/版本日期线索、生效日期、效力状态说明、来源、数据快照日期、是否脱敏）、`data_snapshot_date`、`desensitized`、`legal_notice`；未知字段标注“未知或暂缺”。
- 新增 `/api/about` 与白名单式 `/api/legal` 声明文档接口。

### Windows 安装程序
- 欢迎/完成页增加非官方、数据时效、脱敏、未签名与 SHA-256 核对提示。
- 安装包未进行代码签名；请核对下方 SHA-256。

### 数据与兼容性
- 数据内容未变：脱敏 v3 数据库（SHA-256 `cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f`）及 540 件脱敏指导案例；映射对照表不随包分发。
- 原安装目录标识、MCP 配置方式（按实际安装目录生成、相对路径 `data`/`sources`）、原接口路径与工具参数保持兼容。

## 下载与校验

四个完整包分别有同名 `.sha256` 附件，校验方法见[下载与使用指南](https://github.com/Chan-law/law-library/blob/main/docs/下载与使用.md)。下面的固定校验值仅对应 Windows 安装包；Linux / Mac 使用各自的校验文件。

- Windows 安装包：`law-library-windows-x64-installer.exe`
- 大小：1,609,270,865 字节
- SHA-256：`6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4`
- 完整安装约 3.4 GiB，建议磁盘至少空余 6 GiB。
- 已推送至 GitHub main；当前 Release 对外说明版本为 1.0.0，标签仍为 v2.0.3；附件共 12 个：4 个按系统区分的完整包、4 个 SHA-256 文件、3 份原生验收报告和 1 个历史 Windows 源码包。跨平台源码以各包 `BUILD-INFO.json` 所记录的仓库提交为准。

## 声明入口

`README.md` · `NOTICE.md` · `TERMS_OF_USE.md` · `PRIVACY.md` · `DATA_SOURCES.md` · `SECURITY.md` · `THIRD_PARTY_LICENSES.md` · `COMPLIANCE_REVIEW.md` · 安装后 `legal/` 目录与“关于本工具”。

## 2026-12-18 跨平台发行

- Linux、macOS ARM64、macOS Intel 分别在对应系统原生构建并验收，包含 Python 运行时。
- 各平台 75 项单元测试通过；原生程序的 MCP 六工具、中文和空格目录、目录迁移、端口冲突、网页查询及关闭服务验收通过。
- 数据库及 32,383 份索引来源文件逐份核验 SHA-256。沿用现有 Windows 包中的公开脱敏数据。
- 具体源码提交见各包 `BUILD-INFO.json`，各平台报告见 `law-library-<平台>-test-report.json`。
- Windows 安装包及其 SHA-256 保持原样。
