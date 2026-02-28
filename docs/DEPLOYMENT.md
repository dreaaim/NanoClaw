# NanoClaw 部署文档

## 概述

本文档详细介绍 NanoClaw 项目的各种部署方式，包括本地开发环境部署、Docker 容器化部署、Kubernetes 集群部署以及生产环境最佳实践。NanoClaw 采用模块化架构，支持灵活的部署配置，可以根据实际需求选择合适的部署方式。

## 部署架构

### 系统架构概览

NanoClaw 部署架构包括以下核心组件：

```
                    ┌─────────────────┐
                    │   Load Balancer │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
        ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐
        │  AG-UI    │  │   API     │  │  Agent    │
        │  Server   │  │   Server  │  │  Manager  │
        └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
              │              │              │
              └──────────────┼──────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
  ┌─────▼─────┐       ┌──────▼──────┐      ┌─────▼─────┐
  │  Sandbox  │       │   Memory    │      │   Model   │
  │ (Docker) │       │   (mem0)    │      │  Client   │
  └───────────┘       └─────────────┘      └───────────┘
```

### 组件说明

- **AG-UI Server**：提供前端交互界面，基于 FastAPI + SSE
- **API Server**：提供 RESTful API 接口
- **Agent Manager**：管理 Agent 生命周期和任务调度
- **Sandbox**：Docker 沙箱执行环境
- **Memory**：mem0 记忆存储后端
- **Model Client**：OpenAI/Azure OpenAI 客户端

## 环境要求

### 硬件要求

| 环境 | CPU | 内存 | 磁盘 |
|------|-----|------|------|
| 开发环境 | 2 核 | 4GB | 20GB |
| 测试环境 | 4 核 | 8GB | 50GB |
| 生产环境 | 8+ 核 | 16GB+ | 100GB+ |

### 软件要求

| 软件 | 版本要求 | 说明 |
|------|---------|------|
| Python | 3.10+ | 运行时环境 |
| Docker | 20.10+ | 沙箱容器运行 |
| Docker Compose | 2.0+ | 容器编排 |
| kubectl | 1.24+ | Kubernetes 客户端 |
| Kubernetes | 1.24+ | 容器编排平台 |

## 本地开发环境部署

### 方式一：直接运行

#### 1. 克隆项目

```bash
git clone https://github.com/your-org/NanoClaw.git
cd NanoClaw
```

#### 2. 创建虚拟环境

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

#### 3. 安装依赖

```bash
pip install -e .
```

#### 4. 配置环境变量

创建 `.env` 文件：

```bash
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# NanoClaw 配置
NANOCLAW_DEBUG=true
NANOCLAW_LOG_LEVEL=DEBUG
```

#### 5. 启动服务

```bash
# 启动 API 服务（端口 8000）
python -m nanoclaw.api

# 启动 AG-UI 服务（端口 8888）
python -m nanoclaw.agui.server
```

### 方式二：Docker Compose 本地开发

#### 1. 创建 docker-compose.yaml

```yaml
version: '3.8'

services:
  nanoclaw-api:
    build: .
    command: python -m nanoclaw.api
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
      - NANOCLAW_DEBUG=true
    volumes:
      - ./data:/app/data
    depends_on:
      - nanoclaw-sandbox

  nanoclaw-agui:
    build: .
    command: python -m nanoclaw.agui.server
    ports:
      - "8888:8888"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
    depends_on:
      - nanoclaw-api

  nanoclaw-sandbox:
    build: .
    command: python -m nanoclaw.sandbox
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock

  nanoclaw-memory:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    volumes:
      - ./data/chroma:/chroma/chroma
```

#### 2. 启动服务

```bash
docker-compose up -d
```

#### 3. 查看服务状态

```bash
docker-compose ps
docker-compose logs -f
```

## Docker 容器化部署

### 构建 Docker 镜像

#### 1. 创建 Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建非 root 用户
RUN useradd -m -u 1000 nanoclaw && \
    chown -R nanoclaw:nanoclaw /app
USER nanoclaw

# 暴露端口
EXPOSE 8000 8888

# 启动命令
CMD ["python", "-m", "nanoclaw.api"]
```

#### 2. 构建镜像

```bash
docker build -t nanoclaw:latest .
```

#### 3. 运行容器

```bash
# 运行 API 服务
docker run -d \
  --name nanoclaw-api \
  -p 8000:8000 \
  -e OPENAI_API_KEY=${OPENAI_API_KEY} \
  -e OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini} \
  -v nanoclaw-data:/app/data \
  nanoclaw:latest

