# pg_base 应该统一哪些编码与短标识

同一份业务数据里，附件需要通过文本接口传输，UUID 要出现在 URL 里，历史短链接还得指向原对象。这些需求都叫“编码”，却可能需要不同的保证。请为 PGSTY 拟议的 `pg_base` 写一份独立的定位意见，判断哪些需求值得共用一个扩展。

## 研究起点

以 `~/myext/ext.pgsty.com` 或该仓库的实际检出目录为根。先读 `AGENTS.md`、`content/spec/extension-design.zh.md`，再读 `content/spec/pg_base/` 下的 `_index.zh.md` 和 `compatibility.zh.md`。若无法读取本地草案，可据下列场景和公开资料独立研究，在稿中注明资料范围。已有规格记录了前一轮假设。工作名、旧签名、兼容层、功能分期和实现选择都可重新论证。

从 `base36`、`base62`、`pg_base58`、`url_encode`、`pg_hashids` 及 Sqids 的公开接口入手。核对各版本内核 `encode` / `decode`、UUID 能力及对应的 RFC 或官方向量。追踪新增编码格式的核心提交，判断哪些是老版本缺口、哪些是长期有价值的能力。[PG 二进制字符串函数](https://www.postgresql.org/docs/current/functions-binarystring.html) · [PG UUID 函数](https://www.postgresql.org/docs/current/functions-uuid.html)

从具体用户任务出发整合同类扩展。可以通过 [PGSTY 扩展目录](https://github.com/pgsty/pgext/blob/main/db/universe.csv) 找项目，再追到其发布标签、安装 SQL、标准或公开测试向量。**把新 API 当成从零设计。** 旧名和重载没有保留义务。外部协议、已有数据或业务结果是否值得兼容，要用具体场景单独论证，迁移建议可以是一条 SQL 改写。

先按原稿的 PG 15–19 对照内核现状，再查当前开发分支。记录检索日期，给影响范围决策的判断附一手来源。区分已发布（哪一版）、已合入开发分支（哪个提交）、待审补丁和邮件讨论。找不到相关计划时写明检索范围。说明上游进展将使哪项能力值得长期保留、暂作旧版补齐，或直接交给内核。[官方 Roadmap](https://www.postgresql.org/developer/roadmap/) · [CommitFest](https://commitfest.postgresql.org/) · [pgsql-hackers](https://www.postgresql.org/list/pgsql-hackers/)

## 请裁决的问题

1. 按输入与用途梳理任意字节的文本表示、整数进制、定长 UUID 短码、可逆的数字序列短码、URL 百分号编码和持久化列类型。哪些语义足以共用入口？哪些交给标准 SQL、应用层或原类型扩展更合适？给最小有用集合和删减理由。

2. 用十六进制字节 `0001`、整数 `1` 和带前导零的 UUID 比较候选 API。一个入口怎样知道调用者是否关心长度、排序或仅关心数值？如果承诺 UUID 排序，写清依赖哪种字母表和数据库排序规则。

3. 遇到缺填充、非零尾位、非标准字母、URL 中的 `+` 时，宽容地读旧输入、严格验证和产生规范文本分别适合谁？选择一组会让两种设计返回不同结果的输入，再用 RFC、PG 或对端的实际行为判断。

4. 考察 Hashids 和 Sqids 对已发链接的长期承诺。解码旧链接需要哪些参数或数据？迁移可以保留旧读路径、显式改写或继续使用原扩展。用这个场景评估兼容收益，并说明短码与授权、保密等职责的边界。

## 交付与后续合稿

**首轮交付一份中文定位稿。** 开头用一句话说明用户、问题和价值，接着列“首版做 / 后续满足什么条件再做 / 明确不做，交给谁”。用代表性 SQL 对照两种可行方案，写出你倾向的选择、最强反对理由，以及什么证据会让你改判。示意 SQL 足以说明意图，完整签名、性能指标与扩展实现留待定位收敛。区分已核实的事实、设计建议和待验证的假设。

**保留独立意见。** 在 `content/spec/pg_base/` 中，Claude 写 `review-claude.zh.md`，Codex 写 `review-codex.zh.md`。在自己的文件按日期署名追加，新建页设 `draft: true`，首轮保留已有主稿。如果没有仓库写权限，直接按对应文件名返回完整 Markdown。

**互评与定稿。** 双方独立稿齐备后，阅读对方的观点，把认同、分歧、证据或可裁决的最小试验追加到自己的文件。进入统稿轮时，由一位代理整合 `_index.zh.md`，形成含定位、范围与非目标、核心 SQL 语义与示例、内核分工、正确性与资源边界、验收和待决项的完整 spec。迁移问题另归兼容页。双方尚有异议的事项保留各自理由和裁决条件，定稿后在站点根目录运行 `make check`。
