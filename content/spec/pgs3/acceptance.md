---
title: "Acceptance evidence"
description: "Release gates, measured outcomes and reliability exercises."
weight: 60
source_link: "https://github.com/pgsty/pgs3/blob/v0.1.2/docs/acceptance.md"
---

Applies to pgs3 0.1.2.

[Original at v0.1.2](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/acceptance.md). Run-manifest paths identify the original evidence directories. The release tag contains the reviewed summaries; raw run artifacts were kept separately.

This is the release gate for the 17 numbered acceptance requirements. A source
file or unit test is not sufficient evidence for an end-to-end requirement.
Every measured run must record the Git revision (or dirty-tree digest), exact
command, client/server versions, raw output, and exit status under
`artifacts/acceptance/<run-id>/`. Generated artifacts are not silently promoted
to documentation; the reviewed summary is committed here and raw artifacts are
kept with the release record.

Status values are `PASS`, `FAIL`, `BLOCKED`, and `NOT RUN`. `PASS` means the
manifest's recorded tree was exercised at the scale stated by the specification;
it is not automatically fresh for later source changes.

## PostgreSQL 19 and pgrx 0.20.1 (2026-11-26)

The 0.1.2 release adds an upgrade check on PostgreSQL 17, 18 and 19.
`make upgrade-test-matrix` updates a populated 0.1.1 database to 0.1.2,
checks that PostgreSQL can chain both scripts from 0.1.0, and compares the
upgraded catalog and SQL behavior with a fresh 0.1.2 installation.

On Linux arm64, PostgreSQL 17.12, 18.7 and 19.0 passed the packaged SQL,
HTTP and client suites in the PG19 compatibility run. This run also exercised
the `0.1.0` to `0.1.1` extension upgrade. The
PG19 runs cover 20 rounds of 50 concurrent conditional writes, a catalog
comparison with a fresh install, and AWS CLI multipart uploads, rclone, boto3,
DuckDB and a real s3fs mount. See the SQL (`artifacts/acceptance/20261126T093539Z-sql-semantic-pg19-25171/manifest.json`),
upgrade (`artifacts/acceptance/20261126T093559Z-extension-upgrade-pg19-26477/manifest.json`)
and client (`artifacts/acceptance/20261126T093442Z-clients-pg19-20771/manifest.json`) manifests.
PG19 also passed all 195 selected Ceph S3 cases and recovered from a worker
statement timeout after a configuration reload. See the
Ceph (`artifacts/acceptance/20261126T094417Z-ceph-s3-tests-pg19-20126/manifest.json`)
and reload (`artifacts/acceptance/20261126T094048Z-reliability-reload-pg19-55050/manifest.json`) manifests.

## Release matrix (2026-08-31)

