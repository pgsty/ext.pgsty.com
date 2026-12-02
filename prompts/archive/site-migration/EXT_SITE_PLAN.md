# ext.pgsty.com 执行方案：PGSTY 第一方扩展文档站

> 已归档。建站和本地文档迁移已交付，当前维护与验证入口见[站点 README](../../../README.md)。下文是建站时的原始材料。

> 立项记录（2026-12-01）。当时需求已确认，随后按此规格完成建站与本地迁移。
> 本文件是执行规格（spec）。配套提示词见 `EXT_SITE_PROMPT.md`。

---

## 0. 已确认的决定

| # | 决定 | 说明 |
|---|---|---|
| D1 | 新站直接占用 `https://ext.pgsty.com/` | 现有 PGEXT.CLOUD 静态目录（`~/build/pgext.cloud`，baseURL 同为 ext.pgsty.com，638 个扩展页）让出域名。目录的迁移、重定向不在本任务内，见 §9。 |
| D2 | 本地目录 `/Users/vonng/myext/ext.pgsty.com`，独立 Git 仓库 | 计划的远程仓库 `pgsty/ext.pgsty.com`（与 `vchord.pgsty.com`、`mooncake.pgsty.com` 同名规则）。注意 `pgsty/ext` 是旧的 Next.js 目录站（`~/pgsty/legacy-ext`），不要复用。Codex 不创建远程、不推送。 |
| D3 | 完整收录 `acdat`、`pgs3`、`opencc`（pg_opencc）三个独立扩展 | 用户文档全部迁入新站，中英双语。 |
| D4 | vchord 系列、Mooncake 系列只收录介绍卡片和外链 | 不迁移文档，不复制 Release Note。外链指向各自站点对应的文档页。 |
| D5 | 工程类内部文档放到新站的 `/spec/` 栏目 | 设计、决策、踩坑、存储 schema、API 映射、验收证据、性能报告整篇迁到 `/spec/<slug>/`，与面向用户的 `/docs/` 分开。只出英文版，中文侧只有栏目首页（§3.6）。 |
| D6 | 仓库保留：精简 README + CHANGELOG | 另外保留 LICENSE / NOTICE / AGENTS.md / pgs3 的 `SKILL.md` / pg_opencc 的 `vendor/README.md`（溯源记录）/ 测试目录自带的 README。`docs/` 目录整体移除，仓库里不再放文档。 |
| D7 | Release 栏目按扩展分节 | `/release/` 总表 + `/release/<slug>/` 每个扩展一节；从 tag、提交记录、CHANGELOG、GitHub Release 还原历史版本说明，每个 tag 一篇。 |
| D8 | Blog 只建默认栏目 | `/blog/` 一个栏目，放一篇简短的开站文章。 |
| D9 | `gb18030_2022` 暂不上站 | 未正式发布。站点为它这类新扩展预留模板和清单（§6），发布时按清单接入。 |

---

## 1. 现状（调研事实）

### 1.1 三个扩展

`main` 的 HEAD 均等于最新 tag，没有未发布的工作，文档描述的就是这三个版本。

| | acdat | pgs3 | opencc |
|---|---|---|---|
| 仓库 | `pgsty/acdat`（`myext/acdat`） | `pgsty/pgs3`（`myext/pgs3`） | `pgsty/pg_opencc`（`myext/pg_opencc`） |
| SQL 扩展名 / schema | `acdat` / 固定 `acdat` | `pgs3` | `opencc` / 固定 `opencc` |
| 当前版本 | 0.1.1（2026-09-03） | 0.1.2（2026-11-26） | 0.1.0（2026-11-06） |
| 语言 / 构建 | C + PGXS，PGXN 分发 | Rust + pgrx 0.20.1 | C/C++ + PGXS，静态链接 vendored OpenCC 1.4.2 |
| 许可证 | Apache-2.0（0.1.1 起；0.1.0 为 BSD 风格的 PostgreSQL 式许可；0.0.x 无 LICENSE 文件） | Apache-2.0 | Apache-2.0（捆绑 OpenCC Apache-2.0、marisa-trie BSD-2/LGPL、darts-clone BSD-2） |
| CI 测试的 PG 版本 | 14–18 | 17、18、19（16 尽力支持） | 14–18 |
| Pigsty 包（pgext 目录） | 15–19 | 17–19 | 15–19（包名 `pg_opencc_$v`） |
| 状态 | 稳定 | **早期 alpha**，小对象性能和 10 万对象 Fork 未达标 | 首版 |

