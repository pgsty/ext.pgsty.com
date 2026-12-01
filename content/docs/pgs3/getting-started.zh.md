---
title: "写入并取回第一个对象版本"
description: "这套示例会创建租户并手动启动 HTTP worker，演示对象覆盖、删除后如何取回初版。请在已安装 pgs3 文件的 Linux 临时库上执行。"
weight: 10
---

这套示例会创建租户并手动启动 HTTP worker，演示对象覆盖、删除后如何取回初版。请在已安装 pgs3 文件的 Linux 临时库上执行。

## 准备临时数据库 {#prepare}

可按[安装指南](/zh/docs/pgs3/installation/)装包或构建带扩展的镜像。以下命令在能用回环地址访问服务的同一个 shell 中连续运行，psql 连接演示库的管理员账号；容器方案见下节。留出 9000 端口以及 launcher、HTTP、GC 的 worker 名额，准备 AWS CLI v2 和 OpenSSL。

```bash
export PGS3_ENDPOINT=http://127.0.0.1:9000
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=''
export AWS_ACCESS_KEY_ID=PGS3DEMOACCESS01
export AWS_SECRET_ACCESS_KEY="$(openssl rand -hex 32)"
export PGS3_BUCKET="ext-demo-$(date +%s)"
work=$(mktemp -d "${TMPDIR:-/tmp}/pgs3-demo.XXXXXXXX")
export AWS_CONFIG_FILE="$work/aws-config"
aws configure set default.s3.addressing_style path
aws configure set default.s3.multipart_threshold 8MB
```

## 启动独立的 PostgreSQL 实例 {#container}

使用安装页构建的镜像时，在宿主机 shell 执行以下命令。已有专用演示库时，可沿用该库连接参数并跳过容器。

```bash
export PGHOST=127.0.0.1 PGPORT=55432 PGDATABASE=postgres PGUSER=postgres
export PGPASSWORD="$(openssl rand -hex 24)"
docker run -d --name pgs3-site-demo -e POSTGRES_PASSWORD="$PGPASSWORD" \
  -p 127.0.0.1:55432:5432 -p 127.0.0.1:9000:9000 \
  "${PGS3_IMAGE:-pgs3-test:pg17}" postgres -c max_worker_processes=16 \
  -c pgs3.listen_addr=0.0.0.0 -c pgs3.workers=2
for attempt in $(seq 1 60); do
  pg_isready -q && break
  sleep 1
done
psql -XAtc 'SELECT version()'
```

## 创建租户并启动 worker {#start}

```bash
psql -X -v ON_ERROR_STOP=1 <<'SQL'
\getenv demo_secret AWS_SECRET_ACCESS_KEY
\getenv demo_key AWS_ACCESS_KEY_ID
CREATE EXTENSION pgs3;
CREATE ROLE pgs3_demo NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
SELECT pgs3.create_credential(:'demo_key', :'demo_secret', 'pgs3_demo');
SELECT pgs3.start();
SQL
ready=0
for attempt in $(seq 1 30); do
  ready=$(psql -XAtc "SELECT count(*) FROM pgs3.worker_state
    WHERE worker_kind='http' AND desired AND status='running'")
  [ "$ready" -gt 0 ] && break
  sleep 1
done
test "$ready" -gt 0
psql -X -c 'TABLE pgs3.stats'
```

确认有期望运行的 HTTP worker 进入 running，再发起对象请求。psql 能连上、端口已监听或 start 返回真都不足以验证对象服务。

## 建桶、写入与校验 {#object}

```bash
s3api() { aws --endpoint-url "$PGS3_ENDPOINT" s3api "$@"; }
s3api create-bucket --bucket "$PGS3_BUCKET"
printf 'first revision\n' > "$work/first"
v1=$(s3api put-object --bucket "$PGS3_BUCKET" --key notes/hello --body "$work/first" \
  --content-type text/plain --metadata stage=demo --query VersionId --output text)
s3api head-object --bucket "$PGS3_BUCKET" --key notes/hello
s3api list-objects-v2 --bucket "$PGS3_BUCKET" --prefix notes/
s3api get-object --bucket "$PGS3_BUCKET" --key notes/hello "$work/download"
cmp "$work/first" "$work/download"
mkdir "$work/input"
cp "$work/first" "$work/input/sample"
aws --endpoint-url "$PGS3_ENDPOINT" s3 sync "$work/input" "s3://$PGS3_BUCKET/input/"
aws --endpoint-url "$PGS3_ENDPOINT" s3 ls "s3://$PGS3_BUCKET/input/" --recursive
```

## 取回初版 {#history}

```bash
printf 'second revision\n' > "$work/second"
s3api put-object --bucket "$PGS3_BUCKET" --key notes/hello --body "$work/second"
s3api list-object-versions --bucket "$PGS3_BUCKET" --prefix notes/hello
s3api delete-object --bucket "$PGS3_BUCKET" --key notes/hello
s3api get-object --bucket "$PGS3_BUCKET" --key notes/hello --version-id "$v1" "$work/history"
cmp "$work/first" "$work/history"
```

不带版本号删除只会产生删除标记。通过先前记录的 VersionId 仍能读取初版；指定版本号删除会永久移除该版本。

## 停止演示 {#cleanup}

```bash
psql -X -v ON_ERROR_STOP=1 -c 'SELECT pgs3.stop()'
rm -r "$work"
unset AWS_SECRET_ACCESS_KEY AWS_ACCESS_KEY_ID AWS_CONFIG_FILE
```

若按上文创建了容器，运行 `docker rm -fv pgs3-site-demo` 释放演示数据卷，然后 unset PGPASSWORD。

结束后释放演示库或容器及其匿名卷。请求失败时，依次核对端点、时钟、路径式寻址、凭据状态及 worker 状态。其他客户端见[使用指南](/zh/docs/pgs3/usage/clients/)。