# 运行 AG-UI 服务
docker run -d \
  --name nanoclaw-agui \
  -p 8888:8888 \
  -e OPENAI_API_KEY=${OPENAI_API_KEY} \
  -e OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini} \
  nanoclaw:latest \
  python -m nanoclaw.agui.server
```

### Docker Compose 生产部署

```yaml
version: '3.8'

services:
  nanoclaw-api:
    image: nanoclaw:latest
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
      - NANOCLAW_ENVIRONMENT=production
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
    volumes:
      - nanoclaw-data:/app/data
    networks:
      - nanoclaw-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  nanoclaw-agui:
    image: nanoclaw:latest
    command: python -m nanoclaw.agui.server
    ports:
      - "8888:8888"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
    networks:
      - nanoclaw-network
    depends_on:
      - nanoclaw-api
    restart: unless-stopped

  nanoclaw-sandbox:
    image: nanoclaw:latest
    command: python -m nanoclaw.sandbox
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    networks:
      - nanoclaw-network
    privileged: false
    restart: unless-stopped

  nanoclaw-memory:
    image: chromadb/chroma:latest
    volumes:
      - chroma-data:/chroma/chroma
    networks:
      - nanoclaw-network
    restart: unless-stopped

  otel-collector:
    image: otel/opentelemetry-collector:latest
    command: ["--config=/etc/otel-collector-config.yaml"]
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
    networks:
      - nanoclaw-network

volumes:
  nanoclaw-data:
  chroma-data:

networks:
  nanoclaw-network:
    driver: bridge
```

## Kubernetes 部署

### Helm Chart 部署

#### 1. 添加 Helm 仓库

```bash
helm repo add nanoclaw https://your-org.github.io/nanoclaw-charts
helm repo update
```

#### 2. 创建 values.yaml

```yaml
replicaCount: 3

image:
  repository: nanoclaw:latest
  pullPolicy: IfNotPresent

service:
  api:
    type: ClusterIP
    port: 8000
  agui:
    type: LoadBalancer
    port: 8888

ingress:
  enabled: true
  className: nginx
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
  hosts:
    - host: api.nanoclaw.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: nanoclaw-tls
      hosts:
        - api.nanoclaw.example.com

env:
  - name: OPENAI_API_KEY
    valueFrom:
      secretKeyRef:
        name: nanoclaw-secrets
        key: openai-api-key
  - name: OPENAI_MODEL
    value: "gpt-4o-mini"
  - name: OTEL_EXPORTER_OTLP_ENDPOINT
    value: "http://otel-collector:4317"

resources:
  limits:
    cpu: 2000m
    memory: 4Gi
  requests:
    cpu: 1000m
    memory: 2Gi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70

persistence:
  enabled: true
  storageClass: "standard"
  accessMode: ReadWriteOnce
  size: 50Gi
```

#### 3. 部署

```bash
# 创建命名空间
kubectl create namespace nanoclaw

# 部署
helm install nanoclaw nanoclaw/nanoclaw -n nanoclaw -f values.yaml

# 查看状态
kubectl get pods -n nanoclaw
kubectl get svc -n nanoclaw
```

### Kubernetes 资源配置

#### Deployment 配置

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nanoclaw-api
  namespace: nanoclaw
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nanoclaw-api
  template:
    metadata:
      labels:
        app: nanoclaw-api
    spec:
      containers:
      - name: nanoclaw-api
        image: nanoclaw:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: nanoclaw-secrets
              key: openai-api-key
        - name: OPENAI_MODEL
          value: "gpt-4o-mini"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
```

#### Service 配置

```yaml
apiVersion: v1
kind: Service
metadata:
  name: nanoclaw-api
  namespace: nanoclaw
spec:
  selector:
    app: nanoclaw-api
  ports:
  - name: http
    port: 8000
    targetPort: 8000
  type: ClusterIP
```

#### Ingress 配置

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: nanoclaw-ingress
  namespace: nanoclaw
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
  - hosts:
    - api.nanoclaw.example.com
    secretName: nanoclaw-tls
  rules:
  - host: api.nanoclaw.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: nanoclaw-api
            port:
              number: 8000
```

### 部署清单

```bash
# 创建命名空间
kubectl create namespace nanoclaw

