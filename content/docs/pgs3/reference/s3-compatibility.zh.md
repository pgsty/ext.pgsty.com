---
title: "S3 兼容接口与错误码"
description: "请选择支持路径式寻址与 SigV4 的 S3 客户端，再核对其实际发出的 API 是否在下表范围内。"
weight: 20
---

请选择支持路径式寻址与 SigV4 的 S3 客户端，再核对其实际发出的 API 是否在下表范围内。

## 已实现的操作 {#api}

| 分类 | API | 语义 |
| --- | --- | --- |
| 桶 | `ListBuckets, CreateBucket, DeleteBucket, HeadBucket, GetBucketLocation, GetBucketVersioning` | 版本控制始终开启；删除桶前须清空对象及历史版本。 |
| 对象 | `PutObject, GetObject, HeadObject, CopyObject, DeleteObject, DeleteObjects` | 支持范围读、ETag/日期条件、按源版本复制、元数据和校验；批量删除最多 1,000 项。 |
| 列表 | `ListObjects, ListObjectsV2, ListObjectVersions` | 可按前缀与分隔符列举并翻页；V1 用 marker，V2 用 continuation token。 |
| 多段上传 | `CreateMultipartUpload, UploadPart, ListParts, CompleteMultipartUpload, AbortMultipartUpload` | 完成时保留片号顺序和 ETag；未提供 UploadPartCopy 和按桶列举所有进行中上传。 |
| 恢复版本 | `POST ?restore&versionId=…` | 将选定的历史版本恢复为新的 latest，不提供归档存储解冻。 |

## 签名与兼容边界 {#signing}

请求头签名与 GET/PUT 预签名均依赖端点主机、路径及查询串。可用的流式编码和校验组合见发布版客户端验收。HTTPS 通过代理提供。接口未实现桶策略、ACL、生命周期、虚拟主机式寻址及多区间 GET。

## SQLSTATE 与 S3 错误 {#errors}

| SQLSTATE | HTTP | S3 错误码 |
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

实现先检查允许的 `pgs3.error` 明细，可据此区分 NoSuchVersion、InvalidBucketName 或 EntityTooSmall。HEAD 与 304 没有 XML 错误正文。[完整映射](/spec/pgs3/api-sql-mapping/)。
