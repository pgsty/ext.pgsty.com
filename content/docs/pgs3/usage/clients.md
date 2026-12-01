---
title: "Connect S3 clients"
description: "Point clients at the pgs3 endpoint and use SigV4 with path-style addressing. Use a tenant key and an explicit endpoint on every command."
weight: 10
---

Point clients at the pgs3 endpoint and use SigV4 with path-style addressing. Use a tenant key and an explicit endpoint on every command.

## Client environment {#environment}

Continue in the shell from [Getting started](/docs/pgs3/getting-started/) before cleanup. For a remote service replace the endpoint with its HTTPS URL. Keep the demo bucket and use a dedicated prefix for each client.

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

`s3api` is the shell function from the tutorial. Send the returned continuation token on the next page. For compare-and-swap pass the current quoted ETag with `--if-match`. An ordinary delete writes a marker. `aws s3 cp` or `sync` uses multipart above the configured threshold. Each non-final part must be at least 5 MiB; the final part may be smaller. Keep the upload ID and part ETags when using low-level multipart calls.

## rclone {#rclone}

Configure the `pgs3` remote with the service endpoint. Credentials come from the environment. Run sync only against a dedicated destination prefix because it can remove surplus destination keys.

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

## boto3 and presigned URLs {#boto3}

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

Pass the URL to the intended caller over HTTPS, preserving method and signature parameters. Set an expiry appropriate to the operation.

## Mount with s3fs {#s3fs}

```bash
umask 077
printf '%s:%s\n' "$AWS_ACCESS_KEY_ID" "$AWS_SECRET_ACCESS_KEY" >"$work/s3fs.pass"
mkdir "$work/mount"
s3fs "$PGS3_BUCKET" "$work/mount" -o passwd_file="$work/s3fs.pass" -o "url=$PGS3_ENDPOINT" -o use_path_request_style
ls "$work/mount"
fusermount3 -u "$work/mount"
rm "$work/s3fs.pass"
```

Linux needs /dev/fuse and fusermount3. Renames and edits can span several S3 operations. Applications requiring POSIX locking or atomic directory updates need a filesystem.

## DuckDB httpfs {#duckdb}

Start DuckDB in the same shell with the AWS variables set and the tutorial bucket available. The endpoint option expects host and port. Enable SSL for a TLS proxy.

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