注意：Pigsty 有 PG19 包，不等于上游测过 PG19。文档写“CI 测试范围”和“可用的软件包”两件事，不要合并成一句“支持 15–19”。

### 1.2 现有文档清单与去向

**acdat**（约 1,900 行，英文）

| 源文件 | 去向 |
|---|---|
| `README.md`（228 行） | 内容拆入站点；仓库 README 重写为精简版 |
| `docs/USAGE.md`（1,017 行，17 节） | 站点，按 §3.2 拆页 |
| `docs/CHANGELOG.md` | 移到仓库根目录 `CHANGELOG.md`（与 pg_opencc 一致），保留 |
| `docs/PERFORMANCE.md`（478 行） | 全文 → `/spec/acdat/performance/`；`/docs/acdat/operations` 摘取“场景建议”“并行 `matches` 规划陷阱”等用户相关结论，链接到 spec 页 |
| `docs/BENCHMARK.md`（128 行） | 全文 → `/spec/acdat/benchmark/` |
| `META.json` 的 `"docfile": "docs/USAGE.md"` | 改为 `README.md`，否则 PGXN 元数据校验会失败 |

**pgs3**（约 4,800 行；`getting-started.md`、`usage.md` 是中文，其余英文）

| 源文件 | 去向 |
|---|---|
| `README.md`（255 行） | 内容拆入站点；仓库 README 重写为精简版 |
| `docs/getting-started.md`（中文） | 站点 Getting Started（补英文版） |
| `docs/usage.md`（中文） | 站点 Usage（补英文版） |
| `docs/operations.md` | `/docs/pgs3/operations`；其中“Executable reliability gates”一节是开发者测试说明，移入 `/spec/pgs3/acceptance/` |
| `docs/guc.md` | `/docs/pgs3/reference/configuration`（GUC 唯一定义处） |
| `docs/known-limitations.md` | `/docs/pgs3/limits`；“Evidence checkpoint”“How to retire a limitation”两节移入 `/spec/pgs3/acceptance/` |
| `docs/design.md` | 全文 → `/spec/pgs3/design/`；`/docs/pgs3/architecture` 写面向用户的概要并链接 spec |
| `docs/api-sql-mapping.md` | 全文 → `/spec/pgs3/api-sql-mapping/`；`/docs/pgs3/reference/s3-compatibility` 摘出“支持哪些 S3 API”“SQLSTATE → S3 错误码映射” |
| `docs/decisions.md`、`docs/pitfalls.md`、`docs/schema.md`、`docs/acceptance.md`、`docs/perf.md` | 全文 → `/spec/pgs3/` 下同名页面 |
| `SKILL.md` | 保留在仓库，文内链接改指站点 |
| `tests/ceph/README.md` | 保留（测试工具说明） |
| `Cargo.toml` `homepage` | 改为 `https://ext.pgsty.com/docs/pgs3/` |
| 无 CHANGELOG | 新建精简 `CHANGELOG.md`（4 个版本，各一段，链接站点 Release Note） |

**pg_opencc**（README 220 行）

| 源文件 | 去向 |
|---|---|
| `README.md` | 站点，按 §3.4 拆页；仓库 README 重写为精简版 |
| `CHANGELOG.md` | 保留 |
| `vendor/README.md`、`vendor/opencc/**` | 不动（溯源记录、上游代码） |
| `AGENTS.md`（已跟踪） | 补一行：用户文档在 `ext.pgsty.com` 仓库的 `content/docs/opencc/` |

### 1.3 Tag 与发布记录

