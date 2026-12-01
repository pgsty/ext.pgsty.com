---
title: "acdat SQL reference"
description: "All names below belong to the fixed acdat schema. Choose an overload by input kind and keep machine and input types paired."
weight: 40
---

All names below belong to the fixed `acdat` schema. Choose an overload by input kind and keep machine and input types paired.

## Compile a dictionary {#build}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `compile(patterns text[], pattern_ids bigint[], replacements text[], priorities integer[], options jsonb)` | `machine` | `NULL, NULL, NULL, {}`¹ | Arrays pair by position. Omitted IDs become 1..N; NULL priorities become zero. Options accepts NULL or an empty object. |
| `compile(patterns bytea[], pattern_ids bigint[], replacements bytea[], priorities integer[], options jsonb)` | `machine` | `NULL, NULL, NULL, {}`¹ | Binary array form; preserves arbitrary octets. |
| `compile(text, bigint)` | aggregate → `machine` | — | Compile input rows. No input rows returns NULL. |
| `compile(text, bigint, text, integer)` | aggregate → `machine` | — | Compile input rows. No input rows returns NULL. |
| `compile(bytea, bigint)` | aggregate → `machine` | — | Compile input rows. No input rows returns NULL. |
| `compile(bytea, bigint, bytea, integer)` | aggregate → `machine` | — | Compile input rows. No input rows returns NULL. |
{.fields meta="type default"}

¹ Defaults are listed starting with `pattern_ids`. The pattern array is required.

## Scan and replace {#scan}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `contains(text, machine)` | `boolean` | — | Stops on the first literal occurrence. |
| `contains(bytea, machine)` | `boolean` | — | Stops on the first literal occurrence. |
| `matches(input text, machine machine, policy text, max_matches integer)` | `setof hit` | `'all_overlapping', 10000` | Materializes hits; counts candidates before overlap resolution. |
| `matches(input bytea, machine machine, policy text, max_matches integer)` | `setof hit` | `'all_overlapping', 10000` | Materializes hits; counts candidates before overlap resolution. |
| `replace(input text, machine machine, policy text, max_replacements integer, max_output_bytes bigint)` | `text` | `'leftmost_longest', 10000, 268435456` | One pass; errors on a selected NULL replacement or exceeded limit. |
| `replace(input bytea, machine machine, policy text, max_replacements integer, max_output_bytes bigint)` | `bytea` | `'leftmost_longest', 10000, 268435456` | One pass; errors on a selected NULL replacement or exceeded limit. |
{.fields meta="type default"}

## Overlap policies {#policies}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `all_overlapping` | matches | — | Enumerate every candidate. |
| `leftmost_longest` | matches / replace | — | Leftmost start, then longer pattern, lower priority, lower ID, lower canonical ordinal. |
| `leftmost_priority` | matches / replace | — | Leftmost start, then lower priority, longer pattern, lower ID, lower canonical ordinal. |
{.fields meta="type default"}

## Inspect and transport {#inspection}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `info(machine)` | `jsonb` | — | Format, encoding, lengths, counts and digests. |
| `export(machine)` | `bytea` | — | Complete serialized image. |
| `validate(bytea)` | `boolean` | — | Check the image before import. |
| `import(bytea)` | `machine` | — | Validate and decode; malformed images raise an error. |
| `source_fingerprint(machine)` | `bytea` | — | Digest of canonical rules and input identity. |
| `build_fingerprint(machine)` | `bytea` | — | Digest identifying this compiled build. |
| `artifact_checksum(machine)` | `bytea` | — | Checksum of the artifact payload. |
{.fields meta="type default"}

## Managed dictionaries {#catalog}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `publish(p_dictionary_name text, p_semantic_version bigint, p_compiled_machine machine, p_source_reference jsonb)` | `bytea` | `p_source_reference = NULL` | Publish a ready build and return its dictionary-scoped ID. |
| `activate(p_dictionary_name text, p_build_id bytea)` | `void` | — | Make a ready build current. |
| `retire_build(p_dictionary_name text, p_build_id bytea)` | `void` | — | Retire an inactive build. |
| `active_machine` | view | — | Ready active payloads: name, input_kind, version, build_id, machine, info. |
| `dictionary` | table | — | Dictionary name and input kind. |
| `dictionary_version` | table | — | Version, source fingerprint and provenance. |
| `dictionary_build` | table | — | Build identity, format, status and checksum. |
| `dictionary_build_data` | table | — | Compiled payload by build ID. |
| `active_dictionary` | table | — | Current build pointer per dictionary. |
{.fields meta="type default"}

## Types and internal functions {#types}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `machine` | type | — | Variable-length compiled dictionary with external storage. |
| `hit` | composite | — | pattern_id bigint, start_byte integer, byte_length integer, start_char integer, char_length integer, priority integer. |
| `machine_in(cstring)` | `acdat.machine` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `machine_out(acdat.machine)` | `cstring` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `machine_recv(internal)` | `acdat.machine` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `machine_send(acdat.machine)` | `bytea` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_compile_text_trans(internal, text, bigint, text, integer)` | `internal` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_compile_text_trans_simple(internal, text, bigint)` | `internal` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_compile_bytea_trans(internal, bytea, bigint, bytea, integer)` | `internal` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_compile_bytea_trans_simple(internal, bytea, bigint)` | `internal` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_compile_final(internal)` | `acdat.machine` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
| `_catalog_build_id(text, acdat.machine)` | `bytea` | — | Compiler transition/final function, catalog digest or machine I/O; invoked internally. |
{.fields meta="type default"}