| # | Gate | Reproducible entry point | Current status | Current evidence |
| ---: | --- | --- | --- | --- |
| 1 | aws CLI (`s3` and `s3api`), rclone sync/check, boto3, s3fs-fuse vim/grep/find, DuckDB httpfs | `make client-test PG_MAJOR=17` | PASS | Every client step, including two-page ListParts and real FUSE, passed in `clients-pg17-72577` (`artifacts/acceptance/20260831T064443Z-clients-pg17-72577/manifest.json`). The full PG18 matrix also passes in `clients-pg18-71442` (`artifacts/acceptance/20260831T064421Z-clients-pg18-71442/manifest.json`). |
| 2 | 100 MiB aws CLI multipart upload, S3 multipart ETag, rclone check | `make client-test PG_MAJOR=17` | PASS | The 13-part object had ETag `cae9a4ed1e7ce2b3cd57e4d4e52555de-13`; upload/download SHA-256 and `cmp` matched, and rclone reported one match and zero differences in the same client manifest. |
| 3 | At least 150 ceph s3-tests with per-case pass/fail/skip reasons; all in-scope core cases pass | `make ceph-test PG_MAJOR=17` | PASS | Pinned upstream commit `5522d1c`: fixed candidate 209, exact source-audited exclusions 14, selected/executed/passed 195, and zero failure/error/skip/not-run in `ceph-s3-tests-pg17-74469` (`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/manifest.json`). |
| 4 | 20 rounds of 50-way `If-None-Match: *` and `If-Match`, exactly one success per round | `make sql-test PG_MAJOR=17` | PASS | Golden-image PG17 and PG18 SQL suites passed, including exactly one success in every required round: `PG17` (`artifacts/acceptance/20260831T065107Z-sql-semantic-pg17-83057/manifest.json`), `PG18` (`artifacts/acceptance/20260831T065126Z-sql-semantic-pg18-83550/manifest.json`). |
| 5 | 100 identical small and large uploads deduplicate to one blob; deletion plus GC reaches zero blobs/chunks | `make sql-test PG_MAJOR=17` | PASS | The same current PG17/PG18 SQL manifests cover 100 uploads of each representation, Copy/Fork refcounts, deletion, and GC-to-zero. |
| 6 | SIGKILL during upload; recovery exposes no partial object, preserves committed objects, and GC removes pending data | `make crash-test PG_MAJOR=17` | PASS | Committed SHA, partial invisibility, surviving pending state, exact post-GC counts, and post-GC readability passed in `reliability-all-pg17-80047` (`artifacts/acceptance/20260831T065006Z-reliability-all-pg17-80047/manifest.json`); its final redaction audit covered all 107 evidence files. |
| 7 | Fork 100,000 objects in under one second; independent later mutations; zero payload copy | `make scale-test PG_MAJOR=17` | FAIL | Sharing/refcount reconciliation, result shape, and independent later writes passed, but golden-image fork took 1944.071 ms; see `scale-pg17-90791` (`artifacts/acceptance/20260831T065441Z-scale-pg17-90791/manifest.json`). |
| 8 | Two-tenant isolation for LIST/HEAD/object/presign plus bad signature, expiry, and body-tamper rejection | `make http-smoke PG_MAJOR=17` | PASS | Header/presigned auth, cross-tenant LIST/HEAD/GET/presign invisibility, invalid signature, expiry, and body tampering pass in the current stdlib/client runs. The pinned Ceph matrix adds invalid-auth and cross-tenant Copy coverage. |
| 9 | Malformed header/XML/body/framing corpus does not kill a worker or restart PostgreSQL | `make robustness-test PG_MAJOR=17 && make fuzz-test PG_MAJOR=17` | PASS | All seven fixed cases pass in `robustness-83397` (`artifacts/acceptance/20260831T065124Z-http-robustness-pg17-83397/manifest.json`); all 24 deterministic fuzz cases preserve exact postmaster/worker/container identities and a signed sentinel in `fuzz-84795` (`artifacts/acceptance/20260831T065154Z-fuzz-malformed-pg17-84795/manifest.json`). |
| 10 | Hot standby serves GET/LIST and returns a bounded S3 error for writes | `make standby-test PG_MAJOR=17` | PASS | Current reliability evidence proves exact-SHA GET/ListObjectsV2 and HTTP 503/S3 `ServiceUnavailable` with `bytes_sent=0`, no partial object, and process survival. |
| 11 | PostgreSQL stops within five seconds; SIGHUP applies new GUC values | `make lifecycle-test PG_MAJOR=17` | PASS | Current reliability evidence measures target shutdown at 276 ms and proves worker convergence, listener move, new-endpoint GET, and reloaded 250 ms timeout returning `SlowDown` in 0.261 s. |
| 12 | GET <=64 KiB: p50 under 0.5 ms and aggregate at least 30,000/s | `make benchmark-test PG_MAJOR=17` | FAIL | Final 4 MiB-default sweep: worst p50 3.341708 ms and minimum small-object GET rate 3989.933/s. See `benchmark-91774` (`artifacts/acceptance/20260831T065555Z-http-benchmark-acceptance-pg17-91774/manifest.json`). |
| 13 | PUT <=64 KiB: aggregate at least 5,000/s | `make benchmark-test PG_MAJOR=17` | FAIL | Minimum small-object PUT rate was 1555.986/s; zero request/integrity errors. |
| 14 | 8 MiB PUT: one worker at least 150 MiB/s | `make benchmark-test PG_MAJOR=17` | PASS | One concurrent client/request measured 167.894 MiB/s at p50 47.399667 ms with the 4 MiB staged-chunk default. The harness uses one persistent connection, but worker PID affinity is not separately recorded. |
| 15 | LIST 1,000 under 5 ms; delimiter LIST of 1,000 child prefixes in a 1M-key bucket under 10 ms | `make scale-test PG_MAJOR=17` | PASS | Golden image: ordinary LIST 2.358 ms/1,020 shared blocks and delimiter LIST 9.487 ms/5,139 shared blocks; result-shape and zero-WAL checks passed. |
| 16 | Fork 100,000 objects under one second | `make scale-test PG_MAJOR=17` | FAIL | Golden image: 1944.071 ms, with correctness passing. A same-final-source, pre-golden-image iteration measured 865.495 ms, while the golden run still fails; this is severe host/I/O variance, not a stable pass. |
| 17 | 4 KiB--64 MiB PUT/GET curves versus same-host MinIO | `make benchmark-test PG_MAJOR=17` | PASS | All 11 sizes ran against both systems with complete raw samples, verified GET content, and zero errors. See [`perf.md`](/spec/pgs3/perf/) and `summary.json` (`artifacts/acceptance/20260831T065555Z-http-benchmark-acceptance-pg17-91774/benchmark/summary.json`). |

