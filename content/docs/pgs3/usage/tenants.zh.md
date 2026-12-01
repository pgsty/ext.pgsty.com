---
title: "管理租户与凭据"
description: "访问密钥映射到 PostgreSQL 租户角色。由运维角色建立映射，应用只使用自己的 S3 凭据。"
weight: 30
---

访问密钥映射到 PostgreSQL 租户角色。由运维角色建立映射，应用只使用自己的 S3 凭据。

## 运行角色与租户身份 {#roles}

HTTP worker 以受限服务角色连接，每次请求在事务内切换到已认证的租户，RLS 决定可见的桶和对象。租户建议使用低权限 NOLOGIN 角色。安装或升级时可创建默认服务角色，自定义角色须预先建立、无入向成员且满足[配置约束](/zh/docs/pgs3/reference/configuration/#settings)。

## 发放、轮换与停用 {#keys}

按[凭据示例](/zh/docs/pgs3/getting-started/#start)生成随机密钥并按客户端分配。通过受保护的会话轮换密钥，及时撤回停用账号。租户接口默认允许 PUBLIC 执行，如需限制建桶应调整授权。服务角色属性或授权漂移可能导致监听池下线。

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `create_credential(text, text, name, boolean)` | `boolean` | `enabled = true` | 创建密钥并绑定角色。 |
| `rotate_credential(text, text)` | `boolean` | — | 替换签名密钥。 |
| `set_credential_role(text, name)` | `boolean` | — | 重新绑定租户。 |
| `set_credential_enabled(text, boolean)` | `boolean` | — | 停用或启用密钥。 |
| `delete_credential(text)` | `boolean` | — | 移除密钥。 |
{.fields meta="type default"}

## 核查权限 {#audit}

管理员通过凭据表的非密钥字段与 `pgs3.worker_state` 检查服务。租户不应读取原始凭据行。SigV4 需要可恢复的密钥，备库和备份同样需要访问控制。

```sql
SELECT access_key,role_name,enabled,created_at FROM pgs3.credential ORDER BY access_key;
SELECT pgs3.extension_version();
```
