---
title: "四个第一方扩展的接口与范围审查"
linkTitle: "合集审查 · Codex"
description: "不统一，要先重写共同约定。四份稿对 SQL 名字能否复用、旧值怎样重算、一个旧包何时算被取代，给出了互不兼容的答案。"
author: "Codex（OpenAI）"
date: 2026-12-01
weight: 91
icon: "fa-solid fa-magnifying-glass"
draft: true
spec_status: archived
aliases:
  - /spec/review-collection-codex/
---

> [!NOTE]
> 本次横评已经结束。最终命名与范围见[共同设计约定](/zh/spec/extension-design/#installation)，下文保留评审者当时的判断。

## 对照表 {#comparison}

Codex，2026 年 12 月 1 日。表中数字是本次检出版本的 Markdown 行号。共指[共同设计约定][common]，Z 指[压缩设计][z]，C 指[编码评审第二、三轮][c]，H 指[哈希设计][h]，A、架分别指[聚合接口][a]和[聚合架构][r]。C 第 609 行保留的首轮决定另注行号。下表记录原稿，后文的改法均为建议。

| 约定 | pg_zlib | pg_codec | pg_hash | pg_agg |
|---|---|---|---|---|
| **不一致 · 命名与分派** | 动词加必填格式，训练函数点名 zstd（Z90、107–113） | 字节、整数、UUID 分族，字节入口叫 encode/decode（C416、431–445、609） | 算法独立命名，CRC、HMAC、历史族按字符串分派（H22–28、76–84） | 禁止与内核重名，统计量加前缀，估计量分 samp/pop（A88–94） |
| **不一致 · 参数顺序与省略** | 数据、codec、level、dict，训练按实参数量分两种签名（Z93、107–113、214） | 数据、format、命名修饰项，未列完整顺序与默认值（C413–419、428–452） | 数据、种子或密钥，HMAC 最后才是 algorithm，seed 默认 0（H25、40–74） | 数据、伴随列、组内常量，聚合按位置、可选项靠重载（A104–118） |
| **不一致 · NULL 与空输入** | 必填项 NULL 传播，level/dict 的 NULL 有含义，坏帧另行处理（Z93、164–171） | try_decode 把坏串变 NULL，修饰项的显式 NULL 未逐项定义（C413–415、435–437） | 声明全 STRICT，省略 seed 用 0，显式 NULL 传播（H25、28、104） | NULL 行、NULL 键、胜出的 NULL 值分开，空组计数为 0，其余通常 NULL（A122–139） |
| **不一致 · 字节与相等** | bytea，文本显式转码（Z91、136） | 字节编码可逆，百分号文本倾向限定 UTF8，严格判断要逐字节往返（C153–155、255–257、456–458、650） | text 取数据库编码，不按排序规则折叠（H86–92） | 选值与相等服从类型及调用的排序规则（A169–175） |
| **不一致 · 返回类型与参照** | 帧供标准工具读，压缩字节依库版本，检测返回可空 text（Z96–99、110、252） | 字节与文本、整数与文本、UUID 与文本分别往返，查询串可返回行集（C431–452、609） | ≤32 位 bigint、64 位有符号位型、更宽 bytea，历史入口返回 int4（H24、80–84、128、151） | 选值保类型、计数 bigint、求和提升、多数计算 float8，空组、误差、并列另约（A72–84、154–165） |
| **不一致 · 报错与谓词** | 参数 22023，坏帧 XX001，超限 54000，谓词只收敛坏帧（Z169–171） | 宽严、try、谓词、字符替换并存，未定 SQLSTATE 表（C414–418、452、546、658） | 错误种子、密钥长度或 CRC 名 22023（H118–126） | 随参考函数分 22003、2201G、2202E、22023、54000（A177–187） |
| **不一致 · 易变性与并行** | 压缩 STABLE、解压 IMMUTABLE，全列 SAFE，训练顺序未定（Z99、183–188、214） | 只写了“纯函数”，字符集入口及并行标记未定（C155、458、546） | 全 IMMUTABLE STRICT SAFE，LEAKPROOF 待逐项审计（H28、200） | 32 个标量 IMMUTABLE STRICT SAFE，51 个聚合签名另论合并、序列化、逆转移（A191、架322–344） |
| **不一致 · 配置与资源** | 单次工作内存、累计输出各 256 MiB，SUSET 可授权（Z115–120） | 未列资源参数，只有输入修饰项（C413–418、426–458） | 无 GUC（H28） | 每状态 1 GB，需 SET 权限，组和 worker 可各有一份（A497、架346–354） |
| **不一致 · 旧接口** | 改写 gzip、zstd，原始字典读旧包（Z220–238） | 不保旧签名，Hashids 二批，旧类型、URI 路径仍有用户（C322–335、384、522、609） | hashlib 19 个原样保留，xxhash 十个改写（H143、157–172） | 不建兼容别名，个别规范名恰与旧名相同，六环分批（A92、597–665、架31–44） |
| **同一目标，证据不同 · 安装与依赖** | 固定模式、trusted 为共同目标，7 个 ARM 构建镜像有 3 库头文件和链接结果（共26–30、Z22–34） | 同一安装目标，旧名 base 待改，Hashids 拟内嵌，未出构建清单（共22、C522、609、633、664） | 同一目标，内嵌 xxHash/历史算法，摘要调服务端 API（共23、H198、220） | 同一目标，C 聚合状态、无新存储类型、hook 或常驻服务，原型仅三种具体签名（共24–28、架20–25、84） |
| **不一致 · 首版与文档结构** | 单页按已裁决的四种格式给出接口、迁移和待决项（Z36–50、103、220、279） | 两轮评审、三种票，尚无接口页（C428、620–673） | 单页把规范接口与历史入口都列入交付（H14、32、141、155、222） | 架构只承诺第 0 环首发，API 涵盖六环的 60 名、83 签名（架29–44、A12–24） |

## 必须改的项 {#findings}

### 1. 先消除会改写现有 SQL 含义的五个名字

**原句与理由。** A90 要求“不与 pg_catalog 里的任何函数同名”，H57 却称 CRC“与 PG 18 的 crc32 逐值相同”，C416 沿用 encode，Z109 与 C437 同叫 is_valid。用户只调整搜索路径就可能把两个字节解释成六个字符。模式限定能保护新示例，保护不了原有客户端的未限定 SQL。

**已测。** 同一 PG 18.7 库建 Z 8、H 61、A 83 个正式列明的签名，另建 C 17 个示意签名。读取分析树的函数或聚合 OID，共 326 种路径写法（含四个模式的子集、排列、显式或隐式 pg_catalog）× 2,874 种调用。242 种写法至少在两条路径上均解析成功、目标不同。全部归入下表，成功指解析阶段。非重名接口没有随路径切换到另一对象。[路径与候选去重][namespace] · [unknown 的字符串偏好][parser]

| 名字（变化的写法数） | 哪些调用会换目标 | 影响 |
|---|---|---|
| crc32、crc32c（各 8） | 未定型字符串、NULL、未定型 $1 在只有内核时选 bytea，加 hash 就选 text，即使 pg_catalog 隐式在前。已定型 bytea 在显式调换两个模式时换 OID | 对 `'\x00ff'`，用内核分别算两个字节和六个文本字节，CRC32 是 1826356594、1075500892，CRC32C 是 1545348227、754888218。已定型 bytea 的两份实现按稿应同值 |
| encode（43）、decode（61） | 两个位置参数、尾部选项省略，包括能转成目标类型的字面量和 $1。pg_catalog 隐式在前时选内核，`codec,pg_catalog` 时选 C 模型 | hex 的正常输出可能相同。内核 18 不认识 base58，坏输入的接受范围也可能不同。核心两函数无 SQL 入参名，`format =>`、`wrap =>` 或 `strict =>` 只命中模型 |
| is_valid（122） | `is_valid('\x1f8b08','gzip')` 单有 zlib 选 bytea，两者都在时两种顺序都选 codec.text。三个未定型实参在两个单模式间也换目标，两者同在时则报 42725 | 筛压缩帧的条件交给文本解码器，gzip 甚至可能是非法编码名。定型首参或用 `dict =>`、`strict =>` 可锁定本次模型的目标 |

**改法。** 公开名字在四个模式及 PG 15–19 的 pg_catalog 中去重。CRC 跨版本统一写 `hash.crc(b,'CRC-32/ISO-HDLC')` 或 `'CRC-32/ISCSI'`。字节编码改 `codec.bytes_encode/bytes_decode`，两个谓词分别叫 `is_valid_stream`、`is_valid_encoded_text`。这几个候选名已查五个发布标签。社区增加 CRC 时讨论过 text 重载，提交结果只收 bytea。旧视图实测保留建立时的 OID。[CRC 讨论][crc-mail] · [REL_19_0 函数目录][proc]

**命名参数还有一个例外。** A106 写“聚合不能用命名参数”。18.7 实测 `agg.median(x => 1)` 报 0A000，加 `OVER ()` 后成功。Z 的训练聚合写成窗口并交换两个命名参数也成功。两家都应写“分组聚合按位置调用”，并把已发布的输入参数名纳入兼容检查。[REL_19_0 调用语法][window-args]

### 2. 把旧数据的结果与旧函数的名字分开验收

**原句与理由。** 共34“兼容入口保留……旧签名”与 H143“19 个签名原样保留”把旧返回类型也写成义务。Ron 要求旧路由和落盘值能重算。A92 的“不保留任何旧名”也过宽，规范名 `count_distinct` 本来就是旧名，空组的值还变了（A607）。[hashlib 安装 SQL][hashlib] · [旧 count_distinct][distinct-old]

**已核与改法。** hashlib 1.1 的 19 行均无参数名，IV 由不同元数表达。保留算法版本、IV、截断、端序的向量。用显式历史算法入口及统一的位宽返回规则给出逐签名改写。把旧的有符号 32 位值从新非负 bigint 还原时，最高位为 1 就先减 4294967296 再转 integer。H172 说 xxhash 两套“不能装进同一个模式”。实测四对旧一参与新带缺省种子的函数都能创建，短调用即使写了模式及 `::text` 仍报 42725。并存迁移要分模式、改客户端与持久化定义。跨模式交换顺序还会使这四个旧调用的返回类型从 varchar 换成 bigint 或 bytea。[旧 xxhash 安装 SQL][xxhash] · [默认参数的候选处理][namespace]

旧包共存时还测到 `count_distinct(1)` 以及 pgcrypto 的两个 `hmac` 签名会随路径切换 OID。前者空组会从 NULL 变 0，后者须按两边都支持的算法验值。以下改写也会改变旧查询的结果或可用性。

| 原句 | 为什么不对与核对证据 | 改成什么 |
|---|---|---|
| Z227“gzip(t) → convert_to(t,'UTF8')” | 旧 text/bytea 共用 C 入口，直接读变长值载荷。实测 LATIN1 库中 é 是 e9，转 UTF8 得 c3a9 | 要保持明文字节用 `convert_to(t,current_setting('server_encoding')::name)`。指定 UTF8 是有意改协议。[旧 gzip 实现][gzip-old] |
| Z231“zstd_length(b) → octet_length(…decompress…)” | 旧函数只读帧头。实测帧 `28b52ffd000009000041` 未声明原长，旧 C 的这个分支返回 NULL，实际解出 1 字节。解整帧还可能需要字典或触发资源上限 | 区分“头部声明长度”和“实际解出长度”。旧数据需要前者或原始字典时保留 zstd。[旧 length 实现][zstd-old] |
| Z236“列里两种都有时写……decompress(b, zlib.detect(b))” | 旧 gunzip 只接受 gzip/zlib，坏头报错。按 Z110、151，新式遇到无法识别的头返回 NULL，遇到可识别的 zstd 则会解开 | 旧列若允许两种封装，将格式参数写作 `CASE zlib.detect(b) WHEN 'zlib' THEN 'zlib' ELSE 'gzip' END`。保留单成员条件。这样损坏或格式不符的值仍报错。[旧 gunzip 实现][gunzip-old] |
| C331“uri_encode、uri_decode 无对应”，C529 把 url_encode 列入首批可吸收 | 旧 1.2 装 url 与 uri 两对函数。组件百分号转义只覆盖一对 | 将该包标为部分覆盖。继续提供原包给使用 URI 入口的库。[旧 URL 安装 SQL][url-old] |
| H162–167 的 lpad / encode 改写 | 十个旧签名中五个返回 varchar，lpad 与内核 encode 返回 text。内容相同也会改变视图或驱动看到的列类型 | 五个文本表达式外加 `::varchar`。其余五个逐项比 4/8/16 字节及端序。[旧 xxhash 安装 SQL][xxhash] |
| A606 只给 lower_quantile 一个数组下标公式 | 旧包有四个聚合，包含 float8[] 和 numeric[] 两种分位数组。把数组代入 floor 表达式无法执行 | 对非空样本排序一次，按 `q::float8` 逐个取下标。数组 q 保留顺序、重复及旧空组语义。完整改写发布前留包。[旧四个声明][lower-old] |

**按首版到底能退几个包。** 以共11 的 21 个已打包来源为分母，压缩与哈希按各自接口稿，编码按 C 的首批，聚合按架31 的第 0 环。整包候选要求全部公开用途可改写，持久化类型和专属读路径也算。只用过某一个函数的数据库可以更早迁移。以下是规格覆盖判断，实际退出还须旧新差分和依赖验收。[目录快照][universe]

| 首发 | 整包候选 | 附条件迁移，旧包继续提供 | 已知缺覆盖，旧包保留 | 只有首批票，暂留 |
|---|---|---|---|---|
| 压缩 3 | 0 | gzip（单成员、文本编码、级别 NULL、压缩表达式索引等） | bzip、zstd（原始字典与帧头长度） | — |
| 编码 5 | 0 | — | base36、base62（持久类型）、pg_hashids（二批）、url_encode（URI） | pg_base58（两个旧入口都有去向，等待签名和错误冻结） |
| 哈希 2 | hashlib、xxhash | — | — | — |
| 聚合 11 | 0 | first_last_agg、argm、quantile（排序键、空值或组内 q 有条件） | lower_quantile、count_distinct、extra_window_functions、financial、aggs_for_vecs、aggs_for_arrays、weighted_statistics、pg_statkit | — |
| **合计 21** | **2** | **4** | **14** | **1** |

按现稿原封照抄、连返回类型也守住，只有 **hashlib 1 个**。在目标小端平台给 xxhash 补上前述转换才是 **2 个候选、19 个暂留**。若按本审查建议撤 hashlib 旧名，还须先交齐 19 条等价改写。本次取得旧新差分和下架验收的包数为 **0**。

架38 的“10 个的能力在规划内”漏算架410 已映射的窗口众数。按至少一个查询能改写，六环是 **11/11**。按整包可退，聚合仍是 **0/11**，原 21 包四栏变为 **2、7、11、1**。目录应分别登记这两种覆盖率。另有已撤案的 pgjq、pg_json_diff、pg_jsonschema、jsonschema、is_jsonb_valid 五包全部保留。架396 下半表的七个聚合项目、fnvhash、pg_sqids 均未打包，pgcrypto 是另有其他职责的 contrib 包，均不计入 21。

### 3. 规定何时可以把两个值判作相等

**原句与理由。** C457“严格仍然是往返恒等”继承 C257 的 `encode(decode(s)) = s`。H89 按字节，A175 却正确地让用户排序规则参与统计。用同一条文本等号验证两种契约，会把非规范标识当作规范值。

**已测与改法。** 18.7 对 `'AB'` 解 hex 再编码得到 `'ab'`，在不区分大小写的 ICU 排序规则下等于原串，在 `COLLATE "C"` 下为假。规范编码逐字节比较。聚合比较继承调用的 collation。压缩互操作验解压明文与标准帧，持久化哈希验确切位串。H92 经 Ron 确认的 text 重载保留数据库编码语义。Z 继续只收 bytea。百分号编码的底层收八位组，文本包装以 UTF8 为线格式，其他库显式走 `convert_to/from` 并标 STABLE。跨库哈希同样让调用者写明编码。内核 md5(text) 取本库字节，normalize 有仅限 UTF8 的先例，convert_to 则能跨库转码。[文本比较][texteq] · [字符集转换][convert] · [URL 编码讨论][url-mail]

**参考 SQL 自身也要过向量。** 架48 把 `WHERE k IS NOT NULL` 写成 max_by 的基准，A122 却要求测试整个值。给 A、B 两行分别配键 `ROW(1,NULL::int)`、`ROW(0,0)`，18.7 上两条基准分别选 B、A，键没有并列。改成 `k IS DISTINCT FROM NULL`，让架构示例和接口验收使用同一条可执行参照。[行值空值判断][row-null]

### 4. 让 DBA 看见真正生效的限额

**原句与理由。** Z120“两个参数只有超级用户能改”随后又允许 GRANT SET。架350 说提高限额需要 SET 权限，架353 又说“总量由……work_mem 控制”。授权、角色默认值和硬上限是三件事。已有分组的状态可继续增长，work_mem 管不住所有状态之和。[占位参数重新注册][guc] · [HashAggregate 的内存边界][nodeagg]

**已测。** 绝对路径加载一个只注册 PGC_SUSET 整数、返回其实际 C 值的模块，默认 256，未预加载。每一行都重新登录，数值是实验单位。

| 谁在何时设值 | 第一次调用 C 函数 | 库加载后再 SET |
|---|---|---|
| DBA 在库加载前 ALTER ROLE 设 32，普通角色登录 | 实际 32，source=user | 普通角色报 42501 |
| 普通角色在库加载前给自己 ALTER ROLE … SET 8 | ALTER ROLE 即报 42501，实际 256 | 会话 SET 也报 42501 |
| 普通角色在加载前 SET 16 | SET 成功，占位值可读。加载发 WARNING，实际 256 | 报 42501 |
| 已有角色默认 32，普通角色在加载前 SET 24 | WARNING，实际仍为 32 | 报 42501 |
| 有 GRANT SET 的角色在加载前把 32 调到 64 | 实际 64 | 可再调到 80 |
| DBA 在未加载的会话把角色默认写成非法字符串 | ALTER ROLE 成功。登录后首次调用 WARNING，实际回落 256 | 已注册时会检查类型 |

**改法。** 两库按需注册 SUSET，实际工作只读已注册的 C 值。DBA 在已加载模块的会话设置角色默认值，再用新登录复核。GRANT SET 可双向调节。名称分别用 `compression.max_work_mem`、`agg.max_state_mem`，明文输出另计 `compression.max_output_size`。建议首版两种工作预算先以 256 MiB 验收，再按工作负载确定。文档区分每调用、每状态和整条查询。Z265“内核的资源上限都是配置参数”也应删，pg_read_binary_file 有 length，分配还有 MaxAllocSize。内核同时有 USERSET 的 work_mem 和 SUSET 的 temp_file_limit。[内核参数表][guctable] · [按调用读取字节][readfile]

### 5. 按输入的角色定 SQLSTATE，给筛选留一个入口

**原句与理由。** 共38 把“非法文本”一律归 22P02，Z170 把外部坏帧归 XX001，C415/658 让 try_decode 与谓词同时随格式提供，C452 又允许 replace。错误码和返回 NULL 都会成为上层程序的分支条件。

**已测与改法。** `decode('zz','hex')`、坏 Base64 都报 22023，`decode('\q','escape')` 报 22P02，非法 UTF8 字节报 22021。区分函数格式或参数、类型文本输入、字符集和外部二进制。外部坏帧建议 22P03，内核用它拒绝坏二进制数组，XX001 有损坏 TOAST 的先例。首版保留抛错的解码与专用谓词，撤 C 的 try_decode 和有损 replace/ignore。谓词只吞约定的数据错误，配置、未知格式、超限和取消继续报错。筛完再解会解两遍。PG 的 pg_input_is_valid 仰赖可报告软错误的输入例程，未知类型仍报 42704。反例 to_regclass 对查无对象返回 NULL，服务的是对象查找。[解码实现][encode-c] · [输入谓词][input] · [二进制数组][array-recv] · [TOAST][toast]

### 6. 用同一条准入规则决定首版及空缺的归属

**原句与理由。** 共13 以“只收编一个来源”撤 pg_json，Z48 用有没有指名消费者裁减，架25 写“满足这两条的都在规划内”，C387 写“按性质砍”。Z 定了四种线格式。A 首发 6 名、12 个签名，六环合计才是 60 名，第 5 环有 24 个数组标量。C660 的 45 行中有 8 行首批、25 行二批、12 行待证。把规划总量拿来比较首发，会高估下架收益。

**改法。** 四家共同过两关。先过普通 SQL 对象、可验证结果、主要发行版零新增构建包。再给出一个有名字的使用场景，或说明功能轻、复用哪段实现及如何核对。另按完整旧包算迁移收益。保留 Z 四格式和 A 六环规划，首发仍按架31 的第 0 环。数组标量只在原生 `unnest` 的额外成本有实测时提升优先级。C 以八行编成首版接口表，其余逐项排期。JSON 五包维持原裁决，来源数只解释维护收益。Z 有 HTTP 网关使用者的自述，A 有分组/滑窗原型。“有 RFC”和 star 数都不能单独证明需要库内入口。[压缩使用者邮件][gzip-mail] · [聚合原型的三条查询][queries]

| 接缝与原句 | 核实的边界 | 首版裁决 |
|---|---|---|
| 架62“哈希聚合归 pg_hash 讨论”，H178“不做聚合” | 各块按什么顺序连接会改变摘要。内核 `string_agg(bytea,bytea ORDER BY …)` 能表达有序拼接。无序行摘要另需定义行编码、NULL、重复与次序 | 首版四家都不做。小输入可按显式顺序用空字节串作分隔拼接，受单值与内存上限约束。有序字节流增量摘要有实需时归 hash。无序行指纹继续留原项目 |
| C655“校验码……归 pg_hash 或不做” | Luhn 有主流 SQL 入口。独立校验位只生成或验证。Base58Check、Bech32 的校验是可逆格式的一部分（C482） | 独立校验位归 hash，Luhn 可作下一批首项，其他算法等用户或旧包。协议内嵌校验随 codec 格式交付。[Trino 字符串函数][trino-string] |
| C562、566 将命名空间 UUID 列入生成并称“生成函数是 VOLATILE” | uuid-ossp 的 v3/v5 明列 IMMUTABLE，v4 是 VOLATILE。ULID 的文本表示和发新标识也可独立使用 | v3/v5 留给 uuid-ossp。时钟、随机、序列生成均在四家之外。已有标识的可逆表示归 codec。[uuid-ossp 安装 SQL][uuid-ossp] |
| C578“CBOR、MessagePack 与 jsonb 互转……待证”，C650 要求无损 | CBOR 有标记、字节串，MessagePack 有扩展类型。jsonb 缺对应值。没有映射时，一对函数缺少可验的往返定义 | 两者首版均交原项目。将来若有实际协议，可在 codec 另审有明确定义的可逆子集。[CBOR 数据模型][cbor] · [MessagePack 类型][msgpack] |
| 共15、24、37 把窗口函数及“窗口空值处理”列入合集，架369 写“交给内核，不做旧版补齐” | 18.7 实测 `lag(v) IGNORE NULLS OVER (ORDER BY i)` 在语法分析时报 42601。19.0 解析器支持这段语法，仍明确拒绝对聚合写它 | 从共同清单删除专用窗口函数和空值语法的跨版补齐承诺。允许普通聚合使用 `OVER`。明确 PG 15–18 还须原窗口包的场景。[REL_19_0 解析器][window-null] |

### 7. 给“内核有先例”注明它究竟支持哪条规则

| 原句 | 为什么不对与证据 | 改成什么 |
|---|---|---|
| H22“一个算法一个函数”，Z259“哈希函数要写进索引……压缩函数不进索引” | 18.7 的 `pg_get_indexdef` 显示 `hash.crc(b,'CRC-32/ISCSI'::text)` 中的常量，两种形式都能审计。核心 SHA 分名、encode 传格式。MySQL COMPRESS 固定格式，Trino 将 crc32、sha256、to_base64 分名，Python 同时有 hashlib.sha256 和 hashlib.new | 需要独立目录依赖的固定算法各自命名。线格式或同输入输出的标准名录用必填选择串，CRC/HMAC 属于后一类。[内核目录][proc] · [MySQL][mysql] · [Trino][trino-bin] · [Python 标准库][python-hash] |
| A88“直方图的参数沿用 width_bucket 的 (lo, hi, n)”，A117“个数一律是 bigint” | width_bucket 的 SQL 参数未命名，四参式桶数是 integer。LIMIT 是 int8。实测 bigint 桶数报 42883，即使传的是 3。数组切片上界 2147483648 报 22003 | 直方图各维桶数和 hash.jump_consistent 的桶数用 integer。行数、计数结果、仿 LIMIT 的前 n 个用 bigint。数组尺寸在分配前检查，计数结果仍可为 bigint[]。[桶数目录][proc] · [LIMIT 解析][limit] |
| A184“数据为 NaN……2201G，与 width_bucket 对齐” | 有限边界下，18.7 实测如此。REL_19_0 的回归期望里 888 个升序桶把 NaN 放到第 889 桶。这里直接调用各版内核会改变相同输入的结果 | 固定采用 PG 19 的规则，旧版参考 SQL 为 NaN 显式给出升序溢出桶或降序 0 号桶。上下界为 NaN 仍报错。共同约定要求每条跨版参照注明版本。[PG 19 回归期望][nan-bucket] |
| A360“全部权重同乘一个正数，结果不变”，A658 把旧 weighted_quantile 改成离散分位 | 依 A358 的 float8 门槛，1…100 的第 7 百分位在单位权重下选 8，全乘 5 后选 7。旧包对值 10、20、等权、q=0.75 走插值，按源码得 15，新离散定义得 20 | 保留公开门槛公式，删除离散分位的等比不变保证。旧插值查询标为改值，两个向量都纳入验收。[旧分位实现][weighted-old] |
| Z107“codec text”，H59“algorithm text”，Z111“codecs()”，H60“crc_catalog()” | 调用者可用参数名。改名后既有 `codec =>` 无法调用，CREATE OR REPLACE 也拒绝更改已命名的输入。C 的 formats() 只在旧稿，有效轮次没有这个签名 | 线格式一律 format，算法 algorithm，字符集 charset。确需枚举时用 `available_compression_formats()`、`available_crc_algorithms()`。codec 有运行时枚举需求再设 `available_encoding_formats()`。零参名也跨模式去重。[输入参数改名检查][argname] · [pg_available_extensions 先例][proc] |
| Z99“全部 PARALLEL SAFE”，Z185 直接从无序样本训练。架23 要求结果由多重集决定 | 实测同一批 3,000 条、同一 libzstd 1.5.7、同一容量，正序和逆序训练得到的字典 ID 为 386381602 和 547737821。SAFE 只说明可在 worker 执行 | 训练归压缩。复现示例给聚合内 ORDER BY 并记录库版本。不承诺随意合并后的字典相同。将执行权限、可合并性、字节可重现分列，内核 string_agg 也区分排序与部分聚合。[内核聚合目录][aggcat] |
| A72“每个函数的契约是一条等式”，A329 允许 XIRR 多根，由 guess 决定 | 年间隔现金流 −100、230、−132 在 10% 和 20% 时残差都为零。只验方程会放过不同结果。Z 压缩也按标准帧和明文验收，允许压缩字节有差异 | 在共同约定声明比较方式。XIRR 进入第 3 环前给出根的选择、容差和多根向量，或只对单次变号的输入承诺唯一解。[XIRR 规格][xirr] |
| H25、H192 称种子“位置与 hashtextextended……相同”并采用缺省值。Z93 借 pg_stat_reset_shared 解释 NULL | 内核前者第二参必填且没有 SQL 入参名，后者确实声明 target DEFAULT NULL、非 STRICT。H68、198 称 HMAC 与 pgcrypto “签名和结果都相同”，核心哈希枚举只有六项，pgcrypto 通过 OpenSSL 查摘要 | seed 的位置有先例，DEFAULT 0、显式 NULL 和命名是本库选择。HMAC 只对两边共同支持的算法及输入承诺同值。[pg_proc][proc] · [核心枚举][hash-enum] · [pgcrypto 提供方][provider] |
| C420、587 把 fuzzystrmatch 写作“内核”。C509 写 ULID 布局调用 uuid_extract_timestamp 返回 NULL | fuzzystrmatch 是 contrib。实测同一 ULID 毫秒前缀的三组字节，恰有 RFC 变体及 v1、v7 位时，内核分别读出 1582 年、1970 年的时间，v4 位才给 NULL | 来源标明内建、contrib 或扩展。解析标识按已知协议选择入口，不能从 UUID 提取函数返回非 NULL 推定标识种类。[contrib 目录][contrib] · [UUID 时间戳实现][uuid-ts] |

### 8. 在打包前定名，并让读者找到唯一有效的设计

**原句与理由。** Z275 承认 `zlib.compress(x,'zlib')` 的歧义，架441 建议等原项目有发行包或异议才改 pg_agg，共21–24 仍把已定名的 codec 列作 pg_base。pg_extension 对 extname 建唯一索引，磁盘还会争用同一个 control 文件，未打包项目同样能从源码安装。[内核扩展目录][extcat] · [已存在的 control 文件][old-agg]

**改法。** 建议压缩包及模式用 `pg_compression / compression`，让 zlib 只指一种封装。保留 `pg_codec / codec`、`pg_hash / hash`。聚合包用 `pg_aggregates / agg`。在指定 pgext 快照按扩展名、包名、库名、模式四列查过，两个建议包名均无命中，pg_compress 已被另一个项目用作包名。四页共用章节顺序 “首版任务与不做项 → 签名与对象清单 → 输入/NULL/结果/SQLSTATE → 资源与并行 → 逐包改写与去留 → 先例、向量与未验项”。架构和评审留作论据，规格首页指向对应的有效接口页。C 在签名定稿前标作候选。[目录快照][universe]

## 建议替换的 SQL 契约 {#contract}

- 使用固定模式和 trusted 安装，仅在已有 SQL 类型上提供函数与聚合，无需预加载。PG 15–19 安装同一份公开对象，只链接目标服务器已经使用的库，主要发行版构建不额外装包。公开名避开五版 pg_catalog 及其余三个模式。示例、迁移脚本和持久化表达式使用限定名。每次增加重载须复核短调用、未知类型、绑定参数、命名实参和搜索路径。
- 数据在前，伴随值其次，选择和调节项在后。对端格式用必填 format，算法用 algorithm。独立、冻结的算法可直接作函数名。估计口径写入名字。标量允许命名和尾部缺省。聚合用不同元数表达可选项，分组调用按位置，窗口调用可用已声明的参数名。单位、类型和显式 NULL 的含义逐项公布。
- bytea 定义原始字节。哈希的 text 便利入口用数据库编码，跨库校验须显式约定字符集。文本协议按协议转码。规范编码按字节相等。统计量按输入类型及排序规则比较。每个接口给出向量、标准或带版本的参考 SQL，以及须比较的值、字节、顺序或误差。
- 必填标量实参为 NULL 时传播 NULL。仅当所有实参的 NULL 都传播时标 STRICT。聚合逐项约定跳过哪些行、空组和空数组的返回。计数结果用 bigint。桶数、数组维度等有界结构参数依对应内核接口取型。
- 错误按同类内核路径编码。普通格式选项及非法编码字符通常为 22023，类型文本表示为 22P02，字符集非法序列为 22021，外部二进制坏帧为 22P03，资源硬限为 54000。谓词只将约定的数据错误转为 false。参数、超限、取消照常上报。
- 按实际行为定易变性和并行标记。聚合分别证明并行执行、部分合并、序列化和逆转移。按需注册的资源参数指明计量单位、权限、预算边界与超限行为。管理员在模块加载后验证生效值。
- 旧算法与落盘值给出可复算的改写，旧签名本身不构成交付条件。按包注明全覆盖、有条件或仍需原包。发布与下架分别验收。

## 没有查、没有测的范围 {#limits}

**实测与模型的界限。** 169 个目录对象逐个检查了类型和 NULL 结果。C 的 17 个是从具名调用和沿用的对称入口构造的模型，修饰项顺序、参数名、默认值与行集列型仍待设计者定稿。没有 SQL 名的候选能力不能列成签名。路径实验检验 OID。两种 CRC 输入另用内核函数计算实际值。Z 的格式目录和 H 的 CRC 目录只写了列含义，桩补了列声明。这两张目录及 C 模型的查询串行集均返回全 NULL 行。

**未验证。** 实跑仅 Homebrew PG 18.7/arm64。PG 15–19 的目录作静态比较，逐条内核先例以 REL_19_0 的 `5c839a2` 为准。未安装第三方扩展。迁移依据固定版本的安装 SQL、源代码及抽样输入，尚无四个新实现可作全量差分。七个 Linux 镜像查了已有日志，未重建。未做生产使用率调查、并行内存峰值、升级恢复或外部名字的全球排他性核查。建议默认预算和下架候选均待发布验收。

**复核材料。** 本机 `~/tmp/ext-site/review-collection-codex-20261201/`。签名与原始解析见 `manifest.tsv`、`resolution.tsv.gz`，242 个变更逐条见 `silent.tsv`。权限见 `review_guc.c`、`guc_probe.py`、`guc.log`。内核核对见 `core-precedents.tsv`、`agg-precedents.md`，逐包判定及固定旧源码见 `migration-evidence/migration-evidence.md`。其余探针和站点检查输出见同目录 README。

[common]: /zh/spec/extension-design/#sql
[z]: /zh/spec/pg_compression/design/
[c]: /zh/spec/archive/pg_base/review-claude/#r2
[h]: /zh/spec/pg_hash/design/
[a]: /zh/spec/pg_agg/api/
[r]: /zh/spec/pg_agg/architecture/
[xirr]: /zh/spec/pg_agg/api/#xirr
[queries]: /zh/spec/pg_agg/architecture/#queries
[namespace]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/catalog/namespace.c#L1423-L1528
[parser]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L1334-L1447
[window-null]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L530-L536
[window-args]: https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/syntax.sgml#L2765-L2770
[nan-bucket]: https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/numeric.out#L1466-L1483
[weighted-old]: https://github.com/schmidni/pg_weighted_statistics/blob/31610bc1d17b40cadab0e0d8ca5f84f42db37e22/src/weighted_quantiles.c#L221-L243
[proc]: https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat
[aggcat]: https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L576-L590
[argname]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/catalog/pg_proc.c#L492-L535
[crc-mail]: https://www.postgresql.org/message-id/flat/CAJ7c6TNMTGnqnG%3DyXXUQh9E88JDckmR45H2Q%2B%3DucaCLMOW1QQw%40mail.gmail.com
[hashlib]: https://github.com/markokr/pghashlib/blob/08d47c780d57925092f232358de5cdb96c62f45e/sql/hashlib--1.1.sql
[xxhash]: https://github.com/hatarist/pg_xxhash/blob/a12dac0d75f5e166d56780c158cf054e0732e2fd/xxhash--0.0.1.sql
[distinct-old]: https://github.com/tvondra/count_distinct/blob/ca86eff0417ea1e4d74655d192d3397d2be96b6d/sql/count_distinct--3.0.2.sql#L49
[gzip-old]: https://github.com/pramsey/pgsql-gzip/blob/7d80d7a71fe0fbda934cd156bd384b1d2f5ed8b3/pg_gzip.c#L115-L129
[gunzip-old]: https://github.com/pramsey/pgsql-gzip/blob/7d80d7a71fe0fbda934cd156bd384b1d2f5ed8b3/pg_gzip.c#L195-L223
[zstd-old]: https://github.com/grahamedgecombe/pgzstd/blob/d18100fa225ac7060ad4ee31670373f6ff2c64e0/zstd.c#L122-L146
[texteq]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/varlena.c#L1429-L1465
[row-null]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/execExprInterp.c#L3325-L3401
[convert]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/mb/mbutils.c#L510-L558
[url-mail]: https://www.postgresql.org/message-id/flat/20120425191452.GA12571%40isc.upenn.edu
[guc]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c#L4885-L4924
[guctable]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc_parameters.dat
[nodeagg]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeAgg.c#L197-L229
[readfile]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/genfile.c#L100-L119
[encode-c]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/encode.c
[input]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/misc.c#L661-L689
[array-recv]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/arrayfuncs.c#L1301-L1317
[toast]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/access/common/toast_compression.c#L87-L108
[gzip-mail]: https://www.postgresql.org/message-id/flat/PH0PR08MB7020F23D3096DA304388E6EA88C12%40PH0PR08MB7020.namprd08.prod.outlook.com
[trino-string]: https://trino.io/docs/current/functions/string.html#luhn_check
[uuid-ossp]: https://github.com/postgres/postgres/blob/REL_19_0/contrib/uuid-ossp/uuid-ossp--1.1.sql#L31-L54
[cbor]: https://www.rfc-editor.org/rfc/rfc8949.html#section-3.4
[msgpack]: https://github.com/msgpack/msgpack/blob/master/spec.md#extension-type
[mysql]: https://dev.mysql.com/doc/refman/8.4/en/encryption-functions.html#function_compress
[trino-bin]: https://trino.io/docs/current/functions/binary.html
[python-hash]: https://docs.python.org/3/library/hashlib.html#constructors
[limit]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_clause.c#L1878-L1903
[extcat]: https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_extension.h#L60-L64
[old-agg]: https://github.com/mikeizbicki/pg_agg/blob/c64ecaee6441b73b7e2ed3bbb7c56b868a789e72/pg_agg.control
[universe]: https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv
[hash-enum]: https://github.com/postgres/postgres/blob/REL_19_0/src/include/common/cryptohash.h#L18-L27
[provider]: https://github.com/postgres/postgres/blob/REL_19_0/contrib/pgcrypto/openssl.c#L161-L172
[contrib]: https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/contrib.sgml#L96
[uuid-ts]: https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/uuid.c#L744-L790
[url-old]: https://github.com/okbob/url_encode/blob/49e0fcca86a2d98589bfaf78c0d5971acc236c4c/sql/url_encode--1.2.sql
[lower-old]: https://github.com/tvondra/lower_quantile/blob/0590189f9f3fa61189e625ea321243e3066e4792/sql/lower_quantile--1.0.0.sql#L32-L54