`make reliability-test PG_MAJOR=17` runs crash, fast-stop, reload, and standby.
`make lifecycle-test` runs only fast-stop and reload, while the individual targets
shown above run one scenario. Every runtime invocation performs the offline
reliability checks first. Scale, robustness, fuzz, and benchmark harnesses have Make
targets and produce isolated run-labeled evidence. The release matrix remains
open because passing functional coverage does not waive failed performance gates.

## Non-numbered release gates

The following gates come from the hard constraints and deliverables and are
required in addition to the numbered matrix:

- the reviewed package-backed PG17 image
  `sha256:270f9b60c903bac41b8587d5e912525cc87aa8381e3c52ca5bcc1206d7da4eda`
  and PG18 image
  `sha256:0bc9f5a9846b3c460ef5bdf15424701d9edf942badaec6ec00ad325b1ad6f636`
  install and pass their SQL/HTTP gates (PG16 remains best effort);
- the real frozen-fixture `0.1.0 -> 0.1.1` transition and direct 0.1.1 install
  both pass on `PG17` (`artifacts/acceptance/20260831T063728Z-extension-upgrade-pg17-65725/manifest.json`)
  and `PG18` (`artifacts/acceptance/20260831T063921Z-extension-upgrade-pg18-67508/manifest.json`),
  including rich data/RLS/refcount/catalog parity;
- one command runs every mandatory suite and fails when a required tool or
  result is absent;
- the pgrx package contains the control file, generated install SQL, and shared
  library; the repository/release bundle separately contains documentation and
  the upgrade/migration policy;
- `cargo fmt`, feature-matrix `cargo check`, clippy, and Rust unit tests pass;
- no test uses a client-provided checksum as a content-address lookup key;
- raw secrets, signatures, SQL text, and cross-tenant identifiers do not appear
  in client errors, metrics labels, or ordinary logs.

## Evidence scope and freshness

The PG17 stdlib HTTP probe is a live package/install test, not only a protocol
unit test. It covers full-hash header auth, `UNSIGNED-PAYLOAD` presigning,
`STREAMING-AWS4-HMAC-SHA256-PAYLOAD`,
`STREAMING-UNSIGNED-PAYLOAD-TRAILER`, checksum/signature tampering, and tenant
invisibility. Current PG17 and PG18 client manifests separately exercise aws CLI,
rclone, boto3, ListParts paging, s3fs, and DuckDB.

The earlier `clients-pg17-20260831` (`artifacts/acceptance/clients-pg17-20260831/manifest.json`)
attempt stopped at a Docker Hub token timeout and did not exercise clients. The
later `004926Z` run exposed a real multipart `SIGSEGV`. It remains useful defect
  history, but current PG17 `064443Z` and PG18 `064421Z` matrices supersede it: the
100 MiB case and every remaining client pass without a postmaster restart.

The Ceph selection is intentionally strict. The 14 exclusions are exactly two
Ceph-only unordered-list cases, two ACL-dependent owner-list cases, four non-AWS
PUT-condition variants, one cross-tenant 403 assertion that conflicts with
non-disclosure, one us-east-1 fixture mismatch, and four repeat-completion or
duplicate-part-number cases. The source anchors and per-case reasons are retained
in the run's
`suite-manifest.json` (`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/ceph/suite-manifest.json`);
no selected failure, error, or skip was reclassified as an exclusion.

Multipart SHA256 `COMPOSITE` checksum publication is covered. As documented in
D024, automatic non-SHA multipart selection is accepted for required-client
compatibility and supplied part checksums are verified, but a final non-SHA
composite is not yet validated or stored.

