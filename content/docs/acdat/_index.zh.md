---
title: "acdat"
description: "把一批字面规则编译成字典，可以用一次扫描完成整批匹配。字典更新频率低、待扫文本多时，适合用来打标签、筛选或替换。"
weight: 10
icon: fa-solid fa-diagram-project
linkTitle: ACDAT
sidebar_root_for: self
---

## 一次扫描如何工作 {#mechanism}

规则表由应用维护，保存字面模式、业务 ID、替换值和优先级。编译器用双数组 Trie 和 Aho–Corasick 失配链接生成 `acdat.machine`。把这个值传给扫描函数，即可判断是否命中、取出命中位置或生成替换结果。

## 选择检索方式 {#choose}

字面子串和二进制模式见[匹配指南](/zh/docs/acdat/usage/matching/)。按词检索用全文搜索，模式带通配和结构用正则。能靠业务索引缩小候选行时，先筛再扫。

## 第一个字典 {#start}

先按[快速上手](/zh/docs/acdat/getting-started/)安装扩展，编译字典并执行第一次扫描。