| 扩展 | Tag | Tag 日期 | GitHub Release | 主要依据 |
|---|---|---|---|---|
| acdat | v0.0.1 | 2022-05-19 | 无 | 提交 95f812c..c4659dd：PG14 原型，bytea 存字典、字节级失配链接、一遍扫描 contains、基础回归测试 |
| acdat | v0.0.2 | 2024-09-12 | 无 | 提交 d1ddb33..1678b3c：适配 PG16，字典内存替换数据，确定性最左替换，重叠/顺序测试，校验编译字典偏移 |
| acdat | v0.1.0 | 2026-08-22 | 无 | `CHANGELOG` 0.1.0 节 + 提交 fc11154..c14865b：重建为带类型的 C/PGXS 扩展 |
| acdat | v0.1.1 | 2026-09-03 | 有 | `CHANGELOG` 0.1.1 节 + Release 正文（PGXN zip 及 SHA-256、改为 Apache-2.0）。注意：提交 94dd6d8 的提交信息写的是“release acdat 0.2.0”，这个版本号在发布前被改回 0.1.1，**不存在 0.2.0**，不要写 0.2.0 的说明 |
| acdat | benchmark-data-2018 | 2026-08-24 | 有（数据集） | 不是扩展版本。是 2018 年 Go 库 `Vonng/ac`（`origin/master`，与 main 没有共同祖先）的基准数据。写进 `/release/acdat/` 栏目首页的“历史”段落，不单独成篇 |
| pgs3 | v0.0.1 | 2026-09-03 | 有 | 首个公开源码版；扩展目录版本已是 0.1.1；新增中文文档 |
| pgs3 | v0.1.0 | 2026-09-03 | 有 | 项目整理（Apache-2.0 正文、Cargo 元数据、README），S3/SQL 语义无变化 |
| pgs3 | v0.1.1 | 2026-09-03 | 有 | 项目版本、Cargo 版本、扩展目录版本统一为 0.1.1；取代 v0.1.0；运行时无变化 |
| pgs3 | v0.1.2 | 2026-11-26 | 有 | 支持 PG19，pgrx 0.20.1，Rust 1.99.1+，升级脚本 |
| opencc | v0.1.0 | 2026-11-06 | 有 | 首版。Release 正文 + CHANGELOG；PG14 生成列依赖修复属于发布前提交，并入本篇 |

用 `gh release view <tag> -R pgsty/<repo>` 读取 Release 正文（`gh release list` 当前返回 401，`view` 可用）。日期用 annotated tag 的 creatordate：`git for-each-ref --format='%(refname:short) %(creatordate:short)' refs/tags`。

### 1.4 姊妹站的技术栈（直接沿用）

- Hugo Extended 0.168.0+、Go 1.27.4（`go.mod`）、`github.com/pgsty/oink v1.8.0`，始终以 `GOWORK=off HUGO_MODULE_WORKSPACE=off` 运行。
- `Makefile`：`dev` / `build` / `check` / `sync-download`；`check` = `go mod verify` + 带 `--printPathWarnings --printI18nWarnings` 的构建 + `bin/check_internal_links.py`（0 个缺失目标、0 个缺失锚点）。
- `data/home/{en,zh}.yaml` 声明式首页；`layouts/_shortcodes/{bg,os,pgver}.html` 供下载矩阵使用；`bin/sync_download.py` 从 `~/build/pgext.cloud/content/e/<ext>.md` 同步包矩阵。
- 以 `vchord.pgsty.com` 为模板（它最新，Release 写法也最完整）。写作规范照搬它的 `AGENTS.md` §3。
- OINK 自带 `release-card`、`release-assets`、`cards`、`steps`、`fields` 等短代码，首页 section 有 hero / metrics / capabilities / cards / steps / faq / cta / timeline 等。不要把 OINK 模板复制进 `layouts/`。

---

## 2. 站点定位与命名

- 站名：英文 **PGSTY Extensions**，中文 **PGSTY 扩展**；首页大标题 `PGSTY EXTENSIONS`（与 `PGSTY VCHORD`、`PGSTY MOONCAKE` 并列）。
- 一句话定位：PGSTY 从头开发并维护的 PostgreSQL 扩展，以及 PGSTY 接手维护的扩展系列的入口。
- 读者：评估是否采用的人，以及照着执行任务的 Agent（与姊妹站一致）。
- 文档版权：CC BY 4.0；代码许可证各自声明。

---

## 3. 信息架构

### 3.1 URL 结构

