---
title: Package downloads
description: Find RPM and DEB packages by PostgreSQL major, distribution and architecture.
weight: 20
type: docs
page_width: wide
sidebar_enabled: false
body_class: td-download-page
---

Find RPM and DEB packages by PostgreSQL major, distribution and architecture.

## Install {#install}

```bash
pig repo add pgsql -u
pig ext add acdat pgs3 opencc
```

Select the extensions you use. N/A marks a combination without a package.

## acdat {#acdat}

[Installation guide](/docs/acdat/getting-started/) · [Package catalog](https://pgext.cloud/e/acdat/)

| **Linux** / **PG** |                  **PG19**                   |                  **PG18**                   |                  **PG17**                   |                  **PG16**                   |                  **PG15**                   |
|:------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|
| {{< os "el8.x86_64" >}} | {{< bg "N/A" "acdat_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "el8.aarch64" >}} | {{< bg "N/A" "acdat_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "el9.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "acdat_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "el9.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "acdat_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "el10.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "acdat_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "el10.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "acdat_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "acdat_15 : AVAIL 1" "green" >}} |
| {{< os "d12.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "d12.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "d13.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "d13.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u22.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u22.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u24.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u24.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u26.x86_64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
| {{< os "u26.aarch64" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-19-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-18-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-17-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-16-acdat : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "postgresql-15-acdat : AVAIL 1" "green" >}} |
{.matrix .wide .expand}

### Package files {#acdat-packages}

{{< tabs group="pgmajor" >}}
{{< tab label="PG19" value="pg19" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `acdat_19` | `0.1.1` | {{< os "el9.x86_64" >}} | pigsty | 117.5 KiB | [acdat_19-0.1.1-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/acdat_19-0.1.1-1PGSTY.el9.x86_64.rpm) |
| `acdat_19` | `0.1.1` | {{< os "el9.aarch64" >}} | pigsty | 116.3 KiB | [acdat_19-0.1.1-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/acdat_19-0.1.1-1PGSTY.el9.aarch64.rpm) |
| `acdat_19` | `0.1.1` | {{< os "el10.x86_64" >}} | pigsty | 121.4 KiB | [acdat_19-0.1.1-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/acdat_19-0.1.1-1PGSTY.el10.x86_64.rpm) |
| `acdat_19` | `0.1.1` | {{< os "el10.aarch64" >}} | pigsty | 120.1 KiB | [acdat_19-0.1.1-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/acdat_19-0.1.1-1PGSTY.el10.aarch64.rpm) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "d12.x86_64" >}} | pigsty | 110.3 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~bookworm_amd64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "d12.aarch64" >}} | pigsty | 107.7 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~bookworm_arm64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "d13.x86_64" >}} | pigsty | 111.6 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~trixie_amd64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "d13.aarch64" >}} | pigsty | 109.3 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~trixie_arm64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u22.x86_64" >}} | pigsty | 116.3 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~jammy_amd64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u22.aarch64" >}} | pigsty | 115.0 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~jammy_arm64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u24.x86_64" >}} | pigsty | 112.2 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~noble_amd64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u24.aarch64" >}} | pigsty | 111.0 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~noble_arm64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u26.x86_64" >}} | pigsty | 113.0 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~resolute_amd64.deb) |
| `postgresql-19-acdat` | `0.1.1` | {{< os "u26.aarch64" >}} | pigsty | 112.0 KiB | [postgresql-19-acdat_0.1.1-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-19-acdat_0.1.1-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG18" value="pg18" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `acdat_18` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 118.3 KiB | [acdat_18-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/acdat_18-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `acdat_18` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 115.7 KiB | [acdat_18-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/acdat_18-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `acdat_18` | `0.1.1` | {{< os "el9.x86_64" >}} | pigsty | 117.3 KiB | [acdat_18-0.1.1-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/acdat_18-0.1.1-1PGSTY.el9.x86_64.rpm) |
| `acdat_18` | `0.1.1` | {{< os "el9.aarch64" >}} | pigsty | 116.4 KiB | [acdat_18-0.1.1-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/acdat_18-0.1.1-1PGSTY.el9.aarch64.rpm) |
| `acdat_18` | `0.1.1` | {{< os "el10.x86_64" >}} | pigsty | 121.2 KiB | [acdat_18-0.1.1-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/acdat_18-0.1.1-1PGSTY.el10.x86_64.rpm) |
| `acdat_18` | `0.1.1` | {{< os "el10.aarch64" >}} | pigsty | 120.0 KiB | [acdat_18-0.1.1-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/acdat_18-0.1.1-1PGSTY.el10.aarch64.rpm) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "d12.x86_64" >}} | pigsty | 110.2 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~bookworm_amd64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "d12.aarch64" >}} | pigsty | 107.6 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~bookworm_arm64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "d13.x86_64" >}} | pigsty | 111.1 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~trixie_amd64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "d13.aarch64" >}} | pigsty | 109.1 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~trixie_arm64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u22.x86_64" >}} | pigsty | 116.2 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~jammy_amd64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u22.aarch64" >}} | pigsty | 114.9 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~jammy_arm64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u24.x86_64" >}} | pigsty | 111.7 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~noble_amd64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u24.aarch64" >}} | pigsty | 110.8 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~noble_arm64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u26.x86_64" >}} | pigsty | 112.7 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~resolute_amd64.deb) |
| `postgresql-18-acdat` | `0.1.1` | {{< os "u26.aarch64" >}} | pigsty | 111.8 KiB | [postgresql-18-acdat_0.1.1-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-18-acdat_0.1.1-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG17" value="pg17" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `acdat_17` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 118.2 KiB | [acdat_17-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/acdat_17-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `acdat_17` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 115.6 KiB | [acdat_17-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/acdat_17-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `acdat_17` | `0.1.1` | {{< os "el9.x86_64" >}} | pigsty | 117.3 KiB | [acdat_17-0.1.1-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/acdat_17-0.1.1-1PGSTY.el9.x86_64.rpm) |
| `acdat_17` | `0.1.1` | {{< os "el9.aarch64" >}} | pigsty | 116.2 KiB | [acdat_17-0.1.1-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/acdat_17-0.1.1-1PGSTY.el9.aarch64.rpm) |
| `acdat_17` | `0.1.1` | {{< os "el10.x86_64" >}} | pigsty | 121.0 KiB | [acdat_17-0.1.1-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/acdat_17-0.1.1-1PGSTY.el10.x86_64.rpm) |
| `acdat_17` | `0.1.1` | {{< os "el10.aarch64" >}} | pigsty | 119.8 KiB | [acdat_17-0.1.1-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/acdat_17-0.1.1-1PGSTY.el10.aarch64.rpm) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "d12.x86_64" >}} | pigsty | 110.1 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~bookworm_amd64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "d12.aarch64" >}} | pigsty | 107.7 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~bookworm_arm64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "d13.x86_64" >}} | pigsty | 111.4 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~trixie_amd64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "d13.aarch64" >}} | pigsty | 109.1 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~trixie_arm64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u22.x86_64" >}} | pigsty | 122.4 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~jammy_amd64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u22.aarch64" >}} | pigsty | 121.0 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~jammy_arm64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u24.x86_64" >}} | pigsty | 111.7 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~noble_amd64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u24.aarch64" >}} | pigsty | 110.8 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~noble_arm64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u26.x86_64" >}} | pigsty | 112.7 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~resolute_amd64.deb) |
| `postgresql-17-acdat` | `0.1.1` | {{< os "u26.aarch64" >}} | pigsty | 111.8 KiB | [postgresql-17-acdat_0.1.1-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-17-acdat_0.1.1-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG16" value="pg16" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `acdat_16` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 118.2 KiB | [acdat_16-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/acdat_16-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `acdat_16` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 115.6 KiB | [acdat_16-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/acdat_16-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `acdat_16` | `0.1.1` | {{< os "el9.x86_64" >}} | pigsty | 117.3 KiB | [acdat_16-0.1.1-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/acdat_16-0.1.1-1PGSTY.el9.x86_64.rpm) |
| `acdat_16` | `0.1.1` | {{< os "el9.aarch64" >}} | pigsty | 116.2 KiB | [acdat_16-0.1.1-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/acdat_16-0.1.1-1PGSTY.el9.aarch64.rpm) |
| `acdat_16` | `0.1.1` | {{< os "el10.x86_64" >}} | pigsty | 121.0 KiB | [acdat_16-0.1.1-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/acdat_16-0.1.1-1PGSTY.el10.x86_64.rpm) |
| `acdat_16` | `0.1.1` | {{< os "el10.aarch64" >}} | pigsty | 119.8 KiB | [acdat_16-0.1.1-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/acdat_16-0.1.1-1PGSTY.el10.aarch64.rpm) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "d12.x86_64" >}} | pigsty | 110.2 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~bookworm_amd64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "d12.aarch64" >}} | pigsty | 107.6 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~bookworm_arm64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "d13.x86_64" >}} | pigsty | 111.4 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~trixie_amd64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "d13.aarch64" >}} | pigsty | 109.1 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~trixie_arm64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u22.x86_64" >}} | pigsty | 122.3 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~jammy_amd64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u22.aarch64" >}} | pigsty | 120.9 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~jammy_arm64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u24.x86_64" >}} | pigsty | 111.8 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~noble_amd64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u24.aarch64" >}} | pigsty | 110.8 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~noble_arm64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u26.x86_64" >}} | pigsty | 112.7 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~resolute_amd64.deb) |
| `postgresql-16-acdat` | `0.1.1` | {{< os "u26.aarch64" >}} | pigsty | 111.8 KiB | [postgresql-16-acdat_0.1.1-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-16-acdat_0.1.1-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG15" value="pg15" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `acdat_15` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 118.8 KiB | [acdat_15-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/acdat_15-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `acdat_15` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 116.1 KiB | [acdat_15-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/acdat_15-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `acdat_15` | `0.1.1` | {{< os "el9.x86_64" >}} | pigsty | 119.2 KiB | [acdat_15-0.1.1-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/acdat_15-0.1.1-1PGSTY.el9.x86_64.rpm) |
| `acdat_15` | `0.1.1` | {{< os "el9.aarch64" >}} | pigsty | 118.1 KiB | [acdat_15-0.1.1-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/acdat_15-0.1.1-1PGSTY.el9.aarch64.rpm) |
| `acdat_15` | `0.1.1` | {{< os "el10.x86_64" >}} | pigsty | 122.8 KiB | [acdat_15-0.1.1-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/acdat_15-0.1.1-1PGSTY.el10.x86_64.rpm) |
| `acdat_15` | `0.1.1` | {{< os "el10.aarch64" >}} | pigsty | 121.6 KiB | [acdat_15-0.1.1-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/acdat_15-0.1.1-1PGSTY.el10.aarch64.rpm) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "d12.x86_64" >}} | pigsty | 110.9 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~bookworm_amd64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "d12.aarch64" >}} | pigsty | 108.2 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~bookworm_arm64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "d13.x86_64" >}} | pigsty | 111.6 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~trixie_amd64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "d13.aarch64" >}} | pigsty | 109.6 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~trixie_arm64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u22.x86_64" >}} | pigsty | 123.9 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~jammy_amd64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u22.aarch64" >}} | pigsty | 122.7 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~jammy_arm64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u24.x86_64" >}} | pigsty | 113.5 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~noble_amd64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u24.aarch64" >}} | pigsty | 112.6 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~noble_arm64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u26.x86_64" >}} | pigsty | 114.2 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~resolute_amd64.deb) |
| `postgresql-15-acdat` | `0.1.1` | {{< os "u26.aarch64" >}} | pigsty | 113.6 KiB | [postgresql-15-acdat_0.1.1-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/a/acdat/postgresql-15-acdat_0.1.1-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}{{< /tabs >}}