# 创建 Secrets
kubectl create secret generic nanoclaw-secrets \
  --from-literal=openai-api-key=$OPENAI_API_KEY \
  --namespace nanoclaw

# 部署 ConfigMap
kubectl apply -f configmap.yaml -n nanoclaw

# 部署应用
kubectl apply -f deployment.yaml -n nanoclaw
kubectl apply -f service.yaml -n nanoclaw
kubectl apply -f ingress.yaml -n nanoclaw

# 验证部署
kubectl get pods -n nanoclaw
kubectl get svc -n nanoclaw
kubectl get ingress -n nanoclaw
```

## 生产环境最佳实践

### 安全配置

#### 1. 使用 Secrets 管理敏感信息

```bash
# 创建 Kubernetes Secrets
kubectl create secret docker-registry nanoclaw-registry \
  --docker-server=https://index.docker.io/v1/ \
  --docker-username=${DOCKER_USERNAME} \
  --docker-password=${DOCKER_PASSWORD} \
  --namespace=nanoclaw

# 使用 Kubernetes Secrets
kubectl apply -f - <<EOF
apiVersion: v1
kind: Secret
metadata:
  name: nanoclaw-secrets
  namespace: nanoclaw
type: Opaque
stringData:
  openai-api-key: ${OPENAI_API_KEY}
EOF
```

#### 2. 配置网络安全策略

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: nanoclaw-network-policy
  namespace: nanoclaw
spec:
  podSelector:
    matchLabels:
      app: nanoclaw-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: nanoclaw-memory
    ports:
    - protocol: TCP
      port: 8000
```

#### 3. 配置 Pod 安全策略

```yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: nanoclaw-psp
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
  - ALL
  volumes:
  - 'configMap'
  - 'emptyDir'
  - 'projected'
  - 'secret'
  - 'downwardAPI'
  - 'persistentVolumeClaim'
  hostNetwork: false
  hostIPC: false
  hostPID: false
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  supplementalGroups:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
```

### 高可用配置

#### 1. 多副本部署

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nanoclaw-api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

#### 2. Pod Anti-Affinity

```yaml
spec:
  affinity:
    podAntiAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - labelSelector:
          matchLabels:
            app: nanoclaw-api
        topologyKey: kubernetes.io/hostname
```

#### 3. 健康检查

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10
  failureThreshold: 3
  successThreshold: 1
  timeoutSeconds: 5

readinessProbe:
  httpGet:
    path: /ready
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 5
  failureThreshold: 3
  successThreshold: 1
  timeoutSeconds: 3
```

### 监控和告警

#### 1. Prometheus 配置

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: nanoclaw-monitor
  namespace: monitoring
spec:
  selector:
    matchLabels:
      app: nanoclaw-api
  endpoints:
  - port: http
    path: /metrics
    interval: 30s
```

#### 2. 告警规则

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: nanoclaw-alerts
  namespace: monitoring
spec:
  groups:
  - name: nanoclaw
    rules:
    - alert: NanoClawHighErrorRate
      expr: rate(nanoclaw_requests_errors_total[5m]) > 0.1
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "NanoClaw high error rate"
        description: "NanoClaw error rate is {{ $value }}%"
    - alert: NanoClawHighLatency
      expr: histogram_quantile(0.95, rate(nanoclaw_request_duration_seconds_bucket[5m])) > 5
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "NanoClaw high latency"
        description: "P95 latency is {{ $value }}s"
    - alert: NanoClawPodNotReady
      expr: kube_pod_status_ready{namespace="nanoclaw",condition="true"} == 0
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "NanoClaw pod not ready"
```

### 资源管理

#### 1. 资源配额

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: nanoclaw-quota
  namespace: nanoclaw
spec:
  hard:
    requests.cpu: "10"
    requests.memory: 20Gi
    limits.cpu: "20"
    limits.memory: 40Gi
    pods: "20"
    services: "10"
    secrets: "10"
    configmaps: "10"
```

#### 2. 限制范围

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: nanoclaw-limits
  namespace: nanoclaw
spec:
  limits:
  - max:
      cpu: "4"
      memory: 8Gi
    min:
      cpu: "100m"
      memory: 128Mi
    default:
      cpu: "1"
      memory: 2Gi
    defaultRequest:
      cpu: "500m"
      memory: 1Gi
    type: Container