```text
/                          首页（data/home）
/docs/                     文档总览（sidebar_root_for: self）
/docs/acdat/               acdat 文档
/docs/pgs3/                pgs3 文档
/docs/opencc/              opencc 文档
/docs/about/               维护与支持政策、许可证、致谢
/release/                  全部 Release Note 总表（blog_index: table）
/release/acdat/            acdat 发布栏目（含“历史”段落）
/release/acdat/0.1.1/      单篇说明，文件名即版本号
/release/pgs3/  /release/opencc/
/blog/                     博客默认栏目
/download/                 三个扩展的包可用性矩阵（同步自 pgext）
/spec/                     内部工程文档总览（sidebar_root_for: self）
/spec/acdat/               acdat：performance、benchmark
/spec/pgs3/                pgs3：design、decisions、pitfalls、schema、api-sql-mapping、acceptance、perf
```

中文页面在 `/zh/` 前缀下，文件以 `.zh.md` 配对。

**slug 规则**：取 `CREATE EXTENSION` 用的 SQL 扩展名（所以是 `opencc` 而不是 `pg_opencc`）。显示名写成 “pg_opencc（`opencc`）”，第一次出现时说清两者关系。

**保留前缀**：新站不使用以下路径（及其 `/zh/` 版本），留给部署层把旧目录链接 301 到 `pgext.cloud`：
`/e/` `/ext/` `/list/` `/categories/` `/os/` `/repo/` `/repos/` `/pig/` `/licenses/` `/languages/`。

### 3.2 acdat 文档页

| 页面 | 来源 |
|---|---|
| `_index`：概览（做什么、什么时候用、什么时候别用、工作原理一段） | README “What it is for”，USAGE §1、§3 |
| `getting-started`：安装 + 第一个字典 + 第一次匹配 | USAGE §2、§4，README “Quick start”，`examples/demo.sql` |
| `usage/dictionaries`：编译字典、托管字典的发布/激活/回滚/退役 | USAGE §5、§10，README “Managed dictionaries” |
| `usage/matching`：contains / matches、bytea 扫描、文本与 Unicode 比较语义 | USAGE §6、§8、§9 |
| `usage/replacement`：字面替换 | USAGE §7 |
| `usage/scanning-tables`：扫描业务表 | USAGE §11 |
| `usage/machines`：检查、导入导出、指纹 | USAGE §12 |
| `operations`：权限、备份/恢复/复制、性能与生产建议、常见错误（错误信息原文照录） | USAGE §13–16，README “Safety and lifecycle”，`docs/PERFORMANCE.md` 的用户结论 |
| `reference`：全部 SQL 函数、类型、视图，用 `{.fields}` 表 | USAGE §17，以 `sql/acdat--0.1.1.sql` 为准 |

### 3.3 pgs3 文档页

| 页面 | 来源 |
|---|---|
| `_index`：概览，alpha 状态说一次（一个 `[!WARNING]`），能力表 | README “Why / Capability overview / Architecture” |
| `getting-started` | `docs/getting-started.md`（中文 → 补英文） |
| `installation`：包安装、源码构建、preload、升级 | README “Build and install”，pgext 目录 |
| `usage/clients`：环境变量、AWS CLI、rclone、boto3、s3fs、DuckDB httpfs | `docs/usage.md` §2–7 |
| `usage/sql`：pgs3 专属 SQL（restore、fork 等） | `docs/usage.md` §8 |
| `usage/tenants`：租户、访问密钥、角色映射、RLS | `docs/usage.md` §9，README “Security model” |
| `operations`：部署形态、预检、nginx TLS、主备路由、备份恢复、监控、autovacuum、配置变更、故障预案、升级回滚 | `docs/operations.md`（去掉 reliability gates） |
| `architecture`：请求生命周期、存储路径、并发、备库行为（用户需要知道的程度） | `docs/design.md` 摘要，链接 `/spec/pgs3/design/` |
| `reference/configuration`：所有 GUC | `docs/guc.md` |
| `reference/s3-compatibility`：支持的 API、错误码映射、不支持项 | `docs/api-sql-mapping.md` 摘要，链接 `/spec/pgs3/api-sql-mapping/` |
| `limits` | `docs/known-limitations.md`（用户部分） |

### 3.4 opencc 文档页

| 页面 | 来源 |
|---|---|
| `_index`：概览（简繁、地区用字、词汇转换；`IMMUTABLE` 的意义） | README 开头 |
| `installation`：pig 安装、EL/Debian PGDG 源码构建、UTF8 数据库要求 | README “Install”“How the build works” |
| `usage`：`convert` 与按配置的包装函数、`localize`、`detect`/`script_stats`、`explain`/`ambiguities`/`candidates`、生成列与 `dependents()` | README “Functions”“Behavior to know” |
| `reference`：函数、`opencc.configs`/`opencc.routes` 视图、`opencc.preload` 设置 | 以 `sql/` 安装脚本为准 |

