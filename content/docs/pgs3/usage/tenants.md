---
title: "Manage tenants and credentials"
description: "An S3 access key identifies a PostgreSQL tenant role. Provision this mapping as an operator and use ordinary S3 credentials for application traffic."
weight: 30
---

An S3 access key identifies a PostgreSQL tenant role. Provision this mapping as an operator and use ordinary S3 credentials for application traffic.

## Runtime and tenant roles {#roles}

The HTTP worker connects as a restricted service role and switches locally to the authenticated tenant in each request transaction. RLS filters bucket and object rows. Use unprivileged NOLOGIN tenant roles. The default service role is created at install/update; a custom one must already exist, have no inbound members and meet the [configuration contract](/docs/pgs3/reference/configuration/#settings).

## Create and rotate keys {#keys}

Use the [credential setup](/docs/pgs3/getting-started/#start) with a freshly generated secret. Use separate credentials per client. Rotate secrets through a protected session and revoke unused keys. Tenant APIs default to EXECUTE PUBLIC; restrict grants when bucket creation must be allowlisted. Role or ACL drift on the service identity can take the HTTP pool offline.

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `create_credential(text, text, name, boolean)` | `boolean` | `enabled = true` | Create key, secret and role binding. |
| `rotate_credential(text, text)` | `boolean` | — | Replace the signing secret. |
| `set_credential_role(text, name)` | `boolean` | — | Reassign the key to a tenant role. |
| `set_credential_enabled(text, boolean)` | `boolean` | — | Suspend or enable the key. |
| `delete_credential(text)` | `boolean` | — | Remove the access key. |
{.fields meta="type default"}

## Audit access {#audit}

Review non-secret credential columns as an operator and worker status through `pgs3.worker_state`. Never expose raw credential rows to tenants. SigV4 requires recoverable secrets; protect replicas, dumps and backups accordingly.

```sql
SELECT access_key,role_name,enabled,created_at FROM pgs3.credential ORDER BY access_key;
SELECT pgs3.extension_version();
```
