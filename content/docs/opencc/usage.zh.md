---
title: "文本转换与校对"
description: "转换规则已知时直接选配置；需要地区词汇互转时，明确给出来源和目标地区。校对人员可以逐段查看词典选择。"
weight: 20
---

转换规则已知时直接选配置；需要地区词汇互转时，明确给出来源和目标地区。校对人员可以逐段查看词典选择。

## 字形与词汇 {#convert}

```sql
SELECT opencc.convert('海内存知己，安装内存条','s2twp');
SELECT opencc.s2t('安装内存条'),opencc.s2twp('安装内存条');
```

包装函数调用对应配置的 convert，可内联。带地区词汇的配置会按词组上下文转换。

## 地区路由 {#regions}

```sql
SELECT opencc.localize('滑鼠裡面的矽二極體壞了','zh-CN',source=>'zh-TW');
SELECT source,target,chain FROM opencc.routes WHERE target='zh-HK';
```

自动检测只能判断文字体系。台湾用语转大陆用语时请显式传 `zh-TW`。脚本标签只处理字形，地区标签也处理词汇；地区标签不区分大小写，连字符也可写作下划线。

## 辨认文字与校对 {#inspect}

```sql
SELECT opencc.detect('中文'), * FROM opencc.script_stats('汉漢かな');
SELECT * FROM opencc.ambiguities('大战文丑的时候，他的头发很干燥','s2t');
SELECT * FROM opencc.explain('数据库连接池','s2twp');
SELECT opencc.candidates('文丑','s2t');
```

共用汉字可能得到 neutral；用整句比孤字更适合判断。校对时先筛出一对多词条，再结合上下文、候选词和各转换阶段的结果作决定。

## 生成列与升级 {#stored}

```sql
CREATE TEMP TABLE ext_article(body text, body_tw text GENERATED ALWAYS AS (opencc.s2twp(body)) STORED);
INSERT INTO ext_article(body) VALUES ('安装内存条');
SELECT body_tw FROM ext_article;
SELECT kind,object,action FROM opencc.dependents();
```

PG18 上使用扩展函数的生成列须明确写 STORED。词典变更后，逐项检查表达式索引、生成列、约束和物化视图的重建建议。封装在业务函数中的间接依赖还需自行盘点。卸载扩展后，空的固定模式仍会保留。

## 会话内存 {#memory}

每个后端会缓存用过的转换器。大量连接使用相同配置时，可在启动时预载常用配置，让后续进程共享内存页。在当前会话用 configs 视图查看 loaded。

函数签名与默认值见[SQL 参考](/zh/docs/opencc/reference/#configuration).

[首版内存与吞吐测量](/zh/release/opencc/0.1.0/#measurements)。
