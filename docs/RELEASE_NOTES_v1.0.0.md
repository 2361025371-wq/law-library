# 法律法规库 Release Notes

> 对外发布说明版本：**1.0.0**。Windows 安装包内容、SHA-256 校验值及程序内部版本标识均未修改；新增 macOS/Linux 便携包。

发布日期：2026-12-16（说明版本 1.0.0；发布标签仍为 `v2.0.3`）
目标平台：Windows 10/11 x64；macOS 11+；Linux x64/arm64（Python 便携包）
数据快照：32,383 份来源文件、32,343 个文本版本、1,412,062 个正文单元；数据清单记录日期 2026-12-13

## 下载文件

| 系统 | 下载 |
|---|---|
| Windows 10/11 x64 | `law-library-windows-x64-installer.exe` |
| macOS 11+ | `law-library-1.0.0-macos-portable.tar.gz.part-01` 至 `part-04` |
| Linux x64/arm64 | `law-library-1.0.0-linux-portable.tar.gz.part-01` 至 `part-04` |

其他文件是校验值、说明或源码，普通用户不用下载。macOS/Linux 为 Python 便携包，要求 Python 3.11+；下载同一平台的 4 个分卷后用 `law-library-merge-parts.sh` 合并，用法见 `law-library-portable-readme.txt`，分卷校验见 `law-library-portable-SHA256SUMS.txt`。

## 使用声明

本项目为个人独立开发的非官方法律法规检索工具，主要用于法律学习、学术研究及法规查询，不构成正式法律意见。

本版本采用离线法律数据快照，不保证资料的完整性、准确性及实时有效性，法律适用应以有权机关正式公布的现行有效文本为准。

部分指导案例已经脱敏处理，相关资料并非未经修改的官方原文，且不保证完全消除个人信息识别风险。

接入第三方人工智能服务时，请注意数据传输、个人信息保护及AI生成内容的准确性风险。

详细权利说明及免责声明参见项目 README.md 和 NOTICE.md。

## 更新内容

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

### 安装程序
- 欢迎/完成页增加非官方、数据时效、脱敏、未签名与 SHA-256 核对提示。
- 安装包未进行代码签名；请核对下方 SHA-256。

### 数据与兼容性
- 数据内容未变：脱敏 v3 数据库（SHA-256 `cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f`）及 540 件脱敏指导案例；映射对照表不随包分发。
- 原安装目录标识、MCP 配置方式（按实际安装目录生成、相对路径 `data`/`sources`）、原接口路径与工具参数保持兼容。

## 下载与校验

- 安装包：`法律法规库-Windows-x64-安装包.exe`
- 大小：1,609,270,865 字节
- SHA-256：`6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4`
- 完整安装约 3.4 GiB，建议磁盘至少空余 6 GiB。
- 已推送至 GitHub main；当前 Release 对外说明版本为 1.0.0，标签仍为 v2.0.3；附件采用英文 ASCII 文件名（GitHub 会去除中文文件名）：`law-library-windows-x64-installer.exe`、`.sha256`、`law-library-install-guide-zh.txt`、`law-library-release-notes-zh.md`、`law-library-acceptance-report.json`、`law-library-source.zip`。

## 已知问题与限制

- 指导案例脱敏存在跨案例同名残留（38 个词条、443 处）及数据库原始字节残留可能（详见 `docs/PERSONAL_INFO_PROTECTION_REPORT.md`），待后续人工复核与可能的全局二次脱敏/重建索引。
- 数据来源授权、图标素材授权、Microsoft VC++/Unicode 许可文本、非公开敏感反馈渠道待项目所有者确认。
- 未签署代码签名；旧版本发布已从 GitHub 下架，未实测覆盖升级路径。
- 安装包不含映射表、原始未脱敏文件或开发者本机数据。

## 声明入口

`README.md` · `NOTICE.md` · `TERMS_OF_USE.md` · `PRIVACY.md` · `DATA_SOURCES.md` · `SECURITY.md` · `THIRD_PARTY_LICENSES.md` · `COMPLIANCE_REVIEW.md` · 安装后 `legal/` 目录与“关于本工具”。