### 3.5 共享页面

- `/docs/_index`：三张扩展卡片（版本 + 一句话）；“扩展系列”区块六张外链卡片（vchord、vchord_bm25、pg_tokenizer → `vchord.pgsty.com/docs/{vchord,bm25,tokenizer}/`；pg_mooncake、moonlink、duckdb_mooncake → `mooncake.pgsty.com` 对应页面），外链卡片**不写版本号**，避免与对方站点不同步；About 区块。
- `/docs/about/`：维护与支持政策（PGSTY 维护、问题反馈渠道、版本策略）、许可证、致谢（OpenCC 及其依赖；acdat 源自 2018 年 Go 库 `Vonng/ac`）。
- `/download/`：改写 `bin/sync_download.py`，`EXTENSIONS = ("acdat", "pgs3", "opencc")`。目录里的内部链接改成指向 `https://pgext.cloud/...` 的绝对链接，因为这些路径在新站上不存在。
- `/blog/`：一篇开站文章，中英双语，作者 `vonng`。只陈述事实：这个站收录什么、文档从仓库迁来、Release Note 在哪里。

### 3.6 `/spec/` 栏目

`/docs/` 写给使用者，`/spec/` 写给维护者和改代码的 Agent：设计理由、决策记录、踩坑、存储格式、验收证据、性能报告。

- **结构**：`content/spec/_index.{md,zh.md}`（`type: docs`、`sidebar_root_for: self`），每个扩展一个子栏目 `content/spec/<slug>/_index.md`，下面每个源文件一页。只有 acdat 和 pgs3 有 spec；opencc 目前没有，不建空栏目。
- **语言**：只出英文。中文侧只建 `content/spec/_index.zh.md` 一页，用中文说明这个栏目的用途，并列出各篇英文页面的链接。英文页面不设 `.zh.md` 配对，所以不适用 §8.2 的配对要求。
- **迁移方式**：整篇搬运，保留原有章节和内容，**不按用户文档规范改写，也不删减**。只做这几件事：
  - 加 front matter（`title`、`description`、`weight`），加 `source_link` 字段，指向原文件在 tag 上的地址，例如 `https://github.com/pgsty/pgs3/blob/v0.1.2/docs/decisions.md`。迁出仓库会丢掉文件的 Git 历史，这个字段用来追溯来源。
  - 把一级标题移到 `title` 里；callout 改成 OINK 写法（`> [!NOTE]` 等）。
  - 链接改写：spec 之间、spec 到 docs 的链接改成站内链接；指向仓库源码、脚本、测试的相对链接，改成 tag 上的 GitHub 绝对链接。
  - 只针对 `docs/` 中已迁走章节做的小幅合并（§1.2 中 pgs3 `acceptance` 的两处并入），在页面里用小节标题标明各段来源。
- **与 `/docs/` 的分工**：同一事实只在一处定义。GUC 的定义在 `/docs/pgs3/reference/configuration`，spec 里提到 GUC 时链接过去；设计理由写在 spec，用户文档只写结论并链接到 spec。
- **时效**：spec 描述的是当前发布版本。页面顶部写一行 `Applies to pgs3 0.1.2.`（或对应扩展和版本）。以后发版改动了设计或验收证据，要同步更新 spec，这一条写进站点 AGENTS.md。

---

## 4. Release 栏目规格

- `content/release/_index.{md,zh.md}`：`type: blog`、`blog_index: table`、`sidebar_root_for: self`，cascade `type: blog`。列出所有扩展的全部版本。
- `content/release/<slug>/_index.{md,zh.md}`：每个扩展一节；首页写版本策略、升级方式；acdat 加“历史”段落（2018 Go 库 → 2022 PG14 原型 → 2024 PG16 → 2026 重建）。
- 单篇：`content/release/<slug>/<version>.{md,zh.md}`，例如 `release/acdat/0.1.1.md`。先读 OINK 的 `layouts/_partials/release/meta.html`，确认 `release-card` 读取哪些 front matter 字段，然后统一填写：

