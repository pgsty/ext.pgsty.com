# pg_agg 要补齐哪些分析 SQL 能力

> 已关闭的历史任务。现行合同及四份独立复核任务见[提示词索引](../../README.md)。下文保留执行时的路径、名称和前提。

用户可能想取每组最后一笔交易的备注，也可能想逐行计算最近十笔交易的中位数。请为 PGSTY 的聚合扩展写一份独立的定位意见，以这些查询在原生 SQL 中的表达和成本来衡量价值。`pg_agg` 暂作研究工作名。

## 研究起点

以 `~/myext/ext.pgsty.com` 或该仓库的实际检出目录为根。先读 `AGENTS.md`、`content/spec/extension-design.zh.md`，再读 `content/spec/pg_agg/` 下的 `_index.zh.md` 和 `compatibility.zh.md`。若无法读取本地草案，可据下列场景和公开资料独立研究，在稿中注明资料范围。已有规格记录了前一轮假设。工作名、旧签名、兼容层、功能分期和实现选择都可重新论证。

从现有 `first_last_agg`、`argm`、`quantile` / `lower_quantile`、`count_distinct`、`extra_window_functions`，以及数组、向量、加权统计、金融和 `pg_statkit` 等来源出发。核对 PG 普通聚合、有序集、窗口函数及 `IGNORE NULLS` 等能力的发布版本和开发记录。顺带核查已存在的同名扩展标识与包的影响。[PG 聚合函数](https://www.postgresql.org/docs/current/functions-aggregate.html) · [PG 窗口函数](https://www.postgresql.org/docs/current/functions-window.html) · [已有 pg_agg 项目](https://github.com/mikeizbicki/pg_agg)

从具体用户任务出发整合同类扩展。可以通过 [PGSTY 扩展目录](https://github.com/pgsty/pgext/blob/main/db/universe.csv) 找项目，再追到其发布标签、安装 SQL、标准或公开测试向量。**把新 API 当成从零设计。** 旧名和重载没有保留义务。外部协议、已有数据或业务结果是否值得兼容，要用具体场景单独论证，迁移建议可以是一条 SQL 改写。

先按原稿的 PG 15–19 对照内核现状，再查当前开发分支。记录检索日期，给影响范围决策的判断附一手来源。区分已发布（哪一版）、已合入开发分支（哪个提交）、待审补丁和邮件讨论。找不到相关计划时写明检索范围。说明上游进展将使哪项能力值得长期保留、暂作旧版补齐，或直接交给内核。[官方 Roadmap](https://www.postgresql.org/developer/roadmap/) · [CommitFest](https://commitfest.postgresql.org/) · [pgsql-hackers](https://www.postgresql.org/list/pgsql-hackers/)

## 请裁决的问题

1. 从两三条真实分析查询出发，先写出原生 SQL 的最佳解法。按键取值、精确分位、窗口去重、数组内统计、跨行向量统计、加权平均和 XIRR 中，哪些共享同一个产品定位？哪些是专业统计包或已有专用扩展更适合维护的能力？

2. 给出一组同时含并列键和 NULL 载荷的交易，比较‘最早一行的值’与‘首个非空值’。再选偶数样本或带重复值的滑动帧，比较离散分位与插值中位数。用期望结果说明哪种意图需要单独入口，哪些靠 SQL 的 `ORDER BY`、`FILTER` 和窗口帧就能表达。

3. 以普通聚合、有序集、窗口函数、数组标量函数为几种候选形态，检验可组合性。是否真能合并两个部分状态？随输入增长要保存多少数据？移出窗口的一行后能否恢复正确结果？分别举适合并行合并的例子和一个会改变结果的反例。

4. 紧贴内核的窗口语法与未来计划。若某项仅用于补齐旧版 PG，或某个精确算法到了内存上限，怎样向用户说明并存、退场、拒绝或可选近似的边界？把要对数据负责的承诺与仅用于加速查询的优化分开评审。

## 交付与后续合稿

**首轮交付一份中文定位稿。** 开头用一句话说明用户、问题和价值，接着列“首版做 / 后续满足什么条件再做 / 明确不做，交给谁”。用代表性 SQL 对照两种可行方案，写出你倾向的选择、最强反对理由，以及什么证据会让你改判。示意 SQL 足以说明意图，完整签名、性能指标与扩展实现留待定位收敛。区分已核实的事实、设计建议和待验证的假设。

**保留独立意见。** 在 `content/spec/pg_agg/` 中，Claude 写 `review-claude.zh.md`，Codex 写 `review-codex.zh.md`。在自己的文件按日期署名追加，新建页设 `draft: true`，首轮保留已有主稿。如果没有仓库写权限，直接按对应文件名返回完整 Markdown。

**互评与定稿。** 双方独立稿齐备后，阅读对方的观点，把认同、分歧、证据或可裁决的最小试验追加到自己的文件。进入统稿轮时，由一位代理整合 `_index.zh.md`，形成含定位、范围与非目标、核心 SQL 语义与示例、内核分工、正确性与资源边界、验收和待决项的完整 spec。迁移问题另归兼容页。双方尚有异议的事项保留各自理由和裁决条件，定稿后在站点根目录运行 `make check`。