## pgs3 {#pgs3}

[Installation guide](/docs/pgs3/installation/) · [Package catalog](https://pgext.cloud/e/pgs3/)

| **Linux** / **PG** |                  **PG19**                   |                  **PG18**                   |                  **PG17**                   |                  **PG16**                   |                  **PG15**                   |
|:------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|
| {{< os "el8.x86_64" >}} | {{< bg "N/A" "pgs3_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.1" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "el8.aarch64" >}} | {{< bg "N/A" "pgs3_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.1" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.1" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "el9.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "el9.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "el10.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "el10.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "pgs3_17 : AVAIL 1" "green" >}} | {{< bg "N/A" "pgs3_16 : N/A 0" "gray" >}} | {{< bg "N/A" "pgs3_15 : N/A 0" "gray" >}} |
| {{< os "d12.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "d12.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "d13.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "d13.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u22.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u22.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u24.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u24.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u26.x86_64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
| {{< os "u26.aarch64" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-19-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-18-pgs3 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.2" "postgresql-17-pgs3 : AVAIL 1" "green" >}} | {{< bg "N/A" "postgresql-16-pgs3 : N/A 0" "gray" >}} | {{< bg "N/A" "postgresql-15-pgs3 : N/A 0" "gray" >}} |
{.matrix .wide .expand}

### Package files {#pgs3-packages}

{{< tabs group="pgmajor" >}}
{{< tab label="PG19" value="pg19" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pgs3_19` | `0.1.2` | {{< os "el9.x86_64" >}} | pigsty | 692.8 KiB | [pgs3_19-0.1.2-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pgs3_19-0.1.2-1PGSTY.el9.x86_64.rpm) |
| `pgs3_19` | `0.1.2` | {{< os "el9.aarch64" >}} | pigsty | 667.5 KiB | [pgs3_19-0.1.2-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pgs3_19-0.1.2-1PGSTY.el9.aarch64.rpm) |
| `pgs3_19` | `0.1.2` | {{< os "el10.x86_64" >}} | pigsty | 693.2 KiB | [pgs3_19-0.1.2-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pgs3_19-0.1.2-1PGSTY.el10.x86_64.rpm) |
| `pgs3_19` | `0.1.2` | {{< os "el10.aarch64" >}} | pigsty | 668.6 KiB | [pgs3_19-0.1.2-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pgs3_19-0.1.2-1PGSTY.el10.aarch64.rpm) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "d12.x86_64" >}} | pigsty | 609.9 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "d12.aarch64" >}} | pigsty | 545.9 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "d13.x86_64" >}} | pigsty | 609.9 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~trixie_amd64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "d13.aarch64" >}} | pigsty | 545.1 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~trixie_arm64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u22.x86_64" >}} | pigsty | 658.4 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~jammy_amd64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u22.aarch64" >}} | pigsty | 629.8 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~jammy_arm64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u24.x86_64" >}} | pigsty | 652.9 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~noble_amd64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u24.aarch64" >}} | pigsty | 624.9 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~noble_arm64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u26.x86_64" >}} | pigsty | 652.0 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~resolute_amd64.deb) |
| `postgresql-19-pgs3` | `0.1.2` | {{< os "u26.aarch64" >}} | pigsty | 623.8 KiB | [postgresql-19-pgs3_0.1.2-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-19-pgs3_0.1.2-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG18" value="pg18" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pgs3_18` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 919.2 KiB | [pgs3_18-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pgs3_18-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `pgs3_18` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 740.1 KiB | [pgs3_18-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pgs3_18-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `pgs3_18` | `0.1.2` | {{< os "el9.x86_64" >}} | pigsty | 689.3 KiB | [pgs3_18-0.1.2-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pgs3_18-0.1.2-1PGSTY.el9.x86_64.rpm) |
| `pgs3_18` | `0.1.2` | {{< os "el9.aarch64" >}} | pigsty | 665.0 KiB | [pgs3_18-0.1.2-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pgs3_18-0.1.2-1PGSTY.el9.aarch64.rpm) |
| `pgs3_18` | `0.1.2` | {{< os "el10.x86_64" >}} | pigsty | 689.9 KiB | [pgs3_18-0.1.2-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pgs3_18-0.1.2-1PGSTY.el10.x86_64.rpm) |
| `pgs3_18` | `0.1.2` | {{< os "el10.aarch64" >}} | pigsty | 664.9 KiB | [pgs3_18-0.1.2-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pgs3_18-0.1.2-1PGSTY.el10.aarch64.rpm) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "d12.x86_64" >}} | pigsty | 608.2 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "d12.aarch64" >}} | pigsty | 543.2 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "d13.x86_64" >}} | pigsty | 608.3 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~trixie_amd64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "d13.aarch64" >}} | pigsty | 543.9 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~trixie_arm64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u22.x86_64" >}} | pigsty | 656.0 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~jammy_amd64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u22.aarch64" >}} | pigsty | 627.5 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~jammy_arm64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u24.x86_64" >}} | pigsty | 650.3 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~noble_amd64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u24.aarch64" >}} | pigsty | 623.0 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~noble_arm64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u26.x86_64" >}} | pigsty | 649.3 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~resolute_amd64.deb) |
| `postgresql-18-pgs3` | `0.1.2` | {{< os "u26.aarch64" >}} | pigsty | 621.8 KiB | [postgresql-18-pgs3_0.1.2-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-18-pgs3_0.1.2-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG17" value="pg17" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pgs3_17` | `0.1.1` | {{< os "el8.x86_64" >}} | pigsty | 919.1 KiB | [pgs3_17-0.1.1-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pgs3_17-0.1.1-1PGSTY.el8.x86_64.rpm) |
| `pgs3_17` | `0.1.1` | {{< os "el8.aarch64" >}} | pigsty | 740.0 KiB | [pgs3_17-0.1.1-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pgs3_17-0.1.1-1PGSTY.el8.aarch64.rpm) |
| `pgs3_17` | `0.1.2` | {{< os "el9.x86_64" >}} | pigsty | 686.1 KiB | [pgs3_17-0.1.2-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pgs3_17-0.1.2-1PGSTY.el9.x86_64.rpm) |
| `pgs3_17` | `0.1.2` | {{< os "el9.aarch64" >}} | pigsty | 660.9 KiB | [pgs3_17-0.1.2-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pgs3_17-0.1.2-1PGSTY.el9.aarch64.rpm) |
| `pgs3_17` | `0.1.2` | {{< os "el10.x86_64" >}} | pigsty | 686.5 KiB | [pgs3_17-0.1.2-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pgs3_17-0.1.2-1PGSTY.el10.x86_64.rpm) |
| `pgs3_17` | `0.1.2` | {{< os "el10.aarch64" >}} | pigsty | 661.4 KiB | [pgs3_17-0.1.2-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pgs3_17-0.1.2-1PGSTY.el10.aarch64.rpm) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "d12.x86_64" >}} | pigsty | 605.0 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~bookworm_amd64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "d12.aarch64" >}} | pigsty | 542.6 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~bookworm_arm64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "d13.x86_64" >}} | pigsty | 606.0 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~trixie_amd64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "d13.aarch64" >}} | pigsty | 541.9 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~trixie_arm64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u22.x86_64" >}} | pigsty | 653.4 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~jammy_amd64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u22.aarch64" >}} | pigsty | 625.3 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~jammy_arm64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u24.x86_64" >}} | pigsty | 647.1 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~noble_amd64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u24.aarch64" >}} | pigsty | 620.1 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~noble_arm64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u26.x86_64" >}} | pigsty | 646.9 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~resolute_amd64.deb) |
| `postgresql-17-pgs3` | `0.1.2` | {{< os "u26.aarch64" >}} | pigsty | 618.8 KiB | [postgresql-17-pgs3_0.1.2-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pgs3/postgresql-17-pgs3_0.1.2-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}{{< /tabs >}}

