# MyEXT 独立审查提示词

将下表中与目标扩展对应的**整份文件**交给审查者，工作目录选 `/Users/vonng/myext`。每份都给出合同、正式验收入口、独立对照和需要交付的证据，可以单独执行。

| 扩展 | 审查重点 |
| --- | --- |
| [pg_compression](review/pg_compression.md) | 四种标准帧、zstd 字典、预算和互操作 |
| [pg_codec](review/pg_codec.md) | 可逆表示、规范写法、字符集与已发短码 |
| [pg_hash](review/pg_hash.md) | 逐位稳定性、112 个 CRC 模型、旧值重算与跨架构一致性 |
| [pg_agg](review/pg_agg.md) | 六环精确语义、移动状态、并行、升级和三项窗口性能门槛 |

## 已关闭的任务

| 记录 | 保留的内容 | 现行入口 |
| --- | --- | --- |
| [建站与文档迁移](archive/site-migration/EXT_SITE_PLAN.md) | 原始方案、范围与执行提示词。站点及本地迁移已交付 | [站点维护与构建](../README.md) |
| [最初的调研与横评](archive/spec-research/collection-review.md) | 候选命名、范围和设计比较 | [归档规格](../content/spec/archive/_index.zh.md) |
| [四仓首轮开发任务](archive/extension-dev/common.md) | 首版实现与分环验收的原始条件 | [共同设计约定](../content/spec/extension-design.zh.md)及各源码仓库的 `ACCEPTANCE.md` |

站点提交 `323beee` 保存归档前的规格字节。验收账本里的历史 SHA-256 应与该轮对应的原件核对，当前合同随实现及实测勘误维护。