```yaml
title: "acdat 0.1.1: <一句话主题>"
date: 2026-09-03            # annotated tag 的 creatordate
description: "<一句话>"
authors: ["vonng"]
tags: ["acdat"]
release_url: "https://github.com/pgsty/acdat/releases/tag/v0.1.1"
# 没有 GitHub Release 时，改指 tag 树：https://github.com/pgsty/acdat/tree/v0.0.1
```

- 正文结构参照 `vchord.pgsty.com/content/release/vchord-1.5.0.md`：开头一段（版本、PG 范围、产物）→ `{{< release-card >}}` → Changes 表 → 重点小节 → Upgrade notes（`ALTER EXTENSION ... UPDATE` 的确切写法）→ Compatibility → Verification。原型版本（acdat 0.0.x）只写开头一段 + Changes 表。
- **pgs3 的版本号**：v0.0.1、v0.1.0 两篇必须在开头说明“GitHub 项目版本号与扩展目录版本（0.1.1）不一致，SQL 与运行时和 v0.1.1 相同”，免得读者以为 SQL 有差异。
- **事实来源**：只用 tag 上的代码、SQL 安装/升级脚本、CHANGELOG、GitHub Release 正文、提交 diff。不编造数字；引用的数字（如 195/195 Ceph 用例、PGXN zip 的 SHA-256）要能在来源中找到原文。
- 校验依据的链接规则：Release Note 链接 tag 上的原文件（如 `https://github.com/pgsty/pgs3/blob/v0.1.2/docs/acceptance.md`），因为站内 `/spec/` 只反映当前版本，而 tag 上的文件不会变，仓库移除 `docs/` 后依然有效。`/docs/` 页面引用当前版本的证据时，链接站内 `/spec/` 页面。

---

## 5. 站点工程规格

1. **脚手架**：从 `vchord.pgsty.com` 复制 `Makefile`（检查目录改为 `/tmp/ext-check-public`）、`go.mod`（module `github.com/pgsty/ext.pgsty.com`）/ `go.sum`、`bin/check_internal_links.py`、`bin/sync_download.py`（改写）、`layouts/_shortcodes/{bg,os,pgver}.html`、`layouts/_partials/landing/*`（只在首页确实用到时）、`.gitignore`、`.github/workflows/check.yml`、`LICENSE`（CC BY 4.0）。`content/`、`static/`、`data/` 全部重写，不要带入 vchord 的内容或图片。
2. **hugo.yaml**：基于 vchord 的配置，修改以下项：
   - `baseURL: https://ext.pgsty.com/`，标题与描述按 §2。
   - 删除 `upstream_*` 默认值和 `upstream_source` cascade（本站内容不是从上游文档改编的）。
   - `services.googleAnalytics` 留空，加注释 `TODO: new GA4 stream`（原 ext.pgsty.com 的 GA 流属于 PGEXT 目录，不复用）。
   - 主菜单：Docs（子项 acdat / pgs3 / opencc / About）、Download、Blog、Release、Spec（子项 acdat / pgs3）、GitHub（`https://github.com/pgsty`）。中英文两套；中文菜单的 Spec 只指向 `/zh/spec/` 栏目首页。
   - 命令面板：每个扩展的 Getting Started 和 Reference，加上 Download、Release。
   - `params.github_repo: https://github.com/pgsty/ext.pgsty.com`；不设 `github_project_repo`（多项目站），或按页 front matter 覆盖，以 OINK 支持的方式为准。
3. **首页** `data/home/{en,zh}.yaml`：
   - `hero`：eyebrow “PostgreSQL extensions built and maintained by PGSTY”；标题 `PGSTY EXTENSIONS`；note 写 `acdat 0.1.1 · pgs3 0.1.2 · opencc 0.1.0 · Apache-2.0`；按钮：Docs / Download / Release。不做架构图；如果 OINK 的 hero 必须有图，就做一张简单的 SVG。
   - `cards`（key `extensions`）：三个独立扩展，meta 写版本和 CI 测试的 PG 范围。
   - `capabilities`：每个扩展一项，代码示例取自已实际执行过的文档示例（§8）。
   - `cards`（key `suites`）：vchord 系列、Mooncake 系列的六个组件，外链，无版本号。
   - `steps`：`pig repo add pgsql -u` → `pig ext add acdat pgs3 opencc` → `CREATE EXTENSION`（pgs3 需要 preload，照实写）。
   - `faq`：谁在维护、版本与兼容性策略、许可证、怎么报告问题、为什么旧的 ext.pgsty.com 目录去了 pgext.cloud（一句话 + 链接）。
   - `cta`。
