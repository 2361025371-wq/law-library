# 法律法规库（离线法规检索 + 本地 MCP）

支持 Windows、Linux 和 macOS 的离线法律法规检索应用，附带本机只读 MCP 服务，可接入支持 stdio 或 Streamable HTTP 的 AI 客户端。

- 当前发行标签：**v2.0.3**（历史文档另使用“对外说明版本 1.0.0”；下载时以发行标签和系统类型为准）
- 已公开版本与校验值：以本仓库 **Releases** 页面为准
- 数据快照：32,383 份入库来源文件、32,343 个文本版本、1,412,062 个正文单元；数据清单记录日期为 **2026-12-13**
- 540 件指导案例已经脱敏处理；映射对照表不随仓库或安装包分发
- 项目地址：https://github.com/Chan-law/law-library

## 按系统下载

**只下载你使用的系统对应的一个完整包。每个包独立包含程序、Python 运行时、法律数据库和来源文件。**

| 你的电脑 | 独立下载 | 使用方法 |
|---|---|---|
| Windows 10 / 11，64 位 | [下载 Windows 安装包](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-windows-x64-installer.exe) | 双击安装 |
| Linux，Intel / AMD 64 位（glibc 2.35+） | [下载 Linux 完整包](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-linux-x64.tar.gz) | 解压后运行 `./law-library` |
| macOS，苹果芯片（M1 / M2 / M3 / M4 等） | [下载 Mac 苹果芯片完整包](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-arm64.tar.gz) | 解压后双击 `Start.command` |
| macOS，Intel 芯片 | [下载 Mac Intel 完整包](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-x64.tar.gz) | 解压后双击 `Start.command` |

