---
title: "端点运维"
description: "每个数据库配置一个端点，流量通过前置 TLS 代理接入。开放写入前检查 worker 身份、备份恢复与实际签名请求。"
weight: 40
---

每个数据库配置一个端点，流量通过前置 TLS 代理接入。开放写入前检查 worker 身份、备份恢复与实际签名请求。

## 部署与预检 {#preflight}

记录 PG 小版本和扩展包版本，给 launcher、HTTP、GC 和其他扩展预留 worker。核对 Linux SO_REUSEPORT、空闲端口、服务角色、目标数据库、WAL 与磁盘容量、代理上限及备份加密。先绑定回环地址，再选择[启动模式](/zh/docs/pgs3/installation/)。

## nginx 终止 TLS {#proxy}

替换服务域名与证书路径。保留含端口的 Host、原始路径、查询串和签名头，proxy_pass 后不带 URI。按实测容量设置上传上限与超时。

```nginx
upstream pgs3_backend {
    server 127.0.0.1:9000;
    keepalive 64;
}

server {
    listen 443 ssl;
    server_name s3.example.internal;

    ssl_certificate     /etc/nginx/tls/s3.crt;
    ssl_certificate_key /etc/nginx/tls/s3.key;

    client_max_body_size 0;
    client_body_timeout 300s;

    location / {
        # No URI component on proxy_pass: retain the original request URI.
        proxy_pass http://pgs3_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Connection "";
        proxy_request_buffering off;
        proxy_buffering off;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

## 主备路由 {#routing}

写请求和写后即读走主库。路由检查结合 pg_is_in_recovery()、worker 状态与已签名的读取。备库写返回 503 ServiceUnavailable；重试有版本语义的写入前先确认是否已提交，配合 ETag 或 If-None-Match。故障切换时先隔离旧主库。

## 备份与恢复 {#backup}

使用覆盖全部表空间的物理基础备份与 WAL/PITR，并保护可还原密钥。恢复后先关闭流量，核对库文件与目录版本、引用计数和未完成上传，抽验内联及分块对象摘要，复查租户权限、停用被 PITR 恢复的旧凭据。对象状态的逻辑备份恢复和逻辑复制尚无受支持的恢复流程。

## 监控、清理与膨胀 {#monitor}

```sql
SELECT worker_kind,desired,status,count(*) FROM pgs3.worker_state GROUP BY 1,2,3;
TABLE pgs3.stats;
```

关注期望与运行 worker 的差距、错误、时延、在途请求、字节数、上传租约与 GC 积压。指标定期刷出，备库可能无指标。检查分区、TOAST、死元组、检查点、WAL 和重放延迟。保持 autovacuum 开启，大批量写入或分叉后 ANALYZE。LISTEN pgs3 只发操作类别；需要重放的订阅者应自行持久化授权可见的事件。

## 配置变更与停机 {#changes}

每次调整一项，重载后核对实际监听地址、配置代次和签名请求。重新绑定失败时旧端口可能仍在服务。先排空流量，再调用 pgs3.stop() 停止动态池；实例关闭也会结束 worker。见[重载与重启](/zh/docs/pgs3/reference/configuration/#reload)。

## 故障处置 {#incidents}

端口可连而请求失败，检查 worker 状态、目标库和角色授权。经代理后签名出错，核对 Host、原始 URI、时钟和区域。待处理上传积压时先查租约与 GC。怀疑引用计数损坏则暂停写入和 GC，保留备份并核对版本、分块和区间引用。worker 异常后检查日志，验证已提交对象可读、租户隔离有效后恢复流量。

## 升级、回滚与验收 {#upgrade}

升级前取得可恢复的物理备份，安排停机窗口，按[升级流程](/zh/docs/pgs3/installation/#upgrade)更新各数据库。回滚采用与软件版本兼容的物理恢复点。接回生产客户端前验证读写、列表、租户隔离、备份可恢复性与负载性能。[验收记录](/spec/pgs3/acceptance/) · [性能报告](/spec/pgs3/perf/)。
