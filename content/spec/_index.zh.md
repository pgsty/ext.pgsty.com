---
title: "规格"
description: "按项目查阅 SQL 合同、设计决定和有版本依据的验收记录。每份规格注明适用的扩展与版本。"
weight: 50
icon: "fa-solid fa-file-code"
type: "docs"
sidebar_root_for: "self"
section_index: list
cascade: {"type": "docs"}
---

## 已发布扩展 {#released}

| 扩展 | 适用版本 | 规格与实测 |
| --- | --- | --- |
| <span id="acdat"></span>[acdat](/zh/spec/acdat/) | v0.1.1 | [匹配核心与 PostgreSQL 性能](/zh/spec/acdat/performance/) · [基准记录](/zh/spec/acdat/benchmark/) |
| <span id="pgs3"></span>[pgs3](/zh/spec/pgs3/) | v0.1.2，alpha | [设计](/zh/spec/pgs3/design/) · [架构决策](/zh/spec/pgs3/decisions/) · [验收与未达标项](/zh/spec/pgs3/acceptance/) |
| <span id="opencc"></span>[opencc](/zh/spec/opencc/) | v0.1.0 | 字典嵌入、地区路由、SQL 语义与实测性能 |

## 按项目查规格 {#proposals}

发布版本的规格引用对应源码标签。在站点源码目录运行 `make dev`，本地预览会同时列出四个在研扩展的现行合同、共同设计约定和已关闭的设计记录。
