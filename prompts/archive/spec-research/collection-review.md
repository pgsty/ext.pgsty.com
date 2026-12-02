# 四个扩展放在一起，风格统一吗，范围划对了吗

> 已关闭的历史任务。现行合同及四份独立复核任务见[提示词索引](../../README.md)。下文保留执行时的路径、名称和前提。

@Ron 要把扩展目录里零散的小扩展收成四个第一方扩展：pg_zlib（压缩）、pg_codec（编码解码，目录里还叫 pg_base）、pg_hash（哈希与校验和）、pg_agg（聚合）。四份设计是分头写的。请把它们当成一个产品来审：风格是否统一，范围是否用同一把尺子，彼此之间有没有矛盾和缝隙。单个扩展内部的细节不是这一轮的重点。

要的是毛病，不是补充。每条意见写清四样：哪一页的哪一句，为什么不对，证据是什么，改成什么。

## 读什么

以 `~/myext/ext.pgsty.com` 或该仓库的实际检出目录为根，先读 `AGENTS.md`。

| 扩展 | 当前有效的设计 | 已过时、方向相反的旧稿 |
| --- | --- | --- |
| pg_zlib | `content/spec/pg_zlib/design.zh.md` | 同目录的 `_index`、`compatibility`、`engineering` |
| pg_hash | `content/spec/pg_hash/design.zh.md` | 同目录的 `_index`、`compatibility` |
| pg_agg | `content/spec/pg_agg/api.zh.md` 和 `architecture.zh.md` | 同目录的 `_index`、`compatibility` |
| pg_codec | `content/spec/pg_base/review-claude.zh.md` 的第二、三轮。还没有接口设计页 | 同目录的 `_index`、`compatibility` |

`content/spec/extension-design.zh.md` 是四个扩展的共同约定，写在各设计稿之前，一部分已被设计稿推翻。各目录的 `review-claude.zh.md` 是推导过程，按需查。设计页都是 `draft: true`，直接读 Markdown 即可。

## @Ron 定下的要求

- 做用户用得上的：常见的，或者轻量的。
- 只用 PostgreSQL 自己已经链接的库，在主要发行版上不装额外的包就能构建。
- 不迁就旧扩展的函数名。PGSTY 掌握分发渠道，新扩展取代旧扩展，给改写表。
- 接口简洁，合乎 PostgreSQL 社区的习惯，每条规则在内核里有先例。
- 对照别家只看主流的事务型和分析型引擎，以及主流语言的标准库。
- 四个扩展的风格统一。

## 四份设计共同的主张

1. 只提供普通 SQL 类型上的函数和聚合。不建类型、运算符、索引，不用钩子和后台进程，不需要预加载。固定模式，`trusted`，PG 15–19 安装同一份对象清单。
2. 每个函数的结果有外部可核对的定义：测试向量、RFC，或一条只用内核功能写的参考 SQL。
3. 接口照内核先例定。
4. 没有默认的算法、格式或估计口径。
5. 不保留旧签名，给改写表。
6. 坏输入报错，筛选用谓词。超过资源上限报错，不降级。

## 请裁决的接缝

下面每一条，四个扩展目前给出的答案不止一个。请判断该不该统一，统一成哪一个，并给出内核里的先例。

