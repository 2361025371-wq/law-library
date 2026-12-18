# Linux / macOS 独立发行

每个系统单独提供完整包，包含原生程序、Python 运行时、相同的脱敏数据库、32,383 份来源文件、网页资源和法律声明。用户只下载自己系统的包，无需拼接分卷、安装 Python 或下载其他系统的包。

普通用户的完整操作步骤见[下载与使用指南](下载与使用.md)。本页主要记录兼容范围、构建和验收方法。发行标签统一为 `v2.0.3`；历史文档中的 `1.0.0` 为说明版本，不是另一个需要下载的程序。

| 平台 | 文件名 | 运行环境 |
|---|---|---|
| Windows x64 | `law-library-windows-x64-installer.exe` | Windows 10 / 11，现有安装包保持原样 |
| Linux x64 | `law-library-linux-x64.tar.gz` | glibc 2.35+，在 Ubuntu 22.04 构建验收，不支持 Alpine/musl |
| macOS ARM64 | `law-library-macos-arm64.tar.gz` | 苹果芯片，在 macOS 15 构建验收 |
| macOS Intel x64 | `law-library-macos-x64.tar.gz` | Intel Mac，在 macOS 15 构建验收 |

macOS 旧系统未验证。Mac 包未做 Apple Developer ID 签名或公证，系统可能阻止打开；下载后请先核对对应 `.sha256` 文件，并按系统提示决定是否允许。

## 启动

解压到有写入权限的目录，建议磁盘至少空余 6 GiB。macOS 双击 `Start.command`；Linux 在解压目录执行 `./law-library`。程序在默认浏览器打开本机工作台。

停止运行：执行 `./law-library --stop`，Mac 也可双击 `Stop.command`。移动整个解压目录后再次启动，重新复制生成的 `mcp-config.json`。程序和配置使用本包中的 `law-mcp`，无需依赖 PATH 上的 Python。

## 构建与验收

GitHub Actions 工作流 `.github/workflows/native-release.yml` 手动触发后，在三个对应系统/架构上分别运行 PyInstaller 6.20.0。固定使用现有 v2.0.3 Windows 安装包内的公开数据作为输入，核验安装包及数据库 SHA-256 后提取数据，不使用开发机上其他数据目录。

- 安装包 SHA-256：`6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4`
- 数据库 SHA-256：`cbeffa2fac91101b0b66a199d5ae571e0a6e174d2a26b37e263f8e02de6cf84f`

每个任务运行单元测试、数据库完整性检查及计数检查，再对真正打包的原生程序执行中文及空格目录迁移、MCP 握手和六个工具、端口冲突自动选择、网页/HTTP 查询、停止服务验收。三个任务全部成功后，发布任务验证 SHA-256 并把三个独立压缩包、各自校验值和验收报告上传到现有 v2.0.3 Release。已有 Windows 安装包不重新构建。

验收报告作为对应 `law-library-<平台>-test-report.json` 附件发布。每个压缩包的 `BUILD-INFO.json` 记录源码提交、系统架构、Python 版本及数据来源。工作流构建产物保留 7 天，正式下载使用 Release 附件。

若自行构建：在目标操作系统安装 Python 3.13、PyInstaller 6.20.0、7-Zip（Linux 为 p7zip-full，Mac 为 sevenzip），从仓库根目录运行：

```sh
python work/installer/build_native.py --platform linux-x64
# Mac 对应改为 macos-arm64 或 macos-x64
```

构建需要联网取得固定的公开 Windows 安装包作为数据来源；用户运行已下载的完整包可离线使用。
