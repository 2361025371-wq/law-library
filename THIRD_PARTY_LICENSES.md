# 第三方组件及许可证说明

生效日期：2026-12-16 · 适用版本：法律法规库 2.0.3（Windows x64 安装包）

2026-12-18 跨平台补充：下表为原 Windows 安装包的组件版本记录。Linux / macOS 完整便携包使用在对应系统构建的 CPython / PyInstaller 运行时，不包含 Windows VC++ 运行库或 NSIS 安装程序。各原生包的 Python 版本与平台见 `BUILD-INFO.json`、`legal/NATIVE_RUNTIME.txt`；匹配该构建的 Python 许可见 `legal/THIRD_PARTY_LICENSES/NATIVE_PYTHON_LICENSE.txt`。不同平台的组件版本不应直接套用下表。

本文件记录随安装包实际分发及仅在开发/测试阶段使用的第三方组件。运行时代码经检查仅依赖 Python 标准库，用户无需另装 pip 依赖。各许可证全文保存在 `THIRD_PARTY_LICENSES/` 目录，并随安装包放在 `legal/THIRD_PARTY_LICENSES/` 下。

## 1. 随安装包分发的组件

| 组件 | 实际版本 | 来源 | 许可证 | 分发形式与义务 |
|---|---|---|---|---|
| Python 运行时及标准库（含 `python313.dll`、`python3*.dll` 等） | 3.13.12 | https://www.python.org/ （经 Anaconda/miniconda 发行环境打包） | PSF License 2.0（Python-3.13.12-LICENSE.txt） | 运行时随包分发；保留版权与许可文本，未修改 Python 源码 |
| SQLite（`sqlite3.dll`、`_sqlite3.pyd`） | 3.51.1 | https://www.sqlite.org/ | 公有领域（SQLite-3.51.1-LICENSE.md） | 随包分发；无版权限制声明 |
| OpenSSL（`libcrypto-3-x64.dll`、`libssl-3-x64.dll`、`_ssl.pyd`） | 3.6.3 | https://www.openssl.org/ | Apache-2.0（OpenSSL-3.6.3-LICENSE.txt） | 随包分发；保留许可与版权声明，未修改 |
| zlib（`zlib.dll`） | 1.3.2 | https://zlib.net/ | Zlib（zlib-1.3.2-LICENSE.txt） | 随包分发；保留许可声明 |
| bzip2（`LIBBZ2.dll`、`_bz2.pyd`） | 1.0.8 | https://sourceware.org/bzip2/ | BSD 风格（bzip2-1.0.8-LICENSE.txt） | 随包分发；保留版权与许可声明 |
| XZ Utils / liblzma（`liblzma.dll`、`_lzma.pyd`） | 5.8.3 | https://tukaani.org/xz/ | 发行包元数据标注 `0BSD AND LGPL-2.1-or-later AND GPL-2.0-or-later`（xz-5.8.3-COPYING*.txt） | 随包分发的是 liblzma 运行库；全部许可文本已附带，未修改 |
| libffi（`ffi.dll`） | 3.4.4 | https://github.com/libffi/libffi | MIT（libffi-3.4.4-LICENSE.txt） | 随包分发；保留许可声明 |
| Expat（`libexpat.dll`、`pyexpat.pyd`） | 2.7.4 | https://github.com/libexpat/libexpat | MIT（expat-2.7.4-COPYING.txt） | 随包分发；保留许可声明 |
| libmpdec（`libmpdec-4.dll`、`_decimal.pyd`） | 4.0.0 | https://www.bytereef.org/mpdecimal/ | BSD 风格（libmpdec-4.0.0-COPYRIGHT.txt） | 随包分发；保留许可声明 |
| PyInstaller 引导程序（嵌入 `law-library.exe`、`law-mcp.exe`） | 6.20.0 | https://pyinstaller.org/ | GPL-2.0-or-later 附 Bootloader Exception（PyInstaller-6.20.0-COPYING.txt） | 引导程序按 Bootloader Exception 可随独立程序分发；许可文本已附带 |
| NSIS 安装程序代码（嵌入安装包 `.exe`） | 3.04 | https://nsis.sourceforge.io/ | zlib/libpng 为主，部分组件为 bzip2 / CPL-1.0（NSIS-3.04-COPYING.txt） | 安装程序 stub 随安装包分发；许可与版权声明已附带 |
| Microsoft Visual C++ 运行库（`VCRUNTIME140.dll`、`VCRUNTIME140_1.dll`、`ucrtbase.dll`、`api-ms-win-crt-*.dll`、`api-ms-win-core-*.dll`） | 随 CPython 3.13 Windows 二进制分发 | Microsoft Visual C++ Redistributable / Windows SDK | Microsoft 可再分发运行库许可条款（conda 元包仅记录打包配方为 BSD-3-Clause） | 随包分发以支持 Python 在 Windows 运行；微软运行库官方许可条款未包含在本地 conda 缓存中，**待项目所有者核对并在后续版本补充官方条款链接/文本** |
| Unicode 数据（`unicodedata.pyd`） | 随 CPython 3.13.12 | Unicode Consortium | Unicode License（随 Python 发行版分发，未单独附带） | 随包分发；**待补充许可文本** |

## 2. 仅在开发/测试/数据准备阶段使用（不随安装包分发）

| 组件/工具 | 用途 | 分发情况 | 许可说明 |
|---|---|---|---|
| `mcp==1.26.0`（官方 MCP Python SDK，见 requirements-sdk.txt） | 可选测试兼容性检查 | 不打包进程序发行包 | 其自身及传递依赖适用各自许可证；未随包分发 |
| Node.js、agent-browser | 运行网页 UI 状态测试 | 不打包 | 适用各自许可 |
| python-docx 及本地分词/词性标注等数据处理依赖 | 本地脱敏脚本生成脱敏 DOCX 与候选姓名扫描 | 不打包、不随仓库或安装包分发 | 适用各自许可；未纳入发行包 |
| PyInstaller（构建工具本体）、NSIS（打包工具本体） | 构建与打包 | 工具本身不随包分发，仅其运行产物（引导程序/安装 stub）随包 | 见上表第 1 节对应行 |

## 3. 图标与界面素材

应用图标 `app-icon.ico`、`app-icon.png`、`icon.svg` 等由项目所有者提供的既有素材，原始作者、是否自制或来自第三方模板及授权状态**待项目所有者确认**（本次未发现来源或许可说明文件）。若为第三方素材，应替换为自制素材或补充合法授权。

## 4. 许可合规结论与待办

- 已随包附带 Python、OpenSSL、SQLite、zlib、bzip2、xz、libffi、expat、libmpdec、PyInstaller、NSIS 的完整许可文本，目录见 `THIRD_PARTY_LICENSES/`（安装后位于 `legal/THIRD_PARTY_LICENSES/`）。
- 待办（需项目所有者确认）：
  1. Microsoft Visual C++ 运行库与 Unicode 数据的官方许可文本/链接补充核对；
  2. 图标素材来源与授权确认；
  3. 若未来修改第三方源代码或将其用于不同发布模式，需按对应许可证（Apache-2.0、GPL/Bootloader Exception、LGPL/GPL 等）重新评估义务。
- 本项目整体未附开源许可证，不改变第三方组件各自许可；本文件不构成法律意见。

最后更新：2026-12-16
