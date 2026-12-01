---
title: "Maintenance, licenses and credits"
description: "PGSTY develops acdat, pgs3 and pg_opencc for PostgreSQL. The Vchord and Mooncake suites have their own documentation."
weight: 90
---

Find the source repository, release policy and license for each project.

## Maintenance and support {#support}

PGSTY maintains all three repositories. Report problems in the relevant tracker. Include the PostgreSQL version, extension version, a minimal example, expected result and actual output.

[acdat issues](https://github.com/pgsty/acdat/issues) · [pgs3 issues](https://github.com/pgsty/pgs3/issues) · [opencc issues](https://github.com/pgsty/pg_opencc/issues)

## Versions and compatibility {#releases}

User guides describe the latest tagged release. Check release notes for historical SQL upgrade paths and the download matrix for package availability. The current CI or release acceptance range and the available Linux packages can differ.

## Source and engineering records {#sources}

Extension repositories retain build entry points, SQL, source, tests, license and changelog. In pgs3, `src/` contains workers and protocol code, `sql/` owns object semantics, and `tests/` contains client and database suites. Engineering design, acceptance and performance records are in [/spec/](/spec/).

## Licenses {#licenses}

Site documentation uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Current acdat, pgs3 and pg_opencc source releases use Apache-2.0. For pg_opencc, OpenCC uses Apache-2.0, marisa-trie offers BSD-2-Clause or LGPL-2.1-or-later, darts-clone uses BSD-2-Clause and RapidJSON uses MIT. TCLAP (MIT) is a build dependency. The tagged [NOTICE](https://github.com/pgsty/pg_opencc/blob/v0.1.0/NOTICE) records the bundled sources.

## Credits and origins {#credits}

acdat grew from Ruohang Feng’s 2018 Go benchmark library [Vonng/ac](https://github.com/Vonng/ac). Carbo Kuo and the [OpenCC contributors](https://github.com/BYVoid/OpenCC) maintain the conversion engine and dictionaries. TensorChord initiated Vchord and Mooncake Labs initiated Mooncake.
