---
title: "acdat"
description: "Compile literal rules once and scan many values for all of them in one pass. Use acdat for tagging, moderation or literal rewriting when a dictionary changes less often than the data you scan."
weight: 10
---

Compile literal rules once and scan many values for all of them in one pass. Use acdat for tagging, moderation or literal rewriting when a dictionary changes less often than the data you scan.

## How a scan works {#mechanism}

Application tables hold pattern text, stable IDs, replacements and priorities. The compiler builds a double-array trie with Aho–Corasick failure links. The resulting `acdat.machine` is an ordinary PostgreSQL value. Scan functions take it as an argument, and return a boolean, hit positions or rewritten data.

## Choose a search method {#choose}

Use [matching](/docs/acdat/usage/matching/) for exact substrings, including binary input. Use PostgreSQL full-text search for linguistic tokens, a regular expression for variable patterns, or an index on the application table to narrow candidate rows first.

## First dictionary {#start}

Follow [Getting started](/docs/acdat/getting-started/) to install the extension and try a scan.