4. **Logo / favicon**：做一个简洁的 SVG 字标放在 `static/img/`，并在最终报告中注明“占位，待替换”。
5. **AGENTS.md**（新站，英文，`CLAUDE.md` 只写 `@AGENTS.md`）：使命与身份、硬性规则（照搬 vchord §2，构建目录改名）、写作规范（照搬 vchord §3，把参考页换成本站的两页）、`/spec/` 规则（§3.6：只出英文、整篇搬运、发版时同步更新）、§6 的接入清单、事实来源规则（以各扩展已发布 tag 为准）、保留前缀列表。
6. **README.md**：站点结构表、本地开发命令、许可证。

---

## 6. 为后续扩展预留

不做额外的注册表或生成器，用 Hugo archetype 加一份清单：

- `archetypes/extension/`（目录型 archetype）：`_index.md`、`_index.zh.md`、`getting-started.{md,zh.md}`、`usage/_index.{md,zh.md}`、`reference.{md,zh.md}`，front matter 和章节骨架按 §3 的页面结构。用法：`hugo new content --kind extension docs/<slug>`。
- `archetypes/release.md`：§4 的 front matter 模板。
- `AGENTS.md` 中的“Adding an extension”清单：
  1. `hugo new content --kind extension docs/<slug>`，补齐中英文。
  2. `content/release/<slug>/_index.{md,zh.md}` 加首篇 Release Note。
  3. `hugo.yaml` 中英文菜单和命令面板各加一项。
  4. `data/home/{en,zh}.yaml` 的 `extensions` 卡片、`capabilities`、hero note。
  5. `/docs/_index` 卡片。
  6. `bin/sync_download.py` 的 `EXTENSIONS`，然后 `make sync-download`。
  7. 如果有内部工程文档：建 `content/spec/<slug>/`，在 `/zh/spec/` 首页的列表里加链接，在 Spec 菜单里加子项。
  8. 扩展仓库：README 精简并链接站点，`docs/` 全部迁出。
  9. `make check`。
- 菜单权重：扩展按 10、20、30… 递增，About 固定 90。

---

## 7. 扩展仓库清理（站点 `make check` 通过后再做）

每个仓库一个本地提交，**不推送、不打 tag**：

1. 确认 `docs/` 下每个文件的每个二级标题都已在站点 `/docs/` 或 `/spec/` 中有对应位置（§8.9），然后 `git rm -r docs/`。acdat 的 `docs/CHANGELOG.md` 例外，用 `git mv` 移到根目录。
2. pg_opencc 没有 `docs/`，只重写 README。
3. 重写 README（统一用英文），控制在 60–100 行：徽章、一段定位、状态（pgs3 alpha）、安装（pig + 源码构建一行）、最小示例、链接（Docs `https://ext.pgsty.com/docs/<slug>/`、Release `https://ext.pgsty.com/release/<slug>/`，有 spec 的再加 Spec `https://ext.pgsty.com/spec/<slug>/`）、许可证。
4. CHANGELOG：acdat 移到根目录；pgs3 新建；三者每个版本保留简短条目，末尾链接站点 Release Note。
5. acdat `META.json` 的 `docfile` → `README.md`；pgs3 `Cargo.toml` 的 `homepage` → 站点；pgs3 `SKILL.md`、pg_opencc `AGENTS.md` 更新链接。
6. 全仓库搜索残留的 `docs/` 链接（`grep -rn "docs/" --include=*.md --include=*.json --include=*.toml`，排除 `vendor/`、`target/`、`build/`），逐个处理。
7. 运行各仓库不依赖数据库的快速检查：acdat 的 PGXN 元数据校验（见 `.github/workflows/ci.yml`）、pgs3 的 `make fmt-check` 和静态检查目标、pg_opencc 的 `make`。改的是文档，测试不应受影响；如果失败，报告而不是绕过。
8. **不要动**：`acdat/AGENTS.md`、`pgs3/AGENTS.md`（未跟踪，是用户正在写的文件）；`gb18030_2022/` 的未提交改动；`vendor/` 目录。

---

## 8. 验收标准

