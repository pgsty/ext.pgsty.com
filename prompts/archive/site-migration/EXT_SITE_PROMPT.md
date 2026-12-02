# 交给 Codex 的提示词

> 已归档。建站和本地文档迁移已交付，当前维护与验证入口见[站点 README](../../../README.md)。下文是建站时的原始材料。

（整段复制给 Codex。工作目录设为 `/Users/vonng/myext`。）

---

你要为 PGSTY 搭建第一方 PostgreSQL 扩展文档站 `https://ext.pgsty.com/`，把 `acdat`、`pgs3`、`pg_opencc` 三个扩展的文档从各自仓库完整迁过来：用户文档进 `/docs/`（中英双语），内部工程文档进 `/spec/`（只出英文）。另外为每个已发布的 tag 还原中英文 Release Note。

## 先读这些

1. [原建站规格](EXT_SITE_PLAN.md)（立项时位于工作区根目录）。范围、URL、页面拆分、Release 规格、验收标准都以它为准。规格与本提示词冲突时，以规格为准。
2. `/Users/vonng/myext/AGENTS.md`：myext 的维护思路。
3. `/Users/vonng/myext/vchord.pgsty.com/AGENTS.md`：写作规范与硬性规则，新站沿用。`vchord.pgsty.com` 是脚手架模板，`mooncake.pgsty.com` 作为第二个参照。
4. 三个扩展仓库各自的 `AGENTS.md`（如果有）、README、`docs/`、`sql/`、`src/`、`test`/`tests`，以及 tag 上的代码。
5. OINK 主题源码 `/Users/vonng/oink/oink`（v1.8.0）：用于确认短代码和首页 section 支持哪些参数，不要复制模板进站点。

## 你要交付的东西

- 新仓库 `/Users/vonng/myext/ext.pgsty.com`：`git init`，本地提交，`make check` 通过。
- `acdat`、`pgs3`、`pg_opencc` 三个仓库各一个本地提交：`docs/` 整体移除（内容已在站点 `/docs/` 或 `/spec/` 中），README 精简，CHANGELOG 保留。
- 最终报告（格式见文末）。

## 硬性约束

- **只做本地提交。** 不推送，不打 tag，不创建 GitHub 仓库，不改 DNS，不部署。
- **事实以已发布 tag 为准**：acdat `v0.1.1`、pgs3 `v0.1.2`、pg_opencc `v0.1.0`（三个仓库的 `main` 都等于这些 tag）。函数签名、默认值、GUC、错误信息以 SQL 安装脚本、源码和测试为准。旧 README 与代码冲突时以代码为准，冲突要记下来写进报告。
- **不编造。** Release Note 的每条变更、每个数字都要能在提交 diff、CHANGELOG 或 GitHub Release 正文（`gh release view <tag> -R pgsty/<repo>`）中找到出处。acdat 不存在 0.2.0 版本（提交 94dd6d8 的信息有误，发布前已改回 0.1.1）。
- **PG 版本要分开说**：CI 实际测试的范围，和 Pigsty 提供软件包的范围，是两件事。
- **不要动**：`acdat/AGENTS.md`、`pgs3/AGENTS.md`（未跟踪，属于用户）、`gb18030_2022/`、任何 `vendor/` 目录、`~/build/pgext.cloud`（只读，作为下载矩阵的数据源）、vchord 和 mooncake 两个站点。
- **Git 卫生**：提交前检查暂存列表和文件大小。不提交 `public/`、`resources/`、`.hugo_build.lock`、构建产物或下载文件。迁移文件用 `git mv` 保留历史。
- **Hugo** 一律以 `GOWORK=off HUGO_MODULE_WORKSPACE=off` 运行，不开 `--panicOnWarning`。
- **临时文件**放在 `~/tmp/ext-site/`，不放进任何仓库。
- 访问外网（`gh`、下载）时走 `http://127.0.0.1:8118` 代理；构建和测试不需要。

## 写作要求（摘要，完整规则见 vchord 的 AGENTS.md §3）

- 每页开头不超过三句：这是什么，解决什么问题，什么时候该用它、什么时候不该用。然后依次是：机制（读者做决定需要知道的程度）→ 最小可运行示例 → 选择与调优 → 限制 → 参考。
- 每个设置、函数、选项只在一个地方定义（`{.fields}` 表），其他页面链接过去。
- 不用营销形容词。错误信息原文照录。callout 只用于会丢数据或会导致部署失败的情况。
- 中文页按中文技术写作重写，不要逐句翻译；中英文页的标题 ID、顺序、`weight`、`aliases` 保持一致。
- 以上规范只约束 `/docs/`。`/spec/` 是整篇搬运：保留原文的章节和内容，只改 front matter、callout 写法和链接（规格 §3.6），不改写、不删减。
- 用户文档只写结论，设计理由链接到 `/spec/`。Release Note 引用证据时链接 tag 上的原文件，`/docs/` 引用当前版本证据时链接站内 `/spec/`。

## 执行阶段

按规格 §10 的 P1→P8 顺序执行。每个阶段结束时运行 `make check`（P1 起），失败就先修再继续。

示例必须实际执行（规格 §8.4）。可以在本机构建扩展并启动临时 PostgreSQL 集群执行，也可以用家庭实验室节点（`ssh m3` 等）。用完清理临时集群。

## 遇到这些情况，停下来问

- 规格中的某个页面在代码里找不到对应事实，或者代码与规格描述的行为明显不同。
- 示例在已发布版本上跑不通，而且原因不是环境问题。
- 需要修改规格禁止触碰的文件，或需要推送 / 联网发布才能继续。

其他细节自行判断，并在报告中说明你的选择。

## 最终报告格式

1. 新站：页面数（中英文分别统计）、Release Note 文件清单、`make check` 输出的最后几行。
2. 三个扩展仓库：每个仓库的提交哈希、删除的文件、README 行数（改前 → 改后）。附标题对照表（规格 §8.9）：源文件的每个二级标题落在站点哪一页哪一节；没有落点的，说明删除原因。
3. 示例执行记录：哪些实际执行过（在哪台机器、哪个 PG 版本），哪些只与测试用例核对过。
4. 发现的事实冲突：旧文档与代码不一致之处，以及你采用的说法。
5. 需要用户处理的事项：规格 §9 中仍未完成的项，以及占位资源（logo、GA）。
