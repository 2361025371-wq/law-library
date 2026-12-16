# 2.0.3 整改文件修改清单（CHANGE_LIST）

基准版本：2.0.2（main `382cf29`） · 整改分支：`compliance/2.0.3` · 日期：2026-12-16

## 一、文档与声明（新增/重写）

| 文件 | 目的 | 主要变更 | 影响功能 | 需所有者确认 |
|---|---|---|---|---|
| `README.md` | 项目介绍与综合声明 | 重写，新增 9 节使用声明与免责声明、文档索引、MCP 合规字段与风险提示；修正“完全离线”等绝对表述 | 否 | 否 |
| `NOTICE.md`（及 `work/installer/app/NOTICE.md` 同步） | 正式来源与第三方权利声明 | 重写为八节结构，删除内部口吻；说明待确认授权事项 | 否 | 授权事实待确认 |
| `DATA_SOURCES.md` | 数据来源核查清单 | 新增：分类数量、实际获取渠道、整理说明、权利属性、待确认清单 | 否 | 来源/授权声明待确认 |
| `TERMS_OF_USE.md` | 使用声明与条件 | 新增：免费使用范围、限制、软件/数据权利、免责与责任限制、适用法律 | 否 | 商业/开源授权政策由所有者决定 |
| `PRIVACY.md` | 隐私说明 | 新增：本地数据处理清单、无服务端收集、第三方 AI 传输风险、个人信息权利与脱敏局限 | 否 | 非公开渠道待确认 |
| `SECURITY.md` | 安全与敏感信息反馈 | 新增：支持范围、安全设计、一般与敏感反馈流程；非公开渠道标注待确认 | 否 | 私密渠道待确认 |
| `THIRD_PARTY_LICENSES.md` | 第三方组件与许可清单 | 新增：随包组件版本/来源/许可证/分发形式、仅测试工具、图标待确认、待办 | 否 | VC++/Unicode 文本、图标授权待确认 |
| `THIRD_PARTY_LICENSES/`（14 个文件） | 完整许可文本 | 新增：Python、OpenSSL、SQLite、zlib、bzip2、xz(4)、libffi、expat、libmpdec、PyInstaller、NSIS | 否 | 无 |
| `CHANGELOG.md` | 版本记录 | 新增 2.0.1–2.0.3 记录 | 否 | 否 |
| `COMPLIANCE_REVIEW.md` | 合规审查整改报告 | 新增：范围、法律依据与官方来源、P0–P3 问题、整改前后对比、剩余风险、待确认事项 | 否 | 报告结论供参考 |
| `docs/PERSONAL_INFO_PROTECTION_REPORT.md` | 脱敏核查报告（公开版） | 新增：范围/方法/结果/跨案例残留/原始字节残留/局限，不含映射信息 | 否 | 是否二次脱敏待确认 |
| `docs/TEST_REPORT.md` | 测试与验收报告 | 新增：73 单元测试、13 组 UI 状态测试、41 项端到端验收、未测试项说明 | 否 | 否 |
| `docs/CHANGE_LIST.md` | 本文件 | 新增 | 否 | 否 |
| `docs/RELEASE_NOTES_v2.0.3.md` | 2.0.3 发布说明 | 新增（含使用声明） | 否 | 已随 v2.0.3 发布 |
| `docs/RELEASE_MANIFEST.md` | 发行文件清单 | 新增：文件、大小、SHA-256、数据清单 | 否 | 否 |
| `docs/安装使用说明.txt` | 安装使用说明 | 更新为 2.0.3 声明/安装/反馈内容 | 否 | 否 |
| `docs/安装包验收报告.json` | 验收报告 | 替换为 2.0.3 真实验收结果（41 项） | 否 | 否 |
| `docs/SHA256SUMS.txt` | 校验值 | 更新为 2.0.3 | 否 | 否 |

## 二、应用代码与界面

