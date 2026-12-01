---
title: "接入 S3 客户端"
description: "客户端使用 SigV4 签名与路径式寻址，并显式指定 pgs3 端点。以下命令沿用快速上手创建的租户凭据。"
weight: 10
---

客户端使用 SigV4 签名与路径式寻址，并显式指定 pgs3 端点。以下命令沿用快速上手创建的租户凭据。

## 环境变量 {#environment}

在[快速上手](/zh/docs/pgs3/getting-started/)的清理步骤之前执行。远程服务改用其 HTTPS 端点，保留演示桶并为各客户端分配独立前缀。

```bash
export PGS3_ENDPOINT="${PGS3_ENDPOINT:?set the endpoint}"
export PGS3_BUCKET="${PGS3_BUCKET:?set the bucket}"
export AWS_DEFAULT_REGION=us-east-1
```

## AWS CLI {#aws}

```bash
s3api head-bucket --bucket "$PGS3_BUCKET"
s3api get-bucket-location --bucket "$PGS3_BUCKET"
s3api put-object --bucket "$PGS3_BUCKET" --key client/one --body "$work/first" --if-none-match '*'
s3api get-object --bucket "$PGS3_BUCKET" --key client/one --range bytes=0-3 "$work/range"
s3api copy-object --bucket "$PGS3_BUCKET" --key client/copy --copy-source "$PGS3_BUCKET/client/one"
s3api list-objects-v2 --bucket "$PGS3_BUCKET" --prefix client/ --delimiter / --max-keys 1
```

s3api 沿用教程中的 shell 函数。翻页时传回返回的 continuation token；条件覆盖用 --if-match 并保留 ETag 的引号。普通删除写入标记。高层 cp、sync 对超过阈值的文件自动分片；除最后一片外每片至少 5 MiB。使用低层接口时保存 upload ID 和各片 ETag。

## rclone {#rclone}

为 pgs3 remote 设置实际端点，从环境读取密钥。sync 可能删除目标端多余的键，请使用本次演示专属前缀。

```ini
[pgs3]
type = s3
provider = Other
env_auth = true
endpoint = http://127.0.0.1:9000
region = us-east-1
force_path_style = true
```

```bash
rclone sync "$work/input" "pgs3:$PGS3_BUCKET/rclone/"
rclone check --download "$work/input" "pgs3:$PGS3_BUCKET/rclone/"
rclone copy "pgs3:$PGS3_BUCKET/rclone/" "$work/restored"
```

## boto3 与预签名 URL {#boto3}

```python
import os
import boto3
from botocore.config import Config

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["PGS3_ENDPOINT"],
    aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        retries={"max_attempts": 3},
        request_checksum_calculation="when_supported",
        response_checksum_validation="when_supported",
    ),
)

s3.put_object(
    Bucket=os.environ["PGS3_BUCKET"],
    Key="python/hello.txt",
    Body=b"hello from boto3\n",
    ContentType="text/plain",
)

body = s3.get_object(
    Bucket=os.environ["PGS3_BUCKET"],
    Key="python/hello.txt",
)["Body"].read()
assert body == b"hello from boto3\n"
```

```python
get_url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": os.environ["PGS3_BUCKET"], "Key": "python/hello.txt"},
    ExpiresIn=300,
)

put_url = s3.generate_presigned_url(
    "put_object",
    Params={"Bucket": os.environ["PGS3_BUCKET"], "Key": "python/upload.txt"},
    ExpiresIn=300,
)
```

把短期 URL 通过 HTTPS 交给授权调用方，保持 HTTP 方法和签名参数完整。

## s3fs 挂载 {#s3fs}

```bash
umask 077
printf '%s:%s\n' "$AWS_ACCESS_KEY_ID" "$AWS_SECRET_ACCESS_KEY" >"$work/s3fs.pass"
mkdir "$work/mount"
s3fs "$PGS3_BUCKET" "$work/mount" -o passwd_file="$work/s3fs.pass" -o "url=$PGS3_ENDPOINT" -o use_path_request_style
ls "$work/mount"
fusermount3 -u "$work/mount"
rm "$work/s3fs.pass"
```

Linux 需启用 /dev/fuse，并提供 fusermount3。改名或局部写入可能被拆成多个 S3 操作，依赖 POSIX 锁或目录原子性的应用应选择文件系统。

## DuckDB httpfs {#duckdb}

从已设置 AWS 环境变量的 shell 启动 DuckDB，使用教程中的演示桶。ENDPOINT 取主机名与端口；如前置 TLS 代理则启用 SSL。

```bash
(cd "$work" && duckdb -c "COPY (SELECT 42 AS id) TO 'example.parquet' (FORMAT PARQUET)")
s3api put-object --bucket "$PGS3_BUCKET" --key data/example.parquet --body "$work/example.parquet"
```

```sql
INSTALL httpfs;
LOAD httpfs;
CREATE SECRET pgs3_demo (
    TYPE s3, PROVIDER credential_chain, CHAIN 'env',
    REGION 'us-east-1', ENDPOINT '127.0.0.1:9000', URL_STYLE 'path', USE_SSL false
);
SELECT id FROM read_parquet('s3://' || getenv('PGS3_BUCKET') || '/data/example.parquet');
```