## opencc {#opencc}

[Installation guide](/docs/opencc/installation/) · [Package catalog](https://pgext.cloud/e/opencc/)

| **Linux** / **PG** |                  **PG19**                   |                  **PG18**                   |                  **PG17**                   |                  **PG16**                   |                  **PG15**                   |
|:------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|:-------------------------------------------:|
| {{< os "el8.x86_64" >}} | {{< bg "N/A" "pg_opencc_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "el8.aarch64" >}} | {{< bg "N/A" "pg_opencc_19 : N/A 0" "gray" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "el9.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "el9.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "el10.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "el10.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_19 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_18 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_17 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_16 : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "pg_opencc_15 : AVAIL 1" "green" >}} |
| {{< os "d12.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "d12.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "d13.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "d13.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u22.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u22.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u24.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u24.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u26.x86_64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
| {{< os "u26.aarch64" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-19-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-18-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-17-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-16-opencc : AVAIL 1" "green" >}} | {{< bg "PIGSTY 0.1.0" "postgresql-15-opencc : AVAIL 1" "green" >}} |
{.matrix .wide .expand}

### Package files {#opencc-packages}

{{< tabs group="pgmajor" >}}
{{< tab label="PG19" value="pg19" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pg_opencc_19` | `0.1.0` | {{< os "el9.x86_64" >}} | pigsty | 798.8 KiB | [pg_opencc_19-0.1.0-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pg_opencc_19-0.1.0-1PGSTY.el9.x86_64.rpm) |
| `pg_opencc_19` | `0.1.0` | {{< os "el9.aarch64" >}} | pigsty | 781.2 KiB | [pg_opencc_19-0.1.0-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pg_opencc_19-0.1.0-1PGSTY.el9.aarch64.rpm) |
| `pg_opencc_19` | `0.1.0` | {{< os "el10.x86_64" >}} | pigsty | 812.8 KiB | [pg_opencc_19-0.1.0-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pg_opencc_19-0.1.0-1PGSTY.el10.x86_64.rpm) |
| `pg_opencc_19` | `0.1.0` | {{< os "el10.aarch64" >}} | pigsty | 790.0 KiB | [pg_opencc_19-0.1.0-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pg_opencc_19-0.1.0-1PGSTY.el10.aarch64.rpm) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "d12.x86_64" >}} | pigsty | 783.6 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~bookworm_amd64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "d12.aarch64" >}} | pigsty | 748.8 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~bookworm_arm64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "d13.x86_64" >}} | pigsty | 802.5 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~trixie_amd64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "d13.aarch64" >}} | pigsty | 763.5 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~trixie_arm64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u22.x86_64" >}} | pigsty | 774.5 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~jammy_amd64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u22.aarch64" >}} | pigsty | 764.2 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~jammy_arm64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u24.x86_64" >}} | pigsty | 763.0 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~noble_amd64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u24.aarch64" >}} | pigsty | 752.6 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~noble_arm64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u26.x86_64" >}} | pigsty | 769.8 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~resolute_amd64.deb) |
| `postgresql-19-opencc` | `0.1.0` | {{< os "u26.aarch64" >}} | pigsty | 761.9 KiB | [postgresql-19-opencc_0.1.0-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-19-opencc_0.1.0-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG18" value="pg18" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pg_opencc_18` | `0.1.0` | {{< os "el8.x86_64" >}} | pigsty | 890.4 KiB | [pg_opencc_18-0.1.0-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pg_opencc_18-0.1.0-1PGSTY.el8.x86_64.rpm) |
| `pg_opencc_18` | `0.1.0` | {{< os "el8.aarch64" >}} | pigsty | 850.7 KiB | [pg_opencc_18-0.1.0-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pg_opencc_18-0.1.0-1PGSTY.el8.aarch64.rpm) |
| `pg_opencc_18` | `0.1.0` | {{< os "el9.x86_64" >}} | pigsty | 798.7 KiB | [pg_opencc_18-0.1.0-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pg_opencc_18-0.1.0-1PGSTY.el9.x86_64.rpm) |
| `pg_opencc_18` | `0.1.0` | {{< os "el9.aarch64" >}} | pigsty | 781.0 KiB | [pg_opencc_18-0.1.0-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pg_opencc_18-0.1.0-1PGSTY.el9.aarch64.rpm) |
| `pg_opencc_18` | `0.1.0` | {{< os "el10.x86_64" >}} | pigsty | 813.0 KiB | [pg_opencc_18-0.1.0-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pg_opencc_18-0.1.0-1PGSTY.el10.x86_64.rpm) |
| `pg_opencc_18` | `0.1.0` | {{< os "el10.aarch64" >}} | pigsty | 790.5 KiB | [pg_opencc_18-0.1.0-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pg_opencc_18-0.1.0-1PGSTY.el10.aarch64.rpm) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "d12.x86_64" >}} | pigsty | 783.9 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~bookworm_amd64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "d12.aarch64" >}} | pigsty | 749.6 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~bookworm_arm64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "d13.x86_64" >}} | pigsty | 802.6 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~trixie_amd64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "d13.aarch64" >}} | pigsty | 764.2 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~trixie_arm64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u22.x86_64" >}} | pigsty | 774.9 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~jammy_amd64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u22.aarch64" >}} | pigsty | 764.1 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~jammy_arm64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u24.x86_64" >}} | pigsty | 764.0 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~noble_amd64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u24.aarch64" >}} | pigsty | 753.6 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~noble_arm64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u26.x86_64" >}} | pigsty | 770.2 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~resolute_amd64.deb) |
| `postgresql-18-opencc` | `0.1.0` | {{< os "u26.aarch64" >}} | pigsty | 761.9 KiB | [postgresql-18-opencc_0.1.0-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-18-opencc_0.1.0-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG17" value="pg17" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pg_opencc_17` | `0.1.0` | {{< os "el8.x86_64" >}} | pigsty | 890.4 KiB | [pg_opencc_17-0.1.0-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pg_opencc_17-0.1.0-1PGSTY.el8.x86_64.rpm) |
| `pg_opencc_17` | `0.1.0` | {{< os "el8.aarch64" >}} | pigsty | 850.8 KiB | [pg_opencc_17-0.1.0-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pg_opencc_17-0.1.0-1PGSTY.el8.aarch64.rpm) |
| `pg_opencc_17` | `0.1.0` | {{< os "el9.x86_64" >}} | pigsty | 798.7 KiB | [pg_opencc_17-0.1.0-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pg_opencc_17-0.1.0-1PGSTY.el9.x86_64.rpm) |
| `pg_opencc_17` | `0.1.0` | {{< os "el9.aarch64" >}} | pigsty | 780.9 KiB | [pg_opencc_17-0.1.0-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pg_opencc_17-0.1.0-1PGSTY.el9.aarch64.rpm) |
| `pg_opencc_17` | `0.1.0` | {{< os "el10.x86_64" >}} | pigsty | 813.0 KiB | [pg_opencc_17-0.1.0-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pg_opencc_17-0.1.0-1PGSTY.el10.x86_64.rpm) |
| `pg_opencc_17` | `0.1.0` | {{< os "el10.aarch64" >}} | pigsty | 790.3 KiB | [pg_opencc_17-0.1.0-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pg_opencc_17-0.1.0-1PGSTY.el10.aarch64.rpm) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "d12.x86_64" >}} | pigsty | 784.2 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~bookworm_amd64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "d12.aarch64" >}} | pigsty | 749.3 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~bookworm_arm64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "d13.x86_64" >}} | pigsty | 802.8 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~trixie_amd64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "d13.aarch64" >}} | pigsty | 764.3 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~trixie_arm64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u22.x86_64" >}} | pigsty | 778.5 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~jammy_amd64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u22.aarch64" >}} | pigsty | 767.6 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~jammy_arm64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u24.x86_64" >}} | pigsty | 764.1 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~noble_amd64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u24.aarch64" >}} | pigsty | 754.1 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~noble_arm64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u26.x86_64" >}} | pigsty | 770.1 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~resolute_amd64.deb) |
| `postgresql-17-opencc` | `0.1.0` | {{< os "u26.aarch64" >}} | pigsty | 762.1 KiB | [postgresql-17-opencc_0.1.0-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-17-opencc_0.1.0-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG16" value="pg16" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pg_opencc_16` | `0.1.0` | {{< os "el8.x86_64" >}} | pigsty | 890.3 KiB | [pg_opencc_16-0.1.0-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pg_opencc_16-0.1.0-1PGSTY.el8.x86_64.rpm) |
| `pg_opencc_16` | `0.1.0` | {{< os "el8.aarch64" >}} | pigsty | 850.7 KiB | [pg_opencc_16-0.1.0-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pg_opencc_16-0.1.0-1PGSTY.el8.aarch64.rpm) |
| `pg_opencc_16` | `0.1.0` | {{< os "el9.x86_64" >}} | pigsty | 798.7 KiB | [pg_opencc_16-0.1.0-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pg_opencc_16-0.1.0-1PGSTY.el9.x86_64.rpm) |
| `pg_opencc_16` | `0.1.0` | {{< os "el9.aarch64" >}} | pigsty | 781.0 KiB | [pg_opencc_16-0.1.0-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pg_opencc_16-0.1.0-1PGSTY.el9.aarch64.rpm) |
| `pg_opencc_16` | `0.1.0` | {{< os "el10.x86_64" >}} | pigsty | 813.1 KiB | [pg_opencc_16-0.1.0-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pg_opencc_16-0.1.0-1PGSTY.el10.x86_64.rpm) |
| `pg_opencc_16` | `0.1.0` | {{< os "el10.aarch64" >}} | pigsty | 790.4 KiB | [pg_opencc_16-0.1.0-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pg_opencc_16-0.1.0-1PGSTY.el10.aarch64.rpm) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "d12.x86_64" >}} | pigsty | 783.9 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~bookworm_amd64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "d12.aarch64" >}} | pigsty | 749.2 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~bookworm_arm64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "d13.x86_64" >}} | pigsty | 802.8 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~trixie_amd64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "d13.aarch64" >}} | pigsty | 764.1 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~trixie_arm64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u22.x86_64" >}} | pigsty | 778.5 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~jammy_amd64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u22.aarch64" >}} | pigsty | 767.5 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~jammy_arm64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u24.x86_64" >}} | pigsty | 764.1 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~noble_amd64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u24.aarch64" >}} | pigsty | 754.2 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~noble_arm64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u26.x86_64" >}} | pigsty | 770.0 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~resolute_amd64.deb) |
| `postgresql-16-opencc` | `0.1.0` | {{< os "u26.aarch64" >}} | pigsty | 762.1 KiB | [postgresql-16-opencc_0.1.0-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-16-opencc_0.1.0-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}
{{< tab label="PG15" value="pg15" >}}