All manifests name an exact dirty-worktree SHA-256 and image identity. The
2026-08-31 extension source—including D025--D029, keep-alive, sealed staged PUT, the 4 MiB
default, the real upgrade path, GET/ListParts, dynamic stop, and fuzz hardening—is
packaged in PG17 image `270f9b60...` and PG18 image `0bc9f5a9...`.
SQL/client/upgrade/Ceph/reliability/robustness/fuzz/scale/benchmark runs above
exercise those images. The final manifests share workspace digest
`780ea7bb4c2a852c60bec9b22e637ec051ddd43ed0fa21015d0107b166fd09b9`;
later documentation and cleanup-harness-only edits do not change the recorded
extension binaries.

The final tuned benchmark and PG18 client matrix use that same recorded source
boundary. A rejected `CACHE 1024` sequence experiment failed one selected Ceph
version-order case (194/195) in
`ceph-53755` (`artifacts/acceptance/20260831T063034Z-ceph-s3-tests-pg17-53755/manifest.json`);
the final schema retains sequence `CACHE 1`, and the golden-image Ceph run returns
to 195/195. Earlier harness/environment failures remain defect history, not final
product gates.

## Executable reliability gates

*From [operations.md](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/operations.md).*

The aggregate release entry point is:

```sh
make acceptance
```

`scripts/acceptance-all.sh` checks Rust builds, packaging, SQL, upgrades, and
clients on PostgreSQL 17, 18 and 19. It runs Ceph, reliability, robustness,
fuzz, scale, and benchmarks on PG17 and reports an aggregate result after all
independent suites finish.

Host builds require Rust 1.99.1 or newer, `cargo-pgrx 0.20.1`, and the server
development files for each major being tested. The Makefile resolves
`PG_CONFIG_17`, `PG_CONFIG_18` and `PG_CONFIG_19` across Debian, PGDG RPM and
Homebrew layouts. Set any of these variables to the full path of a custom `pg_config`.

The s3fs case requires a real FUSE mount. The harness checks `/dev/fuse`
inside a client container on the Docker engine. If the engine cannot pass
through the device, `PGS3_ALLOW_PRIVILEGED_FUSE=1` permits the fallback that
creates it inside a disposable privileged container.

The repository has a destructive, disposable-cluster reliability harness. It
creates run-labeled Docker networks, containers, and named volumes, verifies the
label again before removal, and installs an EXIT/INT/TERM cleanup trap. It never
uses global Docker prune commands. Run its offline checks first:

```sh
make reliability-static PG_MAJOR=17
```

A PASS from this command proves only Bash/Python syntax, offline unit tests,
cleanup guards, and evidence-manifest construction. It does **not** prove any
PostgreSQL runtime behavior. Runtime gates build the current workspace by
default; `PGS3_SKIP_BUILD=1` is valid only when the named image was already built
from the workspace being assessed:

```sh
make crash-test PG_MAJOR=17
make fast-stop-test PG_MAJOR=17
make reload-test PG_MAJOR=17
make standby-test PG_MAJOR=17
# both lifecycle scenarios
make lifecycle-test PG_MAJOR=17
# all four, each on a fresh disposable cluster
make reliability-test PG_MAJOR=17
# reuse a workspace-matching image instead of rebuilding it
make crash-test PG_MAJOR=18 PGS3_SKIP_BUILD=1
```

The static, crash, fast-stop, reload, and lifecycle targets accept
`PG_MAJOR=17`, `PG_MAJOR=18` or `PG_MAJOR=19`. Physical-standby coverage is intentionally a
PostgreSQL 17 gate, so `standby-test` and the all-scenarios `reliability-test`
require `PG_MAJOR=17`. The Make targets pass both `PG_MAJOR` and
`PGS3_SKIP_BUILD` into the harness; an unavailable reused image is BLOCKED, not a
successful skip.

Every invocation writes a redacted
`artifacts/acceptance/<run-id>/manifest.json` with the workspace digest, commands,
exit statuses, and per-step logs. Runtime preflight failure is nonzero and is
recorded as BLOCKED or FAIL, never PASS. The test credential secret is generated
for the run by default, passed by environment-variable name, and registered with
the evidence redactor; request authorization and signatures are never printed.
After container logs and cleanup steps are collected, a final raw-byte audit
forces FAIL if either test credential remains anywhere in the evidence directory.