```

### 备份和恢复

#### 1. 定期备份策略

```bash
# 备份 Kubernetes 资源
kubectl get all,configmap,secret -n nanoclaw -o yaml > backup.yaml

# 备份持久化数据
kubectl exec -n nanoclaw deployment/nanoclaw-memory -- \
  mongodump --archive=/backup/mongo-$(date +%Y%m%d).archive

# 备份到对象存储
kubectl cp nanoclaw/mongodb-0:/data/backup.tar.gz \
  ./backups/mongodb-$(date +%Y%m%d).tar.gz
```

#### 2. 恢复流程

```bash
# 恢复 Kubernetes 资源
kubectl apply -f backup.yaml

# 恢复持久化数据
kubectl cp ./backups/mongodb-20240101.tar.gz \
  nanoclaw/mongodb-0:/data/restore.tar.gz

kubectl exec -n nanoclaw deployment/nanoclaw-memory -- \
  mongorestore --archive=/data/restore.tar.gz
```

## 运维管理

### 日志管理

#### 1. 结构化日志配置

```yaml
logging:
  level: INFO
  format: json
  output: stdout
  
  # 日志轮转
  rotation:
    max_size: 100MB
    max_backups: 10
    max_age: 30
    compress: true
```

#### 2. 日志收集

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluent-bit-config
  namespace: logging
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         5
        Log_Level    info
        Daemon       off
        Parsers_File parsers.conf

    [INPUT]
        Name              tail
        Path              /var/log/containers/*.log
        Parser            docker
        Tag               kube.*
        Refresh_Interval  5

    [FILTER]
        Name                kubernetes
        Match               kube.*
        Kube_URL            https://kubernetes.default.svc:443
        Merge_Log           On
        Keep_Log            Off
        K8S-Logging.Parser On
        K8S-Logging.Exclude On

    [OUTPUT]
        Name            es
        Match           kube.*
        Host            elasticsearch.logging.svc
        Port            9200
        Logstash_Format On
        Retry_Limit     False
```

### 性能优化

#### 1. 数据库连接池

```python
from nanoclaw.model.openai import OpenAIClient

client = OpenAIClient(
    api_key=api_key,
    max_connections=100,      # 最大连接数
    max_keepalive=20,         # 保持连接数
    timeout=60,              # 超时时间
)
```

#### 2. 缓存配置

```yaml
cache:
  enabled: true
  backend: redis
  ttl: 3600
  redis:
    host: redis-master
    port: 6379
    password: ${REDIS_PASSWORD}
    db: 0
    max_connections: 50
```

#### 3. 异步处理

```python
import asyncio
from nanoclaw.workflow import WorkflowEngine

engine = WorkflowEngine(
    max_workers=10,        # 最大工作线程
    queue_size=1000,      # 队列大小
)

# 异步执行工作流
async def run_workflow():
    result = await engine.execute_async("workflow_id", input_data)
    return result
```

## 故障排查

### 常见问题

#### 1. 服务启动失败

```bash
# 检查日志
kubectl logs -n nanoclaw deployment/nanoclaw-api

# 检查资源
kubectl describe pod -n nanoclaw <pod-name>

# 检查配置
kubectl get configmap -n nanoclaw nanoclaw-config -o yaml
```

#### 2. 性能问题

```bash
# 检查资源使用
kubectl top pods -n nanoclaw

# 检查网络
kubectl exec -it <pod-name> -n nanoclaw -- curl localhost:8000/metrics

# 检查数据库连接
kubectl exec -it <pod-name> -n nanoclaw -- nc -zv memory 8000
```

#### 3. 内存泄漏

```bash
# 导出堆转储
kubectl exec -it <pod-name> -n nanoclaw -- \
  python -m debugpy --listen localhost:5678 \
  /path/to/app

# 查看内存使用趋势
kubectl top pods -n nanoclaw --sort-by=memory
```

### 紧急恢复

```bash
# 紧急回滚
kubectl rollout undo deployment/nanoclaw-api -n nanoclaw

# 重启服务
kubectl rollout restart deployment/nanoclaw-api -n nanoclaw

# 紧急扩展
kubectl scale deployment/nanoclaw-api -n nanoclaw --replicas=10
```

## 相关文档

- [配置说明](./CONFIG.md)
- [入门指引](./GETTING_STARTED.md)
- [设计文档](./DESIGN.md)
- [项目结构](./PROJECT_STRUCTURE.md)
