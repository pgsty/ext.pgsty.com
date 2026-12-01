---
title: "acdat SQL 参考"
description: "以下对象均在固定模式 acdat 下。文本和二进制重载分别接受同类型的输入与字典。"
weight: 40
---

以下对象均在固定模式 `acdat` 下。文本和二进制重载分别接受同类型的输入与字典。

## 编译字典 {#build}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `compile(patterns text[], pattern_ids bigint[], replacements text[], priorities integer[], options jsonb)` | `machine` | `NULL, NULL, NULL, {}`¹ | 按位置配对。省略 ID 时用 1..N，NULL 优先级按零处理。options 可传 NULL 或空对象。 |
| `compile(patterns bytea[], pattern_ids bigint[], replacements bytea[], priorities integer[], options jsonb)` | `machine` | `NULL, NULL, NULL, {}`¹ | 二进制数组重载，保留任意字节。 |
| `compile(text, bigint)` | aggregate → `machine` | — | 按行聚合；没有输入行时返回 NULL。 |
| `compile(text, bigint, text, integer)` | aggregate → `machine` | — | 按行聚合；没有输入行时返回 NULL。 |
| `compile(bytea, bigint)` | aggregate → `machine` | — | 按行聚合；没有输入行时返回 NULL。 |
| `compile(bytea, bigint, bytea, integer)` | aggregate → `machine` | — | 按行聚合；没有输入行时返回 NULL。 |
{.fields meta="type default"}

¹ 缺省值从 `pattern_ids` 起列出；必须传入模式数组。

## 匹配与替换 {#scan}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `contains(text, machine)` | `boolean` | — | 找到第一处命中即返回。 |
| `contains(bytea, machine)` | `boolean` | — | 找到第一处命中即返回。 |
| `matches(input text, machine machine, policy text, max_matches integer)` | `setof hit` | `'all_overlapping', 10000` | 物化命中集；消除重叠前计数。 |
| `matches(input bytea, machine machine, policy text, max_matches integer)` | `setof hit` | `'all_overlapping', 10000` | 物化命中集；消除重叠前计数。 |
| `replace(input text, machine machine, policy text, max_replacements integer, max_output_bytes bigint)` | `text` | `'leftmost_longest', 10000, 268435456` | 只改写一遍；选中 NULL 替换值或超过上限时报错。 |
| `replace(input bytea, machine machine, policy text, max_replacements integer, max_output_bytes bigint)` | `bytea` | `'leftmost_longest', 10000, 268435456` | 只改写一遍；选中 NULL 替换值或超过上限时报错。 |
{.fields meta="type default"}

## 重叠策略 {#policies}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `all_overlapping` | matches | — | 返回全部候选。 |
| `leftmost_longest` | matches / replace | — | 最左起点优先，再依次按长度降序、优先级数值升序、ID 升序和规范序号升序选择。 |
| `leftmost_priority` | matches / replace | — | 最左起点优先，随后按优先级数值升序、长度降序、ID 升序和规范序号升序选择。 |
{.fields meta="type default"}

## 检查与传输 {#inspection}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `info(machine)` | `jsonb` | — | 格式、编码、长度、计数及摘要。 |
| `export(machine)` | `bytea` | — | 导出完整字节串。 |
| `validate(bytea)` | `boolean` | — | 校验字节串。 |
| `import(bytea)` | `machine` | — | 校验并导入，非法载荷报错。 |
| `source_fingerprint(machine)` | `bytea` | — | 源规则与输入标识的摘要。 |
| `build_fingerprint(machine)` | `bytea` | — | 标识具体构建的摘要。 |
| `artifact_checksum(machine)` | `bytea` | — | 编译载荷校验值。 |
{.fields meta="type default"}

## 托管字典 {#catalog}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `publish(p_dictionary_name text, p_semantic_version bigint, p_compiled_machine machine, p_source_reference jsonb)` | `bytea` | `p_source_reference = NULL` | 发布就绪构建并返回该字典的构建 ID。 |
| `activate(p_dictionary_name text, p_build_id bytea)` | `void` | — | 切换到就绪构建。 |
| `retire_build(p_dictionary_name text, p_build_id bytea)` | `void` | — | 退役已切走的构建。 |
| `active_machine` | view | — | 当前活动载荷及名称、类型、版本、构建 ID 与信息。 |
| `dictionary` | table | — | 字典名与输入类型。 |
| `dictionary_version` | table | — | 版本、源指纹和来源。 |
| `dictionary_build` | table | — | 构建身份、格式、状态和校验值。 |
| `dictionary_build_data` | table | — | 按构建 ID 保存载荷。 |
| `active_dictionary` | table | — | 每个字典的活动指针。 |
{.fields meta="type default"}

## 类型与内部函数 {#types}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `machine` | type | — | 可外置存储的变长字典。 |
| `hit` | composite | — | 字段依次为 pattern_id bigint、start_byte integer、byte_length integer、start_char integer、char_length integer、priority integer。 |
| `machine_in(cstring)` | `acdat.machine` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `machine_out(acdat.machine)` | `cstring` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `machine_recv(internal)` | `acdat.machine` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `machine_send(acdat.machine)` | `bytea` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_compile_text_trans(internal, text, bigint, text, integer)` | `internal` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_compile_text_trans_simple(internal, text, bigint)` | `internal` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_compile_bytea_trans(internal, bytea, bigint, bytea, integer)` | `internal` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_compile_bytea_trans_simple(internal, bytea, bigint)` | `internal` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_compile_final(internal)` | `acdat.machine` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
| `_catalog_build_id(text, acdat.machine)` | `bytea` | — | 供类型 I/O、聚合状态或内部目录计算使用。 |
{.fields meta="type default"}
