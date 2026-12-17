# 1.0.0 发行文件清单与校验（RELEASE_MANIFEST）

日期：2026-12-16 · 状态：**已推送并发布**（对外说明版本 1.0.0；发布标签 v2.0.3）

## 1. 二进制品

| 文件 | 大小（字节） | SHA-256 | 说明 |
|---|---:|---|---|
| `法律法规库-Windows-x64-安装包.exe` | 1,609,270,865 | `6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4` | NSIS 安装包（未签名） |
| `法律法规库-Windows-x64-安装包.exe.sha256` | — | 内容为上述值 | 校验文件 |
| `法律法规库-源码及构建脚本.zip` | 见发布附件 `SHA256SUMS.txt` | 见发布附件 `SHA256SUMS.txt` | 源码、声明、文档与构建脚本（不含大体积数据） |

发布建议附件名（ASCII，GitHub 会去除中文文件名）：`law-library-windows-x64-installer.exe`、同名 `.sha256`、`law-library-install-guide-zh.txt`、`law-library-release-notes-zh.md`、`law-library-acceptance-report.json`、`law-library-source.zip`、`law-library-1.0.0-macos-portable.tar.gz.part-01 至 part-04`、`law-library-1.0.0-linux-portable.tar.gz.part-01 至 part-04`、`law-library-portable-SHA256SUMS.txt`、`law-library-portable-readme.txt`。

## 2. 数据清单（安装包内）

| 项目 | 值 |
|---|---|
| 数据库 | `data/laws.sqlite3`，2,188,386,304 字节，SHA-256 `cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f` |
| 数据版本 | `laws-cases-anonymized-v2-v3-20261216-095720`（metadata） |
| 数据清单记录日期 | 2026-12-13（`data/data-manifest.json` 的 `data_updated_at` / `indexed_at`） |
| 计数 | 来源文件 32,383；版本 32,343；正文单元 1,412,062；效力记录 31,803 |
| 指导案例 | 540 件（最高人民法院 279、最高人民检察院 261），全部经脱敏处理 |
| 安装负载 ZIP | 32,417 个条目（含 `legal/` 22 个文件），未压缩 3,379,002,126 字节，压缩约 1,597,296,371 字节 |

## 3. 安装包含声明与许可

安装后位于 `legal/`：
- `README.md`、`NOTICE.md`、`TERMS_OF_USE.md`、`PRIVACY.md`、`DATA_SOURCES.md`、`THIRD_PARTY_LICENSES.md`、`SECURITY.md`、`CHANGELOG.md`
- `THIRD_PARTY_LICENSES/` 14 个完整许可文本：Python 3.13.12、OpenSSL 3.6.3、SQLite 3.51.1、zlib 1.3.2、bzip2 1.0.8、xz 5.8.3（4 个文本）、libffi 3.4.4、expat 2.7.4、libmpdec 4.0.0、PyInstaller 6.20.0、NSIS 3.04。

根目录另有 `使用说明.txt`、`NOTICE.md`、`config.json`、`law-library.exe`、`law-mcp.exe`、`_internal/`（运行时）。

## 4. 发布状态检查

| 检查项 | 状态 |
|---|---|
| 源码提交并推送到 GitHub main | 已完成（2026-12-16） |
| 发布 Release（说明版本 1.0.0，标签 v2.0.3）并上传附件 | 已完成（16 个附件，含 macOS/Linux 分卷） |
| 代码签名 | 未签名（已在安装包与文档提示 SHA-256） |
| 2.0.2 历史 Release | 已从 GitHub 下架并删除 tag |
| 非公开敏感反馈渠道 | 待所有者在 GitHub 启用或公布邮箱 |
| 图标授权、VC++/Unicode 许可文本 | 待所有者确认/补充 |
| 跨案例同名残留二次处理 | 未处理，已披露（见核查报告） |

## 5. 发布记录

1. 已推送 GitHub `main`（最终提交见仓库历史）。
2. 当前 Release 标签为 `v2.0.3`，发布名称「法律法规库」，正文使用 `docs/RELEASE_NOTES_v1.0.0.md`（对外说明版本 1.0.0）。
3. 已上传 16 个 ASCII 附件：`law-library-windows-x64-installer.exe`、`.exe.sha256`、`law-library-install-guide-zh.txt`、`law-library-release-notes-zh.md`、`law-library-acceptance-report.json`、`law-library-source.zip`、`law-library-1.0.0-macos-portable.tar.gz.part-01 至 part-04`、`law-library-1.0.0-linux-portable.tar.gz.part-01 至 part-04`、`law-library-portable-SHA256SUMS.txt`、`law-library-portable-readme.txt`。
4. 已核对 Release 页面 SHA-256 与本文档一致，并更新 README 说明。