1. **与 `pg_catalog` 同名。** pg_agg 规定 60 个名字不得与内核函数重名。pg_hash 有 `hash.crc32(text)`，pg_codec 有 `codec.encode`。PG 18.7 上实测，`search_path` 里加上 `hash` 之后，未限定的 `crc32('\x00ff')` 从内核的 `bytea` 版本改为解析到扩展的 `text` 版本，结果不同且不报错。
2. **四个模式之间重名。** `zlib.is_valid(bytea, text)` 和 `codec.is_valid(text, text)` 同时在 `search_path` 里时，`is_valid('\x1f8b08', 'gzip')` 解析到 codec 那一个。
3. **`try_` 变体。** pg_zlib 只给 `is_valid`，明确不要 `try_decompress`。pg_codec 提了 `try_decode`。
4. **`text` 参数取什么字节。** pg_hash 取数据库编码下的字节。pg_zlib 不收 `text`。pg_codec 的百分号编码倾向只支持 UTF-8 库。
5. **旧签名。** pg_zlib、pg_agg、pg_codec 一个旧名都不留。pg_hash 原样保留 hashlib 的 19 个签名，返回类型也不守它自己的规则。
6. **一个算法一个函数，还是通用函数加名字参数。** pg_hash 是前者，pg_zlib 和 pg_codec 是后者，各自引了内核先例。放在一起成立吗？
7. **术语和小约定。** 选择串参数叫 `algorithm`、`codec` 还是 `format`，其中 `codec` 与 pg_codec 的名字相撞。目录函数叫 `crc_catalog()`、`codecs()` 还是 `formats()`。内存上限是 `zlib.max_memory`（256 MiB，仅超级用户可改）和 `agg.max_state_mem`（1 GB）。个数参数用 `integer` 还是 `bigint`，pg_agg 的 `histogram(…, n bigint)` 对着内核的 `width_bucket(…, count integer)`。共同约定把非法文本的错误码定为 `22P02`，内核的 `decode` 对非法字符报的是 `22023`。
8. **缝隙。** 哈希聚合：pg_agg 说归 pg_hash，pg_hash 说不做聚合。校验位、v3 与 v5 的 UUID、标识生成、CBOR 与 MessagePack 也没有归属。哪些该收，归谁，哪些明确不做？
9. **范围的尺子。** pg_zlib 砍到四种格式。pg_agg 做 60 个函数名，其中 24 个是数组上的标量函数。pg_codec 的目录还有 45 行没砍。pg_json 因为只能收编一个来源被撤销。四个扩展用的是同一把尺子吗？按各自的改写表数一数，首版发布后目录里哪几个旧包可以下架，哪几个还得留着。
10. **名字。** pg_zlib 是库名，另外三个是类别名，于是有 `zlib.compress(x, 'zlib')`。pg_agg 与目录里一个未打包的项目同名。

## 怎么做

**先自己列表，再看上面的问题。** 行是约定：命名、参数顺序与可选参数、NULL、返回类型、报错码、易变性与并行标记、配置参数、旧接口、依赖、文档结构。列是四个扩展。每个格子写现状和出处，标出不一致的行。上面没有列到的不一致，比列到的更有价值。

**核对先例。** 设计稿引的每条内核先例，去 `REL_19_0` 的源码或函数目录里核一遍，再找方向相反的先例。引错的指出是哪一句。

**两位各自完整作答，侧重不同。**

- **Codex 侧重动手。** 把四个扩展的全部签名建成只返回 NULL 的桩函数，装进同一个库，试各种 `search_path` 组合下的名称解析、未定类型的字面量和命名参数，列出所有会悄悄改变解析结果的调用。写一个最小的 C 模块，验证“不预加载的扩展加只有超级用户能改的自定义参数”在 `ALTER ROLE … SET` 和库加载之前 `SET` 这两种情况下的表现。抽查各设计稿的改写表与旧扩展安装 SQL 是否对得上。
- **Gemini 侧重广度。** 找 PostgreSQL 社区对这些接口习惯的一手说法，落到邮件、提交或 CommitFest 条目。对照主流引擎同类函数的命名和分组。评四个名字。找需求证据。给一份四个设计页共用的章节骨架。

本机有 Homebrew 的 PostgreSQL 18.7，可以用 `initdb` 起一次性集群：先导出 `LC_ALL=en_US.UTF-8`，只监听 `127.0.0.1` 上一个空闲端口。`/tmp:5432` 上的实例是用户自己的，不要碰。不要把第三方扩展装进系统的 PostgreSQL，自己写的模块按绝对路径加载。试验脚本和原始输出放在 `~/tmp/ext-site/` 下你自己的目录里，不要放进仓库。

## 交付

在 `content/spec/` 下新建 `review-collection-<你的名字>.zh.md`，例如 `review-collection-codex.zh.md`、`review-collection-gemini.zh.md`。页面设 `draft: true`，按日期署名。其余页面一律不动。没有仓库写权限时，按这个文件名返回完整的 Markdown。

开头先给裁决，三选一：已经统一；基本统一，要改若干处；不统一，要先重写共同约定。然后依次是：

1. 对照表。
2. 必须改的项，按严重程度排序。每项一句理由，一条证据，一个改法。
3. 你建议的共同约定，一页以内，能直接替换 `extension-design.zh.md` 里的“SQL 契约”一节。
4. 没有查、没有测的范围。

区分你核实过的、你建议的和你猜测的。全文不超过 300 行。

定稿后在站点根目录跑 `make check`。它不构建草稿页，再用下面两条命令带草稿构建并检查内部链接：

```bash
GOWORK=off HUGO_MODULE_WORKSPACE=off hugo build --noBuildLock --buildDrafts --cleanDestinationDir -d /tmp/ext-check-drafts
python3 bin/check_internal_links.py /tmp/ext-check-drafts
```
