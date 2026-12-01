---
title: "opencc SQL reference"
description: "Qualify the following names with opencc. Conversion, detection and inspection use the dictionaries embedded in the installed release."
weight: 30
---

Qualify the following names with `opencc`. Conversion, detection and inspection use the dictionaries embedded in the installed release.

## Conversion functions {#conversion}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `convert(input text, config text)` | `text` | — | Apply one named config. |
| `localize(input text, target text, source text)` | `text` | `source = 'auto'` | Route between zh-Hans, zh-Hant, zh-CN, zh-TW, zh-HK and ja. |
| `s2t(input text), t2s(input text)` | `text` | — | Simplified ↔ OpenCC Traditional |
| `s2tw(input text), tw2s(input text)` | `text` | — | Simplified ↔ Taiwan forms |
| `s2twp(input text), tw2sp(input text)` | `text` | — | Simplified ↔ Taiwan, with phrases |
| `s2hk(input text), hk2s(input text)` | `text` | — | Simplified ↔ Hong Kong forms |
| `s2hkp(input text), hk2sp(input text)` | `text` | — | Simplified ↔ Hong Kong, with phrases (developing) |
| `t2tw(input text), tw2t(input text)` | `text` | — | OpenCC Traditional ↔ Taiwan |
| `t2hk(input text), hk2t(input text)` | `text` | — | OpenCC Traditional ↔ Hong Kong |
| `t2jp(input text), jp2t(input text)` | `text` | — | Japanese old ↔ new forms (experimental) |
{.fields meta="type default"}

## Inspect text {#inspection}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `detect(input text)` | `text` | — | Returns none, neutral, simplified, traditional, mixed or japanese. |
| `script_stats(input text)` | record | — | Counts han, simplified, traditional and kana as integers. |
| `explain(input text, config text)` | table | — | seq, source, steps, output for each segment. |
| `ambiguities(input text, config text)` | table | — | pos, len, source, output, candidates for ambiguous spans. |
| `candidates(word text, config text)` | `text[]` | — | Default first; empty array if absent. |
{.fields meta="type default"}

## Views and operations {#catalog}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `configs` | view | — | name, source, target, phrases, maturity, description, loaded; loaded is per backend. Backed by `_configs()`. |
| `routes` | view | — | source, target, chain and maturity from `_routes()`. |
| `version()` | record | — | Extension version, OpenCC version and dictionary digest; STABLE. |
| `dependents()` | table | — | Direct catalog dependencies and rebuild SQL in kind, object, uses and action; STABLE. |
{.fields meta="type default"}

## Preload setting {#configuration}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `opencc.preload` | string | `''` | Comma-separated configs or all to prepare when the library loads. A restart with opencc in shared_preload_libraries shares prepared pages with child processes. |
{.fields meta="type default"}

```sql
SELECT name,loaded FROM opencc.configs ORDER BY name;
```
