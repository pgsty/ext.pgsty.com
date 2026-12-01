---
title: "opencc SQL 参考"
description: "以下名称均使用 opencc 模式。转换、检测、校对使用已安装版本内置的词典。"
weight: 30
---

以下名称均使用 `opencc` 模式。转换、检测、校对使用已安装版本内置的词典。

## 转换函数 {#conversion}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `convert(input text, config text)` | `text` | — | 使用指定配置。 |
| `localize(input text, target text, source text)` | `text` | `source = 'auto'` | 在 zh-Hans、zh-Hant、zh-CN、zh-TW、zh-HK、ja 之间选择转换链。 |
| `s2t(input text), t2s(input text)` | `text` | — | 简体 ↔ OpenCC 标准繁体 |
| `s2tw(input text), tw2s(input text)` | `text` | — | 简体 ↔ 台湾正体 |
| `s2twp(input text), tw2sp(input text)` | `text` | — | 简体 ↔ 台湾正体及用语 |
| `s2hk(input text), hk2s(input text)` | `text` | — | 简体 ↔ 香港字形 |
| `s2hkp(input text), hk2sp(input text)` | `text` | — | 简体 ↔ 香港字形及用语（开发中） |
| `t2tw(input text), tw2t(input text)` | `text` | — | 标准繁体 ↔ 台湾正体 |
| `t2hk(input text), hk2t(input text)` | `text` | — | 标准繁体 ↔ 香港字形 |
| `t2jp(input text), jp2t(input text)` | `text` | — | 日本旧字体 ↔ 新字体（实验性） |
{.fields meta="type default"}

## 检查文本 {#inspection}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `detect(input text)` | `text` | — | 返回 none、neutral、simplified、traditional、mixed 或 japanese。 |
| `script_stats(input text)` | record | — | 以整数统计 han、simplified、traditional、kana。 |
| `explain(input text, config text)` | table | — | 逐段列出 seq、source、steps、output。 |
| `ambiguities(input text, config text)` | table | — | 歧义片段的 pos、len、source、output、candidates。 |
| `candidates(word text, config text)` | `text[]` | — | 默认候选在前；没有词条时返回空数组。 |
{.fields meta="type default"}

## 视图与运维函数 {#catalog}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `configs` | view | — | name、source、target、phrases、maturity、description、loaded。loaded 随会话变化。底层函数为 `_configs()`。 |
| `routes` | view | — | 由 `_routes()` 给出 source、target、chain 与 maturity。 |
| `version()` | record | — | 扩展版本、OpenCC 版本和词典摘要；标为 STABLE。 |
| `dependents()` | table | — | kind、object、uses、action 给出直接依赖及重建语句；标为 STABLE。 |
{.fields meta="type default"}

## 预加载配置 {#configuration}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `opencc.preload` | string | `''` | 库加载时预热的配置，逗号分隔，或填 all。将 opencc 加入 shared_preload_libraries 并重启后，新后端可共享预热内存。 |
{.fields meta="type default"}

```sql
SELECT name,loaded FROM opencc.configs ORDER BY name;
```
