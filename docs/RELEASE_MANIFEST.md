# 发行文件清单与校验（v2.0.3）

首次发布：2026-12-16 · 最近更新：2026-12-18 · 状态：**已推送并发布**（发行标签 v2.0.3；历史说明版本 1.0.0）

当前按系统下载区见第 6 节；用户只需下载对应系统的一个完整包。第 1 至 3 节中的 Windows 安装结构、运行库与安装负载信息保留用于追溯。

## 1. Windows 安装包与历史源码

| 文件 | 大小（字节） | SHA-256 | 说明 |
|---|---:|---|---|
| `law-library-windows-x64-installer.exe` | 1,609,270,865 | `6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4` | Windows NSIS 安装包（未签名） |
| `law-library-windows-x64-installer.exe.sha256` | — | 内容为上述值 | Windows 校验文件 |
| `law-library-source.zip` | 2,735,906 | `466774ef5d4ad0564a240fe117db408e58a49fb97797aac3fecfde6b15ee7095` | 历史 Windows 源码、声明、文档与构建脚本（跨平台源码见各包 BUILD-INFO.json 对应仓库提交） |

发布附件名（ASCII）：`law-library-windows-x64-installer.exe`、`law-library-windows-x64-installer.exe.sha256`、`law-library-source.zip`。

## 2. 数据清单（各平台数据相同；安装负载信息仅对应 Windows）

| 项目 | 值 |
|---|---|
| 数据库 | `data/laws.sqlite3`，2,188,386,304 字节，SHA-256 `cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f` |
| 数据版本 | `laws-cases-anonymized-v2-v3-20261216-095720`（metadata） |
| 数据清单记录日期 | 2026-12-13（`data/data-manifest.json` 的 `data_updated_at` / `indexed_at`） |
| 计数 | 来源文件 32,383；版本 32,343；正文单元 1,412,062；效力记录 31,803 |
| 指导案例 | 540 件（最高人民法院 279、最高人民检察院 261），全部经脱敏处理 |
| 安装负载 ZIP | 32,417 个条目（含 `legal/` 22 个文件），未压缩 3,379,002,126 字节，压缩约 1,597,296,371 字节 |

## 3. Windows 安装包含声明与许可

安装后位于 `legal/`：
- `README.md`、`NOTICE.md`、`TERMS_OF_USE.md`、`PRIVACY.md`、`DATA_SOURCES.md`、`THIRD_PARTY_LICENSES.md`、`SECURITY.md`、`CHANGELOG.md`
- `THIRD_PARTY_LICENSES/` 14 个完整许可文本：Python 3.13.12、OpenSSL 3.6.3、SQLite 3.51.1、zlib 1.3.2、bzip2 1.0.8、xz 5.8.3（4 个文本）、libffi 3.4.4、expat 2.7.4、libmpdec 4.0.0、PyInstaller 6.20.0、NSIS 3.04。

根目录另有 `使用说明.txt`、`NOTICE.md`、`config.json`、`law-library.exe`、`law-mcp.exe`、`_internal/`（运行时）。

Linux / Mac 根目录使用 `law-library`、`law-mcp`、`README-zh.txt`、`Start.command`、`Stop.command` 和 `BUILD-INFO.json`；运行时信息见 `legal/NATIVE_RUNTIME.txt`，本机构建使用的 Python 许可见 `legal/THIRD_PARTY_LICENSES/NATIVE_PYTHON_LICENSE.txt`。

## 4. 发布状态检查

| 检查项 | 状态 |
|---|---|
| 源码提交并推送到 GitHub main | 已完成（2026-12-16） |
| 发布 Release（说明版本 1.0.0，标签 v2.0.3）并上传附件 | 已完成（2026-12-18 共 12 个附件：4 个系统完整包、4 个校验文件、3 份原生验收报告、1 个历史 Windows 源码包；见第 6 节） |
| 代码签名 | 未签名（已在安装包与文档提示 SHA-256） |
| 2.0.2 历史 Release | 已从 GitHub 下架并删除 tag |
| 非公开敏感反馈渠道 | 待所有者在 GitHub 启用或公布邮箱 |
| 图标授权、VC++/Unicode 许可文本 | 待所有者确认/补充 |
| 跨案例同名残留二次处理 | 未处理，已披露（见核查报告） |

## 5. 历史发布记录（2026-12-16 至 17）

1. 已推送 GitHub `main`（最终提交见仓库历史）。
2. 当前 Release 标签为 `v2.0.3`，发布名称「法律法规库」，正文使用 `docs/RELEASE_NOTES_v1.0.0.md`（对外说明版本 1.0.0）。
3. 已上传 3 个 ASCII 附件：`law-library-windows-x64-installer.exe`、`.exe.sha256`、`law-library-source.zip`。原随附的 macOS/Linux 便携包 4 个分卷、`law-library-portable-SHA256SUMS.txt`、`law-library-merge-parts.sh` 已于 2026-12-17 下架。
4. 已核对 Release 页面 SHA-256 与本文档一致，并更新 README 说明。


## 6. 2026-12-18 按系统独立下载

**每个包均独立包含程序、Python 运行时、数据库和来源文件。只下载自己系统的一个包即可，无需下载另外的系统或拼接分卷。**

| 你的电脑 | 只下载对应的一个完整包 | 使用方法 |
|---|---|---|
| Windows 10 / 11，64 位 | [下载（1.61 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-windows-x64-installer.exe) | 双击安装 |
| Linux x64，glibc 2.35+ | [下载（1.57 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-linux-x64.tar.gz) | 解压后运行 `./law-library` |
| macOS，苹果芯片 | [下载（1.56 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-arm64.tar.gz) | 解压后双击 `Start.command` |
| macOS，Intel 芯片 | [下载（1.56 GB）](https://github.com/Chan-law/law-library/releases/download/v2.0.3/law-library-macos-x64.tar.gz) | 解压后双击 `Start.command` |

三个新增包均已在对应系统完成 75 项单元测试及原生程序验收。来源为上文所列 Windows 发行包，数据库 SHA-256 相同；来源文件逐份校验。本次每个平台为一个完整压缩包，无需拼接旧分卷。

| 新增包 | 大小（字节） | SHA-256 |
|---|---:|---|
| `law-library-linux-x64.tar.gz` | 1,572,344,049 | `0f56ad0a01bdfd59df4d1c2012012d233e36ca5844d51040ccd08ae4bb0f0c34` |
| `law-library-macos-arm64.tar.gz` | 1,557,187,729 | `e6362b338c6e8e568f3a863b72f7f1a5db6ec2cfc413e8790739368779b08f3a` |
| `law-library-macos-x64.tar.gz` | 1,557,408,878 | `6fc75fce0c2df81aa822862c20e37a36464d0a96d3705237ccb463373d1adf4a` |