[全部发行附件与 SHA-256 校验](https://github.com/Chan-law/law-library/releases/tag/v2.0.3) · [下载与使用指南](docs/下载与使用.md) · [跨平台构建说明](docs/CROSS_PLATFORM.md)

无需下载其他系统的包；`Source code` 和 `law-library-source.zip` 供开发者使用，普通用户无需下载。

Windows 提供 `.exe` 安装包；Linux 和 macOS 提供 `.tar.gz` 完整便携包，解压后使用。Mac 分为苹果芯片和 Intel 两种，请按本机芯片选择。

macOS 原生包在 macOS 15 验收，未做 Apple Developer ID 签名或公证；较旧系统尚未验证。每个新包均附 `.sha256` 校验文件与对应平台的验收报告。Windows 安装与使用方法见下文；Linux / Mac 方法见[跨平台使用说明](docs/CROSS_PLATFORM.md)。

> **非官方声明**：本项目为个人独立开发的开源仓库与免费软件，**不是**任何国家机关、司法机关、监管机构或法律服务机构的产品，也不代表取得上述机构的授权、认可、认证或背书。

## 一、功能

- 全文检索、法名/条号定位、版本对照、分类浏览（宪法、法律、行政法规、司法解释、监察法规、地方法规、指导案例）、收藏
- 本机运行：桌面服务默认仅监听 `127.0.0.1`，运行时只访问本机回环地址与本地数据库，不包含遥测、统计、自动更新或向开发者回传数据的功能
- MCP 只读工具：`search_laws`、`get_law`、`get_article`、`list_versions`、`compare_versions`、`get_catalog`
- 界面合规提示：首页底部非官方与时效提示、“关于本工具”入口、指导案例“已脱敏”标识、MCP 接入页第三方 AI 风险提示

## 二、Windows 安装与使用

1. 在 Releases 下载安装包，双击安装并选择目录（完整安装约 3.4 GiB，建议目标磁盘至少空余 6 GiB）。
2. 安装包**未进行代码签名**，Windows 可能提示“未知发布者”；请先核对 Release 页面公布的 SHA-256 校验值。
3. 从桌面或开始菜单打开“法律法规库”，程序会在默认浏览器打开本地工作台；端口冲突时自动选择可用端口。
4. 接入 AI 客户端：打开安装目录中的 `mcp-config.json`，或在“MCP 接入”页面复制配置，合并到客户端 MCP 配置中。
5. 移动安装目录后，先双击 `law-library.exe` 或运行 `law-mcp.exe --write-config`，再重新复制生成的配置。
6. 从开始菜单“停止法律法规库”停止网页服务；从 Windows“已安装的应用”或安装目录 `Uninstall.exe` 卸载。

完整操作说明见 `work/installer/使用说明.txt`；安装后同类说明与法律文件位于安装目录 `legal/`。

## 三、MCP 配置与返回信息

Windows、Linux 和 macOS 都会在启动时生成 `mcp-config.json`，直接复制本机生成的配置即可。Linux / macOS 使用包内的 `law-mcp`；下方是 Windows 配置示例。

安装或启动时按**实际安装目录**生成 `mcp-config.json`，不含任何开发机路径，数据与来源参数为相对路径：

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

- 每个系统的完整包均无须另装 Python、Node 或 pip 依赖。
- MCP 接口打开的数据库连接为 SQLite 只读连接（`mode=ro`、`query_only=ON`），不提供写入、删除或执行任意 SQL 的工具；来源文件下载有目录边界与 SHA-256 校验。
- 查询结果中的 `compliance_info` 字段尽可能提供：发布机关（`issuing_authority`）、发布/版本日期（`publication_date`，附文件名线索说明）、生效日期（`effective_date`）、效力状态（`status` 及说明）、来源文件（`source_rel`）、数据快照日期（`data_snapshot_date`）、是否经脱敏处理（`desensitized`）。无法确认的字段标注为“未知或暂缺”，不虚构。
- **第三方 AI 客户端提示**：MCP 服务本身仅在本机运行，但接入第三方 AI 客户端后，查询内容、检索结果和上下文可能按该客户端的机制传输至第三方服务。AI 生成内容可能错误、遗漏或虚构引用，仅供参考，请独立核验，避免输入个人敏感信息、商业秘密及其他依法应当保密的信息。

## 四、使用声明与免责声明

### 1. 项目性质

本项目为个人独立开发的非官方法律法规检索工具，主要用于法律学习、学术研究及法规查询。项目不代表任何国家机关、司法机关、监管机构或法律服务机构，不意味着取得上述机构的授权、认可或背书，与相关国家机关、司法机关、监管机构及法律资料数据库运营机构不存在当然的隶属、授权或合作关系。

### 2. 数据来源及权利说明

- 法律、法规、司法解释、地方法规等官方文件的文字本身，依《中华人民共和国著作权法》第五条，本法不适用于法律、法规，国家机关的决议、决定、命令和其他具有立法、行政、司法性质的文件及其官方正式译文。本项目不对上述官方文件本身主张著作权。
- 数据实际获取渠道、整理过程及待确认事项见 `DATA_SOURCES.md`。本项目对相关法律资料进行文本提取、结构化处理、版本整理及检索索引构建，并保留已取得的来源信息、版本信息及文件校验信息；部分资料可能缺少可直接访问的原始发布链接，相关文本的真实性、准确性、完整性及效力状态，应当以有权机关正式公布的信息为准。本项目未能逐件保留或核验官方下载链接，部分指导案例整理说明记载曾使用第三方网站转载页面；相关页面编排、注释、整理及可能存在的第三方权益仍归其权利人所有。
- 本项目对法律资料的收录、整理及展示，不意味着取得相关第三方内容的全部知识产权或再许可权。
- 如任何权利人认为本项目包含其享有权利的内容，请通过 `SECURITY.md` 所列方式反馈，核验后将依法隔离、移除或替换。

### 3. 数据准确性与时效性

本项目采用本地离线法律数据快照，受采集时间、来源、版本更新及技术处理等因素影响，**不保证**资料的完整性、准确性、实时性及现行有效性。版本日期多来自文件名线索，不等同于公布日期或施行日期；效力状态依据本地快照规则推断，未逐件联网核验。涉及法律适用、业务决策、诉讼仲裁、合规审查等重要事项时，**应以有权机关正式公布的现行有效文本为准**。

### 4. 指导案例脱敏说明

540 件指导案例已经脱敏处理（当事人、机构名称等替换为化名，来源链接移除），其文本**并非未经修改的官方原文**，仅用于辅助检索与研究参考；脱敏映射关系不随公开发行版本分发。详见 `docs/PERSONAL_INFO_PROTECTION_REPORT.md`。

### 5. 法律服务免责声明

本项目提供的法规检索、条文查询、案例展示、版本对照及其他辅助功能**仅供参考，不构成正式法律意见、官方法律解释或其他专业法律服务**，不能替代律师等专业人员的判断。

### 6. MCP 与人工智能使用说明

本项目本地服务不主动向外部网络发送数据；但使用者主动接入第三方人工智能客户端后，查询内容、法律条文、案例资料及其他上下文可能被发送至相应服务提供商，其处理规则由该第三方决定。AI 生成内容可能存在错误、遗漏、虚构引用或法律适用不准确等问题，使用者应独立核验；不得未经授权向第三方服务提供个人敏感信息、商业秘密及其他依法应当保密的信息。

### 7. 软件使用及责任限制

本软件按“现状”提供，开发者不对持续可用性、兼容性、数据完整性及特定用途适用性作出保证。在法律允许的范围内，开发者不对因使用或无法使用本软件产生的间接损失承担责任；本条不排除或限制依法不得排除或限制的责任（包括因故意或重大过失造成的责任、人身损害责任及消费者依法享有的权利）。

### 8. 软件权利及许可

- 允许用户免费下载、安装并正常使用本软件及本仓库代码用于学习、研究及法规查询。
- 开发者对自主开发且依法享有权利的软件成果（源代码、界面、文档等）保留相应权利；本项目暂未授予统一的开源许可证。本仓库**未附开源许可证，亦未授予复制、修改、再分发或商业使用的许可**，除法律另有规定或另行书面授权外，请勿转载、转售或冒充官方发布。
- 第三方组件继续适用各自许可证，详见 `THIRD_PARTY_LICENSES.md` 与 `THIRD_PARTY_LICENSES/`；本声明不改变第三方组件原有许可义务。
- 不对法律法规官方文本本身主张著作权。

### 9. 纠错及权利反馈

- 法律文本错误、版本遗漏、使用问题：可通过 GitHub Issues 反馈（https://github.com/Chan-law/law-library/issues）。
- 涉及个人信息、隐私、知识产权争议或其他敏感事项：**请勿在公开 Issues 中披露敏感信息**，处理渠道见 `SECURITY.md`（非公开渠道尚待项目所有者确认）。开发者将根据反馈情况进行核查，并依法采取必要的更正、删除或停止分发等措施。

## 五、文档索引

| 文件 | 内容 |
|---|---|
| `NOTICE.md` | 数据来源及第三方权利声明 |
| `DATA_SOURCES.md` | 各类法律数据来源、权利状态与待核查事项 |
| `TERMS_OF_USE.md` | 使用声明、使用条件与责任限制 |
| `PRIVACY.md` | 本地数据处理与隐私说明 |
| `SECURITY.md` | 安全漏洞及敏感信息反馈机制 |
| `THIRD_PARTY_LICENSES.md` + `THIRD_PARTY_LICENSES/` | 随包第三方组件、许可证及完整许可文本 |
| `CHANGELOG.md` | 版本变更记录 |
| `docs/下载与使用.md` | 系统选择、校验、启动、MCP 接入和停止方法 |
| `docs/CROSS_PLATFORM.md` | Linux / macOS 兼容范围、构建与验收 |
| `COMPLIANCE_REVIEW.md` | 法律合规审查与整改报告 |
| `docs/PERSONAL_INFO_PROTECTION_REPORT.md` | 指导案例脱敏核查报告（不包含映射表） |
| `docs/TEST_REPORT.md` | 功能回归与发布验收测试报告 |
| `docs/RELEASE_NOTES_v1.0.0.md`、`docs/RELEASE_MANIFEST.md` | 1.0.0 发布说明与发行文件清单 |
| `work/installer/构建说明.md` | 构建方法与安装结构 |

## 六、仓库结构

```
work/installer/                源码、构建脚本与说明
  app/                         程序代码、网页工作台、测试
  build_release.py             总构建脚本（PyInstaller + payload + NSIS）
  installer.nsi                安装程序脚本
  test_installed.py            安装验收脚本
  构建说明.md
docs/                          合规核查、测试与发布文档
THIRD_PARTY_LICENSES/          随包第三方许可全文
```

大体积法律数据（SQLite 索引、来源文件、安装包）不进入 Git 仓库，通过 Releases 分发。

## 七、构建与测试

Windows 构建参见 `work/installer/构建说明.md`（需要 Windows x64、Python 3.11+、PyInstaller 与 NSIS 3）；Linux / macOS 原生构建及验收参见 [跨平台说明](docs/CROSS_PLATFORM.md)。三个新增平台各通过 75 项单元测试及原生程序验收，报告随 Release 附件发布。历史 Windows 测试结果见 `docs/TEST_REPORT.md`。

## 八、版本与更新记录

见 `CHANGELOG.md`。2026-12-18 新增 Linux、苹果芯片 Mac、Intel Mac 三个原生完整包，并提供按系统独立下载入口；各平台沿用同一份公开脱敏数据。此前的法律声明、数据来源记录、个人信息保护核查与界面提示调整见历史记录。