| 文件 | 目的 | 主要变更 | 影响功能 | 需所有者确认 |
|---|---|---|---|---|
| `work/installer/app/settings.py` | 版本与常量 | `VERSION='2.0.3'`；新增 `PROJECT_URL`、`DATA_SNAPSHOT_DATE` | 版本号展示 | 否 |
| `work/installer/app/desktop_entry.py` | 安装标记 | `.national-laws-install` 写 `2.0.3` | 升级/卸载校验 | 否 |
| `work/installer/app/catalog.py` | MCP 返回信息 | 查询列新增 `authority_candidate`；每项增加 `compliance_info`、`desensitized`、`data_snapshot_date`；结果根增加 `legal_notice`、`data_snapshot_date`；来源 collection 措辞调整 | MCP/接口新增字段，不删除原字段；检索 SQL 结构不变 | 否 |
| `work/installer/app/mcp_server.py` | MCP 描述与提示 | 更新 initialize instructions 与工具描述，加入非官方、脱敏、第三 AI 与合规字段说明 | 元信息文本 | 否 |
| `work/installer/app/app.py` | 声明接口/关于信息 | 新增 `/api/about`、`/api/legal`（白名单）；从 `data-manifest.json` 读取快照日期 | 新接口；原接口不变 | 否 |
| `work/installer/app/web/index.html` | 首页与页脚 | 页脚增加非官方/时效提示与关于、声明、隐私、第三方许可、GitHub、反馈入口 | 静态布局，不阻断操作 | 否 |
| `work/installer/app/web/app.js` | 交互提示 | 新增 `desensitizedNotice`、`showAbout`；卡片“已脱敏”标识；案例阅读/来源弹窗提示与标题区分；MCP 页面风险提示；绑定关于按钮 | 无核心检索改动；未脱敏法规不显示脱敏标识 | 否 |
| `work/installer/app/web/style.css` | 样式 | 追加合规提示低干扰样式（沿用现有配色变量） | 样式仅追加 | 否 |
| `work/installer/app/tests/test_remote.py` | 测试 | 增加 `compliance_info`/`desensitized`/`legal_notice`/`data_snapshot_date` 断言 | 测试增强 | 否 |
| `work/installer/app/tests/test_ui_state.cjs` | 测试 | 增加合规页脚、脱敏标识/提示、MCP 风险提示断言 | 测试增强 | 否 |

## 三、构建与安装程序

| 文件 | 目的 | 主要变更 | 影响功能 | 需所有者确认 |
|---|---|---|---|---|
| `work/installer/installer.nsi` | 安装程序 | 版本 2.0.3；输出名更新；欢迎/完成页合规与未签名提示；新增“法律声明与第三方许可”快捷方式及卸载清理 | 安装界面文案与快捷方式 | 否 |
| `work/installer/build_payload.py` | 负载打包 | 新增 `--legal-dir`，把 8 个声明文档与 `THIRD_PARTY_LICENSES/` 打入 `legal/`；manifest 增加 `legal_files` | 安装包内容增加 22 个小文件 | 否 |
| `work/installer/build_release.py` | 总构建脚本 | 新增必填 `--legal-dir` 并传递给 payload | 构建命令需带新参数 | 否 |
| `work/installer/test_installed.py`、`run_installer_qa.py` | 安装验收脚本 | 版本断言 2.0.3；新增页面合规/关于/法律文档/许可文件检查 | 测试脚本 | 否 |
| `work/installer/使用说明.txt`、`构建说明.md` | 说明文档 | 更新为 2.0.3 合规声明、构建参数（`--legal-dir`）与安装结构 | 否 | 否 |
| `.gitignore` | 仓库卫生 | 沿用并补充构建/数据/临时输出忽略项 | 否 | 否 |

## 四、数据与发布产物（不在 Git 仓库内）

| 产物 | 路径（本机） | 说明 |
|---|---|---|
| 2.0.3 安装包 | `.../outputs/GitHub发布/2.0.3-发布候选/法律法规库-2.0.3-Windows-x64-安装包.exe` / `outputs/GitHub发布/2.0.3-发布候选/` | SHA-256 `6ec85c28bc31033bb7a493a20f44296e1d2ead0c99b9a46387a01eba0f9131d4` |
| 校验/说明/源码包 | `outputs/GitHub发布/2.0.3-发布候选/` | 已上传至 GitHub Release v2.0.3 |
| Git 提交 | `compliance/2.0.3` 推送至 `origin/main` | 已推送（2026-12-16） |
| GitHub Release 2.0.3 | https://github.com/2361025371-wq/law-library/releases/tag/v2.0.3 | 已发布，6 个附件已上传 |

## 五、未变更说明

- 数据内容未变：仍是脱敏 v3 数据库与 540 件指导案例来源文件，数据库 SHA-256 与 2.0.2 相同。
- 原有接口路径、工具名称、参数、安装目录标识（`NationalLaws`）、MCP 服务名（`national-laws-local`）与核心检索 SQL 未变。
- 未修改 Git 历史，未删除或覆盖已公开的 2.0.2 安装包与 Release。
- 未添加开源许可证；未删除原始未脱敏数据或映射表。
