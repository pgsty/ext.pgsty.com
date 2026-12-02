# ext.pgsty.com 建站与文档迁移执行方案

> 已归档。建站和本地文档迁移已交付，当前维护与验证入口见[站点 README](../../../README.md)。下文是建站时的原始材料。

## 给 Codex 的任务

在 `/Users/vonng/myext` 工作，按本方案交付一个独立的 Hugo / Oink 文档站，目录为 `/Users/vonng/myext/ext.pgsty.com`。英文站名用 **PGSTY Extensions**，中文用 **PGSTY 扩展**。读者应能从扩展名或用途出发，找到手册、版本历史和源码。本站承接三个独立扩展的完整用户文档，也为具有专题站的项目提供入口。

先读工作区和相关仓库的 `AGENTS.md`，检查工作树，保留用户已有改动。两个专题站用作只读参考。下面的版本和来源核对截至 2026-12-01，执行时复核新增的 tag 与公开 Release。

## 站点栏目与首页

沿用两个专题站的 Hugo Extended、Go Modules 和 Oink。两个站的 `go.mod` 均固定 `github.com/pgsty/oink v1.8.0`。复用语言切换、搜索、移动导航、文档侧栏、博客、页脚以及 `make dev`、`make check` 的约定。英文从 `/` 访问，简体中文从 `/zh/` 访问，同一页的文件名为 `_index.md` 与 `_index.zh.md` 或相应的文章文件名。新站从自己的仓库独立构建。[Vchord 站点](https://vchord.pgsty.com/) · [Mooncake 站点](https://mooncake.pgsty.com/)

| 入口 | 读者看到什么 | 内容如何维护 |
| --- | --- | --- |
| `/` | 站点定位，三个独立扩展的用途卡片，两个专题系列，最近发布 | 用 Oink 首页组件和本站自己的配色。首屏入口为文档和发布记录。卡片直接到相关手册，最近发布取自本站版本页 |
| `/docs/` | 按扩展浏览。三个独立扩展有完整手册，六个专题组件有简明介绍 | 每项一个 `content/docs/<id>/` section。完整手册有自己的侧栏，介绍页给出组件职责、与同系列的关系、专题深链和维护仓库 |
| `/blog/` | PGSTY 关于这些扩展的文章 | 使用 Oink 默认博客列表，有合适原文再收录，保留作者、日期与出处。首版允许只有栏目首页 |
| `/release/` | 各项目的发布入口，以及按实际发布时间倒序排列的本站版本记录 | 每项有 `/release/<id>/`。三个独立扩展各自列出版本页，例如 `/release/pgs3/0.1.2/`。专题组件的入口给出专题站发布记录和该组件的 GitHub Releases |

首页上，acdat 回答“怎样用一份词典扫描整段文本”，pgs3 回答“怎样用 S3 客户端读写库内对象”，pg_opencc 回答“怎样在 SQL 里做中文简繁与地区用词转换”。两组专题卡分别介绍向量与全文检索、实时列存与 Iceberg。参考专题站的视觉层次、卡片和响应式布局，正文和图像围绕这些任务组织。

统一使用仓库短名作 `<id>`，包括下划线。把名称、用途、所属系列、仓库和专题链接集中在扩展 section 的首页元数据，目录由 Hugo 枚举。双语正文分别维护。后续增加项目时，新增文档 section 和发布 section，填写元数据即可进入索引。首页精选可以用权重调整。需要动态卡片时，用项目级 partial 读取这些页面，沿用 Oink 的卡片样式。在新站 README 里用一个现有扩展示范新增流程。

## 首批收录与文档来源

| 项目 | 迁移来源 | 站内应覆盖的内容 |
| --- | --- | --- |
| `acdat` | 根 README，`docs/USAGE.md`、`BENCHMARK.md`、`PERFORMANCE.md`、`CHANGELOG.md`，以及可运行的 `examples/demo.sql` | 安装与示例，text/bytea 词典编译、匹配与替换，Unicode 和重叠语义，词典发布、回退与权限，备份及升级，API，基准方法和结果。保留 Go 历史语料的出处、修订号和测量条件。变更记录进入 Release。[原始手册](https://github.com/pgsty/acdat/tree/v0.1.1/docs) |
| `pgs3` | 根 README 及 `docs/` 的 12 篇，包括已有的中文快速上手和使用说明 | 快速上手与客户端、S3 API 到 SQL 的映射、表结构、GUC、运维、架构与决策、工程注意事项、性能、验收和限制。保留 early alpha 定位、小对象性能及大规模 Fork 的实测边界，区分历史测试环境与当前版本。核查旧文里的本地 `artifacts/` 引用，能公开验证的给出出处，其余用测试条件、已记录结果和复现入口说明。[原始手册](https://github.com/pgsty/pgs3/tree/v0.1.2/docs) |
| `pg_opencc` | 根 README 和 `CHANGELOG.md`。用安装 SQL 与回归用例核对签名和示例 | 安装与 UTF8 要求、内嵌 OpenCC、简繁和地区转换、检测与解释、查询接口、预加载、索引及生成列的升级处理。项目名和包名为 `pg_opencc`，SQL 扩展与 schema 均为 `opencc`，安装命令为 `CREATE EXTENSION opencc;`。[原始手册](https://github.com/pgsty/pg_opencc/blob/v0.1.0/README.md) |

六个专题组件各有一个双语介绍页。Vchord 系列包括 `vchord`、`vchord_bm25`、`pg_tokenizer`，各自的专题路径为 `/docs/vchord/`、`/docs/bm25/`、`/docs/tokenizer/`。Mooncake 系列包括 PostgreSQL 主扩展 `pg_mooncake`、写入引擎 `moonlink`、DuckDB 扫描扩展 `duckdb_mooncake`，分别链接专题站 `/docs/`、`/docs/intro/moonlink/`、`/docs/intro/duckdb-mooncake/`。中文页链到专题站的中文路径，并交代 TensorChord 和 Mooncake Labs 的上游来源。两个专题站继续维护详细手册与逐版说明。`gb18030_2022` 待正式发布后按普通流程加入。[Vchord 文档](https://vchord.pgsty.com/docs/) · [Mooncake 文档](https://mooncake.pgsty.com/docs/)

迁移以完整覆盖用户需要的信息为准。执行时做一张“源文件及重要章节 → 目标 URL（英、中）或仓库保留位置”的对照表，随交付提供。按读者任务合并重复内容，保留示例、参数、边界条件、实测环境和升级说明。对照已发布标签的代码、SQL、控制文件及测试修正旧说法。站外源码、脚本、示例用对应 tag 的永久链接。

## 历史发布说明

首批基线为 **9 个软件版本、18 篇中英文版本说明**。其中 6 个有正式 GitHub Release，3 个依据 acdat 的历史标签还原。每篇给出版本、日期、用户可感知的变化、适用的兼容或升级事项和证据。GitHub Release 以 `published_at` 为准，同日保留原始时间排序。历史标签注明“据 Git 标签与提交历史整理”，注明标签日期，链接 tag 和相邻版本 diff。首版可以链接初始实现和首个标签。[acdat Releases](https://github.com/pgsty/acdat/releases) · [acdat 标签](https://api.github.com/repos/pgsty/acdat/tags) · [pgs3 Releases](https://github.com/pgsty/pgs3/releases) · [pg_opencc Releases](https://github.com/pgsty/pg_opencc/releases)

| 项目 | 标签 | 发布或标签日期 | 撰写依据与重点 |
| --- | --- | --- | --- |
| acdat | v0.0.1 | 2022-05-19 | 历史标签。PG14 原型，编译词典并判断是否命中 |
| acdat | v0.0.2 | 2024-09-12 | 历史标签。确定性的最左替换、重叠处理和词典校验 |
| acdat | v0.1.0 | 2026-08-22 | 历史标签及 changelog。C/PGXS 重构、类型化 machine、字典生命周期 |
| acdat | v0.1.1 | 2026-09-03 | PGSTY 仓库首个正式 Release。构建与扫描优化，保留 0.1.0 的 SQL API 和 machine 格式 |
| pgs3 | v0.0.1 | 2026-09-03 | 首个公开源码版，源码内的 Cargo 和 SQL 扩展版本已经是 0.1.1 |
| pgs3 | v0.1.0 | 2026-09-03 | 整理项目文档、许可与打包元数据，SQL 扩展仍为 0.1.1 |
| pgs3 | v0.1.1 | 2026-09-03 | 项目标签与 SQL 版本对齐。与上一标签的 diff 只有 README 中的发布链接 |
| pgs3 | v0.1.2 | 2026-11-26 | PostgreSQL 19、pgrx 0.20.1，以及从 SQL 扩展 0.1.0 和 0.1.1 升级的路径 |
| pg_opencc | v0.1.0 | 2026-11-06 | 首发，内嵌 OpenCC 1.4.2，发布转换、检测、解释与运维接口 |

acdat 的 `benchmark-data-2018` 是基准数据资产，收在基准页。提交 `94dd6d8` 曾把版本写成 0.2.0，当前没有对应软件标签或公开 Release，归入提交历史。有正式 Release 的页面可用 Oink 的 `release_url` 和 release card，只有标签的页面使用普通来源链接。Oink v1.8.0 的 `layout: releases` 只列直属版本页，适用于扩展子目录。总页可采用两站的普通博客表格归集后代版本页，并从页首链接各项目发布入口。[acdat 0.1.1](https://github.com/pgsty/acdat/releases/tag/v0.1.1) · [pgs3 版本对齐说明](https://github.com/pgsty/pgs3/releases/tag/v0.1.1) · [Oink 发布列表](https://github.com/pgsty/oink/blob/v1.8.0/layouts/_partials/release/list.html)

## 源码仓库的收尾

在三个源码仓库分别准备可审阅的迁移改动。根 README 精简为项目介绍、最短可用示例、中英文手册与发布记录链接，以及必要的构建和许可证入口。详细用户手册与历史说明由新站维护。逐项核对旧文件的外部和内部引用，已发布标签保有历史原文。

- **acdat** 的 `META.json` 中 `provides.acdat.docfile` 指向 `docs/USAGE.md`，迁走手册时改指包内的精简 `README.md`。运行 `make check-meta` 并检查 docfile 指向的文件确实在分发文件清单中。保留 `examples/demo.sql` 与基准脚本。[PGXN 元数据](https://github.com/pgsty/acdat/blob/v0.1.1/META.json)
- **pgs3** 的 `Cargo.toml` 使用根 README。`SKILL.md` 是可分发的 Agent 入口，把里面的 API 映射与运维链接更新到新站。`tests/ceph/README.md` 与测试工具一同保留，文档站的对应章节可以引用。[Cargo 元数据](https://github.com/pgsty/pgs3/blob/v0.1.2/Cargo.toml) · [pgs3 Skill](https://github.com/pgsty/pgs3/blob/v0.1.2/SKILL.md)
- **pg_opencc** 的 `vendor/README.md` 记录上游版本、校验值与更新流程。`vendor/opencc/`、`NOTICE`、许可证、构建及回归测试材料留在源码树。[上游来源记录](https://github.com/pgsty/pg_opencc/blob/v0.1.0/vendor/README.md)

先让本地预览和文档覆盖检查通过，再准备三个仓库移除已迁正文的独立改动。对外发布时先让新站目标 URL 可访问，再合入源码仓库清理，确保两步之间始终有可用手册。

## 实施顺序与验收

1. **核对来源。** 记录三个源码仓库的基线 tag、对应 commit、GitHub Releases 和迁移对照表。查两站的 `hugo.yaml`、`go.mod`、`data/home/`、`content/`、`Makefile` 和链接检查器。初始化独立站点仓库或接续已有工作树。
2. **搭建并填充。** 建好双语首页、文档、博客与发布目录，迁入三套完整手册，写好六个组件入口和九组历史说明。让读者能从任一项目的文档找到该项目的发布记录、源码和上游。关键安装命令和入门示例对照相应版本的实际用例，必要时用隔离实例验证。
3. **检查生成站点。** 运行 `make check`，覆盖 `go mod verify`、生产 Hugo 构建、站内链接与 HTML 锚点。沿用参考站的 `GOWORK=off HUGO_MODULE_WORKSPACE=off`，把检查器的站内域名和构建输出目录改成本站的值。验收为站内目标和锚点缺失均为零。按本批基线核对每个语言九个文档入口、九个项目发布入口和九篇版本正文。验证两种语言的导航、搜索、切换、手机布局、专题深链，以及总发布列表和每个项目列表的内容与时间顺序。
4. **交付仓库改动。** 对照源文档逐项勾验，检查三个源码仓库的相对链接、打包元数据和保留文件，记录实际执行的命令、结果、各仓库 diff 范围和本地预览方式。用户可以分别审阅新站和三个源码仓库的改动。
5. **上线衔接。** 目标域名为 `ext.pgsty.com`。2026-12-01 实测该域名以 HTTP 200 返回 PGEXT 全生态目录，首页 canonical 也指向自己。本地版按目标域名构建。生产域名切换是单独的上线决定，切换前落实旧目录承接地址、旧深链的对应关系与访问验证，再发布 README 新链接。[现有域名](https://ext.pgsty.com/)
