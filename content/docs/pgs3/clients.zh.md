---
title: "客户端接入指南"
linkTitle: "客户端接入"
description: "配置 mc、rclone、Python boto3、DuckDB httpfs 与 s3fs 接入 pgs3。所有客户端都需要把握三个通用要点：SigV4 签名、路径式寻址，以及显式指定端点地址。"
weight: 20
icon: fa-solid fa-plug
aliases:
  - /zh/docs/pgs3/usage/
  - /zh/docs/pgs3/usage/clients/
---

只要支持 **AWS Signature Version 4（SigV4）** 与 **路径式寻址（Path-style）**（`http://host:9000/bucket/key`），任何标准 S3 客户端都可以直接对接 `pgs3`。由于 `pgs3` 不支持虚拟主机域名路由（`http://bucket.host:9000/key`），配置客户端时请务必显式开启 path-style。

下面示例沿用[快速上手](/zh/docs/pgs3/getting-started/)中的环境变量（生产环境请替换为 HTTPS 反向代理地址和租户凭据）：

```bash
export PGS3_ENDPOINT=http://127.0.0.1:9000
export PGS3_ACCESS_KEY=PGS3DEMOACCESS01
export PGS3_SECRET_KEY='<你的密钥>'
export PGS3_BUCKET=my-artifacts
```

## mc（MinIO 客户端） {#mc}

`mc`（在部分 Linux 发行版或 Pigsty 软件包中命令名可能为 `mcli`）是日常操作 `pgs3` 最顺手的命令行工具，建桶、上传、目录同步、版本查看与生成预签名下载链接都能一行完成。

### 配置端点别名

务必加上 `--api S3v4 --path on`，确保请求走 SigV4 签名与路径式寻址：

```bash
mc alias set pgs3 "$PGS3_ENDPOINT" "$PGS3_ACCESS_KEY" "$PGS3_SECRET_KEY" --api S3v4 --path on
mc ls pgs3
```

### 日常对象操作

```bash
# 建桶并上传文件，同时指定 Content-Type 与自定义元数据
mc mb "pgs3/$PGS3_BUCKET"
printf 'hello pgs3\n' > hello.txt
mc cp --attr "Content-Type=text/plain;owner=docs" hello.txt "pgs3/$PGS3_BUCKET/notes/hello.txt"

# 查看元数据、读取内容与列举前缀
mc stat "pgs3/$PGS3_BUCKET/notes/hello.txt"
mc cat  "pgs3/$PGS3_BUCKET/notes/hello.txt"
mc ls   "pgs3/$PGS3_BUCKET/notes/"

# 服务端复制（底层直接复用 SHA-256 内容块，无需重新上传）
mc cp "pgs3/$PGS3_BUCKET/notes/hello.txt" "pgs3/$PGS3_BUCKET/archive/hello.txt"

# 将本地目录镜像同步到指定前缀
mc mirror ./reports "pgs3/$PGS3_BUCKET/reports"
```

### 版本查看与恢复

`pgs3` 对所有桶永久开启版本控制：

```bash
# 列出对象的所有历史版本与删除标记
mc ls --versions "pgs3/$PGS3_BUCKET/notes/hello.txt"

# 按版本号读取或下载指定历史版本
mc cat --version-id 1 "pgs3/$PGS3_BUCKET/notes/hello.txt"
mc cp  --version-id 1 "pgs3/$PGS3_BUCKET/notes/hello.txt" ./hello-v1.txt

# 普通删除（写入删除标记，旧版本仍可按版本号读取）
mc rm "pgs3/$PGS3_BUCKET/notes/hello.txt"

# 永久删除某个指定版本
mc rm --version-id 1 "pgs3/$PGS3_BUCKET/notes/hello.txt"
```

### 生成临时下载链接

`mc share download` 在本地直接生成带有效期的 SigV4 预签名 GET URL，无需服务端额外接口：

```bash
mc share download --expire=10m "pgs3/$PGS3_BUCKET/archive/hello.txt"
```

> [!NOTE]
> MinIO 专属管理子命令及不在 `pgs3` 支持子集内的功能（如 `mc admin`、`mc anonymous`、`mc ilm`、`mc retention`、`mc tag`）会返回 `501 NotImplemented`。

## rclone {#rclone}

`rclone` 是 `pgs3` 官方发布验收矩阵的必测客户端之一，非常适合定时同步、端到端内容校验和大文件分段传输。

### 配置文件

在 `~/.config/rclone/rclone.conf` 中添加远端定义：

```ini
[pgs3]
type = s3
provider = Other
endpoint = http://127.0.0.1:9000
region = us-east-1
force_path_style = true
access_key_id = PGS3DEMOACCESS01
secret_access_key = <你的密钥>
```

如果不想把密钥落盘到配置文件，可将 `access_key_id` 和 `secret_access_key` 换成 `env_auth = true` 并通过环境变量传递，或直接以 `RCLONE_CONFIG_PGS3_*` 环境变量（`TYPE=s3`、`PROVIDER=Other`、`ENDPOINT`、`FORCE_PATH_STYLE=true`、`REGION=us-east-1` 及密钥）声明远端。

### 同步、校验与取回

```bash
# 建桶（当前租户已拥有该桶时保持幂等）
rclone mkdir "pgs3:$PGS3_BUCKET"

# 将本地目录同步到目标前缀
rclone sync ./reports "pgs3:$PGS3_BUCKET/reports" --checkers 4 --transfers 4

# 逐字节下载并比对校验和，验证完整性
rclone check --download ./reports "pgs3:$PGS3_BUCKET/reports"

# 将远程目录拉回本地
rclone copy "pgs3:$PGS3_BUCKET/reports" ./reports-restored
```