### Crash and GC gate

The crash case first commits a chunked object and verifies its SHA-256, then sends
a different 64 MiB PutObject slowly. It waits until at least two 1 MiB upload
chunks are durable before sending SIGKILL to the container's PID-1 postmaster.
After crash recovery it requires all of the following:

- the committed object still has the exact byte count and SHA-256;
- GET and ListObjectsV2 cannot see the partially uploaded key;
- exactly one pending upload and its upload chunks survived for GC;
- bounded pending/blob GC restores the pre-crash row counts in `upload`,
  `upload_chunk`, `upload_part`, `blob`, `chunk`, and `blob_extent`;
- the committed object remains byte-for-byte valid after GC.

The production pending-upload age is currently 24 hours, its lease duration is five
minutes, and the worker polls once per minute. An acceptance run cannot wait 24
hours, so the harness first proves the crash row is pending, moves only that
identified row's `updated_at` back by 25 hours and its `lease_expires_at` into the
past, invokes the privileged semantic GC functions, and then checks exact table
counts. This explicitly accelerates both independent eligibility predicates; it is
not evidence that natural retention elapsed. Do not shorten production retention
or lease safety margin merely to make this test faster.

### Fast shutdown and SIGHUP gates

The fast-stop case keeps a chunked PutObject in flight while running the exact
command below through `docker exec` in the disposable container. It measures host
time through the target-container exit and requires less than 5,000 ms, target
container/postmaster exit status zero, one new fast-shutdown request log, one new
clean-shutdown log, and an interrupted client:

```sh
pg_ctl stop -D /var/lib/postgresql/data -m fast -t 5
```

Docker destroys the container PID namespace when its PID 1 postmaster exits. On
Docker Engine 29.4.1, that can kill the still-waiting `docker exec` process and
surface status 137 even though PostgreSQL completed a clean fast shutdown. The
harness accepts that namespace-teardown status only after the target container is
`exited|0|false`, the elapsed bound passes, and both new log records are present;
status 0 is also valid. The outer guard uses SIGTERM so its own seven-second
timeout is unambiguously status 124 and always fails the gate.

