# Kubernetes 联调模板

清单包含 Web、MCP、MongoDB、Redis、导出文件 PVC 与 Ingress。先在隔离环境构建镜像并将镜像地址替换为实际仓库版本。配置 `configmap.yaml` 的 ERP、模型、前端域名和存储地址。通过组织的密钥管理流程注入 Web 的 JWT 签名密钥、MCP 内部令牌与模型凭证。`secret.example.yaml` 提供字段名称。单独创建 erp-connection Secret，仅向 MCP 注入 ERP_SERVICE_TOKEN。ERP_BASE_URL 需要配置可信的 HTTPS 地址。

Web 与 MCP 需要访问同一应用数据库。MCP 服务留在集群内。Ingress 应启用 TLS、关闭 SSE 缓冲，并按实际流的时长设置上游超时。多 Web 实例需要可用的共享导出 PVC，验证 StorageClass 对 ReadWriteMany 的支持。

清单使用 privileged DinD 作为联调运行时，Docker TCP 监听仅限 Pod 回环。可在独立执行节点配置 gVisor 或其他隔离运行时。仅应用 `RuntimeClass` 不会为 DinD 创建的子容器自动配置隔离。正式部署前应接入独立沙箱服务，验证实际运行时选项，并为数据库、Redis 和内部网络补齐认证、网络策略及备份。详见 [运行与验收](../docs/运行与验收.md)。