> [!WARNING]
> 只对专用的目标前缀执行 `rclone sync`。如果目标前缀下存在本地没有的对象，`sync` 会对其写入删除标记。

## Python（boto3） {#boto3}

在 `botocore.config.Config` 中显式设置 `signature_version="s3v4"` 和 `addressing_style="path"`。超过分段阈值的大文件会自动走分段上传（除最后一段外，每段至少 5 MiB）。

### 上传、条件写乐观锁与下载

```python
import os
import boto3
from botocore.config import Config

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["PGS3_ENDPOINT"],
    aws_access_key_id=os.environ["PGS3_ACCESS_KEY"],
    aws_secret_access_key=os.environ["PGS3_SECRET_KEY"],
    region_name="us-east-1",
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        retries={"max_attempts": 3},
        request_checksum_calculation="when_supported",
        response_checksum_validation="when_supported",
    ),
)

bucket = os.environ["PGS3_BUCKET"]

# 仅当对象不存在时写入（若已存在则返回 412 PreconditionFailed）
put_res = s3.put_object(
    Bucket=bucket,
    Key="python/config.json",
    Body=b'{"mode":"v1"}\n',
    ContentType="application/json",
    Metadata={"service": "worker"},
    IfNoneMatch="*",
)
etag = put_res["ETag"]

# 带当前 ETag 的 CAS 条件更新，防止并发覆盖
s3.put_object(
    Bucket=bucket,
    Key="python/config.json",
    Body=b'{"mode":"v2"}\n',
    ContentType="application/json",
    IfMatch=etag,
)

# 读取最新版本
obj = s3.get_object(Bucket=bucket, Key="python/config.json")
assert obj["Body"].read() == b'{"mode":"v2"}\n'
```

### 预签名 GET 与 PUT 链接

需要把临时读写权限交给浏览器或外部 Worker、又不想泄露租户密钥时，可以生成预签名 URL。服务端会严格校验 HTTP 方法、路径、查询参数、有效期，并继续执行映射角色的 RLS 权限隔离：

```python
import urllib.request

put_url = s3.generate_presigned_url(
    "put_object",
    Params={"Bucket": bucket, "Key": "python/upload.txt"},
    ExpiresIn=300,
)
get_url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": bucket, "Key": "python/upload.txt"},
    ExpiresIn=300,
)

req = urllib.request.Request(put_url, data=b"uploaded via presigned PUT\n", method="PUT")
with urllib.request.urlopen(req) as resp:
    assert resp.status == 200

with urllib.request.urlopen(get_url) as resp:
    assert resp.read() == b"uploaded via presigned PUT\n"
```

生产环境请始终通过 TLS 反向代理以 HTTPS 分发预签名链接，并按需设置尽量短的过期时间。

## DuckDB（httpfs） {#duckdb}

DuckDB 可以通过 `httpfs` 扩展直接按范围读取存放在 `pgs3` 里的 Parquet、CSV 或 JSON 文件，无需先下载到本地。

1. 生成一份示例 Parquet 文件并用 `mc` 上传到 `pgs3`：

   ```bash
   duckdb -c "COPY (SELECT i AS id, 'row-' || i AS label FROM range(100) t(i)) TO 'sample.parquet' (FORMAT PARQUET)"
   mc cp sample.parquet "pgs3/$PGS3_BUCKET/analytics/sample.parquet"
   ```

2. 在 DuckDB 中创建 S3 Secret 并直接查询（`ENDPOINT` 只填 `主机:端口`、不带协议头；经过 TLS 代理时把 `USE_SSL` 设为 `true`）：

   ```sql
   INSTALL httpfs;
   LOAD httpfs;

   CREATE SECRET pgs3_local (
       TYPE s3,
       KEY_ID 'PGS3DEMOACCESS01',
       SECRET '<你的密钥>',
       REGION 'us-east-1',
       ENDPOINT '127.0.0.1:9000',
       URL_STYLE 'path',
       USE_SSL false
   );

   SELECT count(*), min(id), max(id)
   FROM read_parquet('s3://my-artifacts/analytics/sample.parquet');
   ```

   ```text
   ┌──────────────┬─────────┬─────────┐
   │ count_star() │ min(id) │ max(id) │
   │    int64     │  int64  │  int64  │
   ├──────────────┼─────────┼─────────┤
   │          100 │       0 │      99 │
   └──────────────┴─────────┴─────────┘
   ```
{.steps}

## s3fs（Linux FUSE 挂载） {#s3fs}

在具备 `/dev/fuse` 和 `fusermount3` 的 Linux 主机上，可以把 `pgs3` 桶挂载为本地目录，供只支持文件路径的传统工具读写：

```bash
umask 077
printf '%s:%s\n' "$PGS3_ACCESS_KEY" "$PGS3_SECRET_KEY" > /tmp/pgs3.passwd
mkdir -p /tmp/pgs3-mnt

s3fs "$PGS3_BUCKET" /tmp/pgs3-mnt \
  -o passwd_file=/tmp/pgs3.passwd \
  -o "url=$PGS3_ENDPOINT" \
  -o use_path_request_style

ls -la /tmp/pgs3-mnt
fusermount3 -u /tmp/pgs3-mnt
rm -f /tmp/pgs3.passwd
```

`s3fs` 会把文件重命名和原地编辑拆成多次 S3 请求，不提供 POSIX 文件锁或原子目录移动。不要在 `s3fs` 挂载目录上运行数据库、Git 仓库或依赖文件锁的程序。
