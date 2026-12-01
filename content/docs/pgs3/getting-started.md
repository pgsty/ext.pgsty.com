---
title: "Write and recover your first object"
description: "This walkthrough creates a tenant, starts a local HTTP pool and uses AWS CLI to recover the first revision after an overwrite and delete. Use a disposable Linux PostgreSQL database with the pgs3 files already installed."
weight: 10
---

This walkthrough creates a tenant, starts a local HTTP pool and uses AWS CLI to recover the first revision after an overwrite and delete. Use a disposable Linux PostgreSQL database with the pgs3 files already installed.

## Prepare a disposable database {#prepare}

Use the [installation guide](/docs/pgs3/installation/) for packages or a tagged development image. Run the following blocks in one shell on the same host as the server, with psql connected as its administrator (for Docker, use the next section’s connection settings). Keep port 9000 free, use the loopback listener and allow worker slots for the launcher, HTTP and GC. The examples use AWS CLI v2 and OpenSSL.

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

## Start a disposable PostgreSQL server {#container}

For the image built in the installation guide, run the following in the host shell before creating credentials. If using an already provisioned disposable database, keep its connection variables instead.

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

## Create credentials and start workers {#start}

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

Success means a desired HTTP worker reached running state. The database connection, a listening socket or the return value of start alone does not establish object service readiness.

## Create, write and read {#object}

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

## Recover the original revision {#history}

```bash
printf 'second revision\n' > "$work/second"
s3api put-object --bucket "$PGS3_BUCKET" --key notes/hello --body "$work/second"
s3api list-object-versions --bucket "$PGS3_BUCKET" --prefix notes/hello
s3api delete-object --bucket "$PGS3_BUCKET" --key notes/hello
s3api get-object --bucket "$PGS3_BUCKET" --key notes/hello --version-id "$v1" "$work/history"
cmp "$work/first" "$work/history"
```

Deleting without a version ID inserts a delete marker. An explicit version ID still addresses the original content. Deleting a specific version permanently removes that version.

## Stop the demo {#cleanup}

```bash
psql -X -v ON_ERROR_STOP=1 -c 'SELECT pgs3.stop()'
rm -r "$work"
unset AWS_SECRET_ACCESS_KEY AWS_ACCESS_KEY_ID AWS_CONFIG_FILE
```

If you created the container above, remove its demo data with `docker rm -fv pgs3-site-demo` and unset `PGPASSWORD`.

Remove the disposable database or container and its anonymous data volume when finished. If a signed request fails, check the endpoint, clock, path-style addressing, credential status and worker state. Continue with the [client guides](/docs/pgs3/usage/clients/).