| **Package** | **Version** | **OS** | **ORG** | **SIZE** | **File URL** |
|:------------|:-----------:|:------:|:-------:|:--------:|:--------------|
| `pg_opencc_15` | `0.1.0` | {{< os "el8.x86_64" >}} | pigsty | 890.5 KiB | [pg_opencc_15-0.1.0-1PGSTY.el8.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el8.x86_64/pg_opencc_15-0.1.0-1PGSTY.el8.x86_64.rpm) |
| `pg_opencc_15` | `0.1.0` | {{< os "el8.aarch64" >}} | pigsty | 850.5 KiB | [pg_opencc_15-0.1.0-1PGSTY.el8.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el8.aarch64/pg_opencc_15-0.1.0-1PGSTY.el8.aarch64.rpm) |
| `pg_opencc_15` | `0.1.0` | {{< os "el9.x86_64" >}} | pigsty | 798.8 KiB | [pg_opencc_15-0.1.0-1PGSTY.el9.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el9.x86_64/pg_opencc_15-0.1.0-1PGSTY.el9.x86_64.rpm) |
| `pg_opencc_15` | `0.1.0` | {{< os "el9.aarch64" >}} | pigsty | 780.9 KiB | [pg_opencc_15-0.1.0-1PGSTY.el9.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el9.aarch64/pg_opencc_15-0.1.0-1PGSTY.el9.aarch64.rpm) |
| `pg_opencc_15` | `0.1.0` | {{< os "el10.x86_64" >}} | pigsty | 813.2 KiB | [pg_opencc_15-0.1.0-1PGSTY.el10.x86_64.rpm](https://repo.pigsty.io/yum/pgsql/el10.x86_64/pg_opencc_15-0.1.0-1PGSTY.el10.x86_64.rpm) |
| `pg_opencc_15` | `0.1.0` | {{< os "el10.aarch64" >}} | pigsty | 790.5 KiB | [pg_opencc_15-0.1.0-1PGSTY.el10.aarch64.rpm](https://repo.pigsty.io/yum/pgsql/el10.aarch64/pg_opencc_15-0.1.0-1PGSTY.el10.aarch64.rpm) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "d12.x86_64" >}} | pigsty | 783.8 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~bookworm_amd64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~bookworm_amd64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "d12.aarch64" >}} | pigsty | 749.5 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~bookworm_arm64.deb](https://repo.pigsty.io/apt/pgsql/bookworm/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~bookworm_arm64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "d13.x86_64" >}} | pigsty | 802.7 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~trixie_amd64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~trixie_amd64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "d13.aarch64" >}} | pigsty | 764.2 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~trixie_arm64.deb](https://repo.pigsty.io/apt/pgsql/trixie/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~trixie_arm64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u22.x86_64" >}} | pigsty | 778.4 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~jammy_amd64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~jammy_amd64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u22.aarch64" >}} | pigsty | 767.5 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~jammy_arm64.deb](https://repo.pigsty.io/apt/pgsql/jammy/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~jammy_arm64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u24.x86_64" >}} | pigsty | 764.1 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~noble_amd64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~noble_amd64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u24.aarch64" >}} | pigsty | 754.1 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~noble_arm64.deb](https://repo.pigsty.io/apt/pgsql/noble/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~noble_arm64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u26.x86_64" >}} | pigsty | 770.1 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~resolute_amd64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~resolute_amd64.deb) |
| `postgresql-15-opencc` | `0.1.0` | {{< os "u26.aarch64" >}} | pigsty | 762.2 KiB | [postgresql-15-opencc_0.1.0-1PGSTY~resolute_arm64.deb](https://repo.pigsty.io/apt/pgsql/resolute/pool/main/p/pg-opencc/postgresql-15-opencc_0.1.0-1PGSTY~resolute_arm64.deb) |
{.downloads .wide .expand}

{{< /tab >}}{{< /tabs >}}
