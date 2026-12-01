---
title: "维护、许可证与致谢"
description: "这里收录 PGSTY 自主开发的 acdat、pgs3、pg_opencc，并提供 PGSTY 接手维护的 Vchord 和 Mooncake 系列文档入口。"
weight: 90
---

在这里查找各项目的源码、版本政策与授权。

## 维护与反馈 {#support}

PGSTY 维护这三个仓库。请在对应仓库反馈，附 PostgreSQL 版本、扩展版本、最小示例以及预期与实际结果。

[acdat issues](https://github.com/pgsty/acdat/issues) · [pgs3 issues](https://github.com/pgsty/pgs3/issues) · [opencc issues](https://github.com/pgsty/pg_opencc/issues)

## 版本与兼容性 {#releases}

用户指南对应最新发布标签，历史 SQL 升级路径见发布说明。CI 或发布验收覆盖范围与 Linux 发包范围须分别核对。

## 源码与工程记录 {#sources}

扩展仓库保留构建入口、SQL、源码、测试、许可证和变更日志。pgs3 的 src/ 包含 worker 与协议实现，sql/ 定义对象语义，tests/ 存放数据库与客户端测试。设计、验收与性能记录可从[工程文档](/zh/spec/)查阅。

## 许可证 {#licenses}

站点文档遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。三个自主扩展的当前源码版本采用 Apache-2.0。pg_opencc 捆绑的 OpenCC 为 Apache-2.0，marisa-trie 可选 BSD-2-Clause 或 LGPL-2.1-or-later，darts-clone 为 BSD-2-Clause，RapidJSON 为 MIT。构建工具依赖 TCLAP（MIT）。详见发行标签内的 [NOTICE](https://github.com/pgsty/pg_opencc/blob/v0.1.0/NOTICE)。

## 致谢与来源 {#credits}

acdat 源自冯若航 2018 年编写的 Go 基准库 [Vonng/ac](https://github.com/Vonng/ac)。感谢郭家宝和 [OpenCC 贡献者](https://github.com/BYVoid/OpenCC)维护转换引擎与词典。Vchord 系列由 TensorChord 发起，Mooncake 系列的原作者为 Mooncake Labs。