The reload case changes worker count from four to two, moves both address and port,
and changes [`pgs3.statement_timeout_ms`](/docs/pgs3/reference/configuration/#settings) from 5,000 ms to 250 ms. Passing requires
the two excess worker PIDs to disappear, every desired worker to advertise the new
bind, the old port's listener to remain absent in the container network namespace,
and a signed GET to succeed on the new port. The listener assertion deliberately
does not use a host-side TCP handshake: Docker's published-port forwarding can
accept a connection and then reset it after the target listener has disappeared.
The case then holds an `ACCESS EXCLUSIVE` lock on the bucket table: a new signed
LIST must return S3 `SlowDown`/HTTP 503 in under two seconds. This final request
distinguishes an effective timeout reload from a changed `pg_settings` row.
The lock holder uses a 30-second safety ceiling and is explicitly cancelled only
after the request assertion, so evidence-recording latency cannot let the lock
expire before the probe reaches the server.

Earlier reload runs correctly exposed two defects: the request service retained
its old database timeout, and a changed `pg_settings` row did not affect the
lock-conflicting LIST. The recorded PG17 all-scenarios run returns HTTP 503/S3
`SlowDown` after 0.258 seconds while also proving pool/listener convergence and a
valid GET on the new endpoint. The accepted evidence is
`reliability-all-pg17-78975` (`artifacts/acceptance/20260831T040332Z-reliability-all-pg17-78975/manifest.json`).
Keep the lock-based assertion; a future regression must remain a product failure.

### PostgreSQL 17 hot-standby gate

The standby scenario builds a physical replica with `pg_basebackup -R` on an
isolated Docker network. The primary uses a short-lived trust rule limited to the
disposable network and a dedicated replication role. Passing requires streaming
WAL, `pg_is_in_recovery()`, one preloaded launcher and two dynamically registered
HTTP child workers on the replica, exact-SHA GET, ListObjectsV2, and an attempted
PutObject returning HTTP 503/S3 `ServiceUnavailable` with a read-only-standby
message. The rejected key must remain invisible and all worker/postmaster
processes must survive. This gate is intentionally fixed to PostgreSQL 17; PG18
packaging is covered separately and must not be substituted for the required PG17
replication result.

## Evidence checkpoint (2026-08-31)

*From [known-limitations.md](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/known-limitations.md).*

The repository is functionally broad but not release-ready because fixed
performance gates still fail. The following package-backed behavior has current
reviewed evidence:

- dynamic `pgs3.start()` launches a current-database HTTP/GC pool and serves live
  traffic;
- header and presigned SigV4, full-hash/unsigned payloads,
  `STREAMING-AWS4-HMAC-SHA256-PAYLOAD`, and
  `STREAMING-UNSIGNED-PAYLOAD-TRAILER` pass, including tamper rejection;
- two non-superuser tenant roles cannot LIST, HEAD, GET, or use a presigned URL
  across the RLS boundary;
- the full PostgreSQL 17 client matrix passes: aws CLI `s3api`/`s3`, rclone,
  boto3, DuckDB httpfs, and a real opt-in privileged s3fs FUSE mount with
  vim/grep/find;
- a 100 MiB aws CLI multipart upload completes as 13 parts with exact S3 ETag,
  SHA-256/download equality, and rclone verification;
- 195 of 195 selected ceph s3-tests pass from a fixed 209-case candidate set,
  with 14 exact source-audited exclusions and no selected failure/error/skip;
- SIGKILL recovery/pending GC, fast stop, live SIGHUP worker/listener/timeout
  reconciliation, PG17 hot-standby GET/LIST plus early write rejection, and the
  fixed seven-case malformed-request survival corpus pass;
- the final PG17 and PG18 package images pass their SQL/HTTP gates.

Evidence paths are recorded in [acceptance.md](/spec/pgs3/acceptance/). The authoritative
current functional records are
`clients-pg17-72577` (`artifacts/acceptance/20260831T064443Z-clients-pg17-72577/manifest.json`),
`clients-pg18-71442` (`artifacts/acceptance/20260831T064421Z-clients-pg18-71442/manifest.json`),
`ceph-s3-tests-pg17-74469` (`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/manifest.json`),
`reliability-all-pg17-80047` (`artifacts/acceptance/20260831T065006Z-reliability-all-pg17-80047/manifest.json`),
`http-robustness-pg17-83397` (`artifacts/acceptance/20260831T065124Z-http-robustness-pg17-83397/manifest.json`),
and
`fuzz-malformed-pg17-84795` (`artifacts/acceptance/20260831T065154Z-fuzz-malformed-pg17-84795/manifest.json`).

The following are still incomplete or failing:

- the complete HTTP/MinIO sweep ran without request or integrity errors. Gate 14
  now passes at 167.894 MiB/s, while gates 12--13 fail: small GET max p50
  3.341708 ms and minimum rate 3989.933/s, and small PUT minimum 1555.986/s;
- current golden-image SQL scale passes ordinary and delimiter LIST
  (2.358/9.487 ms) but fails the fork gate at 1944.071 ms. A same-final-source
  pre-golden image reached 865.495 ms; that is variance/optimization evidence,
  not the authoritative final-image result;
- non-SHA multipart algorithm selections such as automatic CRC32 are accepted
  and supplied per-part checksums are verified, but their final composite value
  is not validated or stored. SHA256 `COMPOSITE` is fully implemented (D024);
- the seven-case malformed-request corpus is deliberately bounded. A stronger
  deterministic suite (8 core plus 16 seeded malformed cases, with a signed
  sentinel and exact process identity after every case) also passes; neither
  suite claims exhaustive protocol fuzzing;
- continuation tokens remain forgeable base64 JSON, although decoded request
  fields are bound and checked;
- table-backed standby request metrics remain unavailable;
- the real 0.1.0-to-0.1.1 update SQL and frozen-fixture/direct-install comparison
  pass on both golden PG17 and PG18 images; future release images still need
  fresh transition evidence.

The recorded packaged PG17 and PG18 SQL suites cover catalog/semantics, the 20 x 50
conditional race, canonical small/large dedup, and GC. PostgreSQL 16 remains
best-effort regression history. Every manifest identifies its workspace digest;
source changes require a new run.

## How to retire a limitation

*From [known-limitations.md](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/known-limitations.md).*

Add the implementation, a regression/integration test at the relevant scale, and
an operator-visible verification command. Update decisions.md if the solution
changes an accepted choice, then remove or narrow the entry here. A code path
without acceptance evidence is not enough.
