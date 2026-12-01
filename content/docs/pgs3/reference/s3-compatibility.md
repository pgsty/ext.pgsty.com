---
title: "S3 compatibility and errors"
description: "Choose path-style S3 clients that implement SigV4. Match the calls your client issues to the supported operations below."
weight: 20
---

Choose path-style S3 clients that implement SigV4. Match the calls your client issues to the supported operations below.

## Supported operations {#api}

| Area | API | Behavior |
| --- | --- | --- |
| Buckets | `ListBuckets, CreateBucket, DeleteBucket, HeadBucket, GetBucketLocation, GetBucketVersioning` | Permanent versioning; delete requires an empty bucket, including historical versions. |
| Objects | `PutObject, GetObject, HeadObject, CopyObject, DeleteObject, DeleteObjects` | Ranges, ETag/date conditions, copy source versions, metadata and checksums. A bulk delete accepts up to 1,000 entries. |
| Lists | `ListObjects, ListObjectsV2, ListObjectVersions` | Prefix/delimiter, cursor pagination and version markers. V1 uses markers, V2 uses continuation tokens. |
| Multipart | `CreateMultipartUpload, UploadPart, ListParts, CompleteMultipartUpload, AbortMultipartUpload` | Keep part ordering and ETags. UploadPartCopy and listing all in-progress multipart uploads are outside this subset. |
| Version restore | `POST ?restore&versionId=…` | pgs3 restores a chosen version as new latest; archival storage-class restore is outside the contract. |

## Signing and unsupported features {#signing}

Header signatures and presigned GET/PUT use the endpoint host, path and query. Supported streaming encodings and checksum combinations are exercised by the release clients. Use a TLS proxy for HTTPS. Bucket policies, ACLs, lifecycle/TTL, virtual-host addressing and multi-range GET are outside the API.

## SQLSTATE to S3 errors {#errors}

| SQLSTATE | HTTP | S3 code |
| --- | --- | --- |
| P3B01 | 404 | NoSuchBucket |
| P3K01 | 404 | NoSuchKey / NoSuchVersion |
| P3U01 | 404 | NoSuchUpload |
| P3C01 | 412 | PreconditionFailed |
| P3N01 | 304 | NotModified |
| P3R01 | 416 | InvalidRange |
| P3E01 | 409 | BucketAlreadyExists |
| P3F01 | 409 | BucketNotEmpty |
| P3H01 | 400 | BadDigest |
| P3P01 | 400 | InvalidPart / InvalidPartOrder / EntityTooSmall |
| P3S01 | 400 | EntityTooLarge |
| 42501 | 403 | AccessDenied |
| 25006 | 503 | ServiceUnavailable |
| 57014 | 503 | SlowDown |
| 0A000 | 501 | NotImplemented |
| other | 500 | InternalError |

An allowlisted `pgs3.error` detail takes precedence and selects variants such as NoSuchVersion, InvalidBucketName or EntityTooSmall. HEAD and 304 responses have no XML error body. [Tagged behavior and comparisons](/spec/pgs3/api-sql-mapping/).