1. 站点 `make check` 通过：0 个缺失内部目标、0 个缺失锚点；构建没有新的路径或 i18n 警告。
2. `/docs/`、`/release/`、`/blog/`、首页和 `/download/` 的每个英文页都有对应中文页，标题 ID、顺序、`weight`、`aliases` 一致。中文是中文技术写作，不是逐句翻译。`/spec/` 只出英文，例外见 §3.6。
3. 文档描述的是已发布 tag 上的行为。函数签名、默认值、GUC、错误信息以 SQL 安装脚本、源码和测试为准，不以旧 README 为准。新旧来源有冲突时，以代码为准，并在最终报告中列出差异。
4. 示例能按顺序执行：acdat 和 opencc 的全部 SQL 示例在本机或家庭实验室节点上，用对应 tag 构建出的扩展实际跑一遍（PG17/18 均可）。pgs3 至少跑通 Getting Started 全流程；跑不了的客户端示例，与仓库 `tests/` 中的对应用例核对，并在报告中写明哪些示例实际执行过、哪些只做了核对。
5. 每个 tag 都有中英文 Release Note（acdat 4 篇，pgs3 4 篇，opencc 1 篇，共 18 个文件），每条变更都能追溯到提交、CHANGELOG 或 Release 正文。不出现 0.2.0。
6. 站点不使用 §3.1 的保留前缀。
7. 扩展仓库 README 里每个指向站点的链接，在 `public/` 构建产物中都能找到对应页面（写个小脚本核对）。
8. 两个 Git 仓库（新站，以及每个扩展仓库）的工作区干净；暂存列表里没有构建产物、`public/`、`resources/` 或大文件。
9. 内容不丢失：写个脚本列出三个仓库 README 和 `docs/*.md` 的全部二级标题，逐条对应到站点页面（`/docs/` 或 `/spec/` 的某页某节），没有落点的必须在报告里说明是有意删除及原因。`/spec/` 页面与源文件相比，除 §3.6 允许的改动外，正文应当一致。

---

## 9. 不在本任务范围内（由用户或单独的会话处理）

- **PGEXT 目录让出域名**：`~/build/pgext.cloud` 的 `baseURL` 和 GA 配置；部署层（CDN / nginx）把 §3.1 保留前缀 301 到 `https://pgext.cloud$request_uri`。实测 `pgext.cloud/e/acdat/` 已能 301 到 `/ext/acdat`，路径兼容。Pigsty 各站对 ext.pgsty.com 的引用约 6 处，重定向生效后可以不改。
- **全局说明**：`~/.claude/CLAUDE.md` 项目表中 PGEXT 那一行写的是 `ext.pgsty.com`，需要更新。
- **pgext 目录条目**（`pgsty/pgext` 的扩展说明）：给 acdat / pgs3 / opencc 加文档链接。
- **姊妹站互链**：vchord / mooncake 站页脚或 About 页加一条指向 ext.pgsty.com 的链接。
- 创建 GitHub 仓库、推送、DNS 与部署。
- 允许 Codex 顺手更新 `myext/AGENTS.md` 的“独立扩展”表：加文档链接，把“计划使用 ext.pgsty.com”改为现状（该目录不是 Git 仓库，改动很小）。

---

## 10. 执行顺序

| 阶段 | 内容 | 完成标志 |
|---|---|---|
| P1 | 脚手架：复制模板、`hugo.yaml`、空栏目、AGENTS/README、archetype | `make check` 通过（空站） |
| P2 | 三个扩展的英文文档，事实核对，示例执行 | 英文页齐全，示例执行记录 |
| P2b | `/spec/` 栏目：acdat 2 篇、pgs3 7 篇整篇迁移，中文栏目首页 | 标题对照表（§8.9），`make check` 通过 |
| P3 | 中文文档（`/docs/`） | 页面成对，`make check` 通过 |
| P4 | Release 栏目：18 个文件，外加栏目首页 | 每个 tag 有中英文说明 |
| P5 | 首页、Docs 总览、About、Download 同步、开站博客 | `make check` 通过，本地 `make dev` 目测首页和三种主题 |
| P6 | 新站仓库首次提交（本地） | 工作区干净 |
| P7 | 三个扩展仓库清理并各自提交（本地） | §8.7、§8.8 通过 |
| P8 | 最终报告 | 见提示词 |
