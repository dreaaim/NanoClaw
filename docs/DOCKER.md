# NanoClaw Docker 部署指南

## 概述

本文档详细介绍 NanoClaw 项目的 Docker 容器化部署方案，包括 Docker 镜像构建、Docker Compose 本地开发部署和生产环境部署。Docker 容器化部署可以简化应用的部署和管理，提高系统的可移植性和可扩展性。

## 目录

- [Docker 基础](#docker-基础)
- [构建 Docker 镜像](#构建-docker-镜像)
- [Docker Compose 本地开发部署](#docker-compose-本地开发部署)
- [Docker Compose 生产环境部署](#docker-compose-生产环境部署)
- [服务发现和通信](#服务发现和通信)
- [数据持久化](#数据持久化)
- [健康检查和监控](#健康检查和监控)
- [网络配置](#网络配置)
- [常见问题排查](#常见问题排查)

## Docker 基础

### 核心概念

#### 1. 镜像 (Image)

镜像是只读模板，用于创建 Docker 容器。NanoClaw 项目包含以下核心镜像：

- **nanoclaw-api**: API 服务镜像
- **nanoclaw-agui**: AG-UI 前端服务镜像
- **nanoclaw-sandbox**: 沙箱执行环境镜像

#### 2. 容器 (Container)

容器是镜像的运行实例。每个 NanoClaw 服务都运行在独立的容器中：

```bash
# 查看运行中的容器
docker ps

# 查看所有容器（包括停止的）
docker ps -a
```

#### 3. 卷 (Volume)

卷用于持久化容器数据，确保数据在容器重启后不会丢失：

```bash
# 创建卷
docker volume create nanoclaw-data

# 列出卷
docker volume ls

# 查看卷详情
docker volume inspect nanoclaw-data
```

#### 4. 网络 (Network)

Docker 网络允许容器之间进行通信：

```bash
# 创建网络
docker network create nanoclaw-network

# 列出网络
docker network ls
```

### Docker 架构

```
┌─────────────────────────────────────────────┐
│              Docker Host                     │
│  ┌─────────────┐  ┌─────────────┐          │
│  │ nanoclaw-   │  │ nanoclaw-   │          │
│  │ api         │  │ agui        │          │
│  │ Container   │  │ Container   │          │
│  └──────┬──────┘  └──────┬──────┘          │
│         │                │                  │
│  ┌──────┴────────────────┴──────┐          │
│  │     Docker Network           │          │
│  │     (nanoclaw-network)       │          │
│  └──────────────────────────────┘          │
│                │                            │
│  ┌─────────────┴─────────────┐             │
│  │   Shared Volumes          │             │
│  │   - nanoclaw-data         │             │
│  └────────────────────────────┘             │
└─────────────────────────────────────────────┘
```

## 构建 Docker 镜像

### 方式一：使用项目提供的 Dockerfile

NanoClaw 项目已经提供了标准的 Dockerfile，可以直接使用：

#### 1. 克隆项目

```bash
git clone https://github.com/your-org/NanoClaw.git
cd NanoClaw
```

#### 2. 构建镜像

```bash
# 构建所有镜像
docker build -t nanoclaw:latest .

# 或者使用 Makefile
make build
```

### 方式二：自定义 Dockerfile

如果需要自定义镜像，可以创建自己的 Dockerfile：

#### 1. 创建 Dockerfile

```dockerfile
# 使用官方 Python 基础镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 设置国内 pip 镜像
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/ \
    && pip config set global.trusted-host mirrors.aliyun.com

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建非 root 用户
RUN useradd -m -u 1000 nanoclaw && \
    chown -R nanoclaw:nanoclaw /app

# 切换到非 root 用户
USER nanoclaw

# 暴露端口
EXPOSE 8000 8888

# 启动命令
CMD ["python", "-m", "nanoclaw.api"]
```

#### 2. 构建镜像

```bash
# 构建镜像
docker build -t nanoclaw:custom .

# 查看镜像
docker images nanoclaw
```

#### 3. 优化镜像大小

```dockerfile
# 多阶段构建示例
FROM python:3.10-slim AS builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# 运行阶段
FROM python:3.10-slim

WORKDIR /app

# 复制依赖
COPY --from=builder /root/.local /root/.local

# 复制应用代码
COPY . .

# 创建用户
RUN useradd -m -u 1000 nanoclaw && \
    chown -R nanoclaw:nanoclaw /app

USER nanoclaw

EXPOSE 8000 8888

CMD ["python", "-m", "nanoclaw.api"]
```

### 环境变量配置

在构建镜像时，可以传递环境变量：

```bash
# 构建时传递环境变量
docker build \
  --build-arg OPENAI_API_KEY=your-api-key \
  --build-arg OPENAI_MODEL=gpt-4o-mini \
  -t nanoclaw:latest .
```

## Docker Compose 本地开发部署

### 快速开始

#### 1. 准备环境

确保已安装以下软件：

- Docker 20.10+
- Docker Compose 2.0+

```bash
# 检查 Docker 版本
docker --version

# 检查 Docker Compose 版本
docker compose version
```

#### 2. 创建项目目录

```bash
mkdir -p nanoclaw-deploy
cd nanoclaw-deploy
```

#### 3. 创建 docker-compose.yaml

创建 `docker-compose.yaml` 文件：

```yaml
version: '3.8'

services:
  # API 服务
  nanoclaw-api:
    build:
      context: ..
      dockerfile: Dockerfile
    command: python -m nanoclaw.api
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
      - NANOCLAW_DEBUG=true
      - NANOCLAW_LOG_LEVEL=DEBUG
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
    volumes:
      - ../nanoclaw:/app/nanoclaw
      - ./data:/app/data
    depends_on:
      nanoclaw-sandbox:
        condition: service_started
      nanoclaw-memory:
        condition: service_started
    networks:
      - nanoclaw-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    restart: unless-stopped

  # AG-UI 服务
  nanoclaw-agui:
    build:
      context: ..
      dockerfile: Dockerfile
    command: python -m nanoclaw.agui.server
    ports:
      - "8888:8888"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
      - NANOCLAW_DEBUG=true
    volumes:
      - ../nanoclaw:/app/nanoclaw
    depends_on:
      nanoclaw-api:
        condition: service_healthy
    networks:
      - nanoclaw-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8888/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  # 沙箱服务
  nanoclaw-sandbox:
    build:
      context: ..
      dockerfile: Dockerfile
    command: python -m nanoclaw.sandbox
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - ./sandbox-data:/app/sandbox-data
    environment:
      - DOCKER_HOST=unix:///var/run/docker.sock
      - SANDBOX_MEMORY_LIMIT=512m
      - SANDBOX_CPU_LIMIT=0.5
    networks:
      - nanoclaw-network
    privileged: false
    restart: unless-stopped

  # 记忆存储服务 (Chroma)
  nanoclaw-memory:
    image: chromadb/chroma:latest
    ports:
      - "8001:8000"
    volumes:
      - ./chroma-data:/chroma/chroma
    environment:
      - IS_PERSISTENT=TRUE
      - ANONYMIZED_TELEMETRY=FALSE
    networks:
      - nanoclaw-network
    restart: unless-stopped

  # OpenTelemetry 收集器
  otel-collector:
    image: otel/opentelemetry-collector-contrib:latest
    command: ["--config=/etc/otel-collector-config.yaml"]
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
    ports:
      - "4317:4317"
      - "4318:4318"
      - "8888:8888"
      - "8889:8889"
    networks:
      - nanoclaw-network
    restart: unless-stopped

  # Redis 缓存 (可选)
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - ./redis-data:/data
    command: redis-server --appendonly yes
    networks:
      - nanoclaw-network
    restart: unless-stopped

# 数据卷
volumes:
  nanoclaw-data:
  chroma-data:
  sandbox-data:
  redis-data:

# 网络
networks:
  nanoclaw-network:
    driver: bridge
```

#### 4. 创建环境变量文件

创建 `.env` 文件：

```bash
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# NanoClaw 配置
NANOCLAW_DEBUG=true
NANOCLAW_LOG_LEVEL=DEBUG

# OpenTelemetry 配置
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```

#### 5. 创建 OpenTelemetry 配置文件

创建 `otel-collector-config.yaml` 文件：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  batch:
    timeout: 10s
    send_batch_size: 1000
  
  memory_limiter:
    check_interval: 1s
    limit_mib: 512

  # 添加 attributes 处理器
  attributes:
    actions:
      - key: service.name
        value: nanoclaw
        action: insert

exporters:
  # 日志导出
  logging:
    loglevel: debug
  
  # Prometheus 指标导出
  prometheus:
    endpoint: 0.0.0.0:8889
  
  # Jaeger 追踪导出 (可选)
  jaeger:
    endpoint: jaeger:14250
    tls:
      insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch, attributes]
      exporters: [logging, jaeger]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [logging, prometheus]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [logging]
```

#### 6. 启动服务

```bash
# 启动所有服务
docker compose up -d

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f

# 查看特定服务日志
docker compose logs -f nanoclaw-api
```

#### 7. 验证服务

```bash
# 验证 API 服务
curl http://localhost:8000/health

# 验证 AG-UI 服务
curl http://localhost:8888/health

# 验证 Chroma 服务
curl http://localhost:8001/api/v1/heartbeat
```

### 开发模式

对于开发模式，可以启用热重载：

```yaml
version: '3.8'

services:
  nanoclaw-api:
    build:
      context: ..
      dockerfile: Dockerfile
    command: python -m nanoclaw.api --reload
    volumes:
      - ../nanoclaw:/app/nanoclaw
    environment:
      - NANOCLAW_DEBUG=true
```

### 常用命令

```bash
# 启动服务
docker compose up -d

# 停止服务
docker compose down

# 停止并删除数据卷
docker compose down -v

# 重新构建镜像
docker compose build --no-cache

# 重新启动特定服务
docker compose restart nanoclaw-api

# 进入容器
docker compose exec nanoclaw-api bash

# 查看资源使用
docker stats

# 扩展服务
docker compose up -d --scale nanoclaw-api=3
```

## Docker Compose 生产环境部署

### 生产环境配置

#### 1. 创建生产环境 docker-compose.yaml

创建 `docker-compose.prod.yaml` 文件：

```yaml
version: '3.8'

services:
  # API 服务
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
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4o-mini}
      - NANOCLAW_ENVIRONMENT=production
      - NANOCLAW_LOG_LEVEL=INFO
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
      start_period: 40s
    restart: unless-stopped

  # AG-UI 服务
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

  # 沙箱服务
  nanoclaw-sandbox:
    image: nanoclaw:latest
    command: python -m nanoclaw.sandbox
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - sandbox-data:/app/sandbox-data
    environment:
      - DOCKER_HOST=unix:///var/run/docker.sock
      - SANDBOX_MEMORY_LIMIT=512m
      - SANDBOX_CPU_LIMIT=0.5
    networks:
      - nanoclaw-network
    privileged: false
    restart: unless-stopped

  # 记忆存储服务 (Chroma)
  nanoclaw-memory:
    image: chromadb/chroma:latest
    volumes:
      - chroma-data:/chroma/chroma
    environment:
      - IS_PERSISTENT=TRUE
      - ANONYMIZED_TELEMETRY=FALSE
    networks:
      - nanoclaw-network
    restart: unless-stopped

  # OpenTelemetry 收集器
  otel-collector:
    image: otel/opentelemetry-collector-contrib:latest
    command: ["--config=/etc/otel-collector-config.yaml"]
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
    networks:
      - nanoclaw-network
    restart: unless-stopped

  # Redis 缓存
  redis:
    image: redis:7-alpine
    volumes:
      - redis-data:/data
    command: redis-server --appendonly yes --requirepass ${REDIS_PASSWORD}
    networks:
      - nanoclaw-network
    restart: unless-stopped

volumes:
  nanoclaw-data:
  chroma-data:
  sandbox-data:
  redis-data:

networks:
  nanoclaw-network:
    driver: bridge
```

#### 2. 创建生产环境变量文件

创建 `.env.prod` 文件：

```bash
# OpenAI 配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini

# Redis 密码
REDIS_PASSWORD=your-strong-redis-password

# NanoClaw 配置
NANOCLAW_ENVIRONMENT=production
NANOCLAW_LOG_LEVEL=INFO

# OpenTelemetry 配置
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
```

#### 3. 部署命令

```bash
# 使用生产配置启动
docker compose -f docker-compose.prod.yaml --env-file .env.prod up -d

# 查看服务状态
docker compose -f docker-compose.prod.yaml ps

# 查看资源使用
docker stats $(docker ps -q)

# 滚动更新
docker compose -f docker-compose.prod.yaml up -d --build

# 停止服务
docker compose -f docker-compose.prod.yaml down
```

### 高可用配置

#### 1. 使用 Nginx 作为负载均衡器

创建 `nginx.conf` 文件：

```nginx
upstream nanoclaw_api {
    server nanoclaw-api:8000;
}

upstream nanoclaw_agui {
    server nanoclaw-agui:8888;
}

server {
    listen 80;
    server_name api.nanoclaw.example.com;

    location / {
        proxy_pass http://nanoclaw_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name nanoclaw.example.com;

    location / {
        proxy_pass http://nanoclaw_agui;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # SSE 支持
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        chunked_transfer_encoding off;
    }
}
```

#### 2. Docker Compose 与 Nginx

更新 `docker-compose.prod.yaml`：

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - nanoclaw-api
      - nanoclaw-agui
    networks:
      - nanoclaw-network
    restart: unless-stopped
```

## 服务发现和通信

### 容器间通信

在 Docker Compose 中，容器可以通过服务名称进行通信：

```bash
# 从 nanoclaw-api 访问 nanoclaw-memory
http://nanoclaw-memory:8000

# 从 nanoclaw-agui 访问 nanoclaw-api
http://nanoclaw-api:8000
```

### 环境变量引用

```yaml
services:
  nanoclaw-api:
    environment:
      - NANOCLAW_MEMORY_URL=http://nanoclaw-memory:8000
      - NANOCLAW_REDIS_URL=redis://redis:6379
```

## 数据持久化

### 命名卷

```yaml
volumes:
  nanoclaw-data:
    name: nanoclaw-prod-data

services:
  nanoclaw-api:
    volumes:
      - nanoclaw-data:/app/data
```

### 绑定挂载

```yaml
services:
  nanoclaw-api:
    volumes:
      - ./config:/app/config:ro
      - ./data:/app/data
```

## 健康检查和监控

### 健康检查配置

```yaml
services:
  nanoclaw-api:
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
```

### 监控端点

确保应用提供以下监控端点：

- `/health` - 健康检查
- `/ready` - 就绪检查
- `/metrics` - Prometheus 指标

## 网络配置

### 端口映射

| 服务 | 内部端口 | 外部端口 | 协议 |
|------|---------|---------|------|
| nanoclaw-api | 8000 | 8000 | HTTP |
| nanoclaw-agui | 8888 | 8888 | HTTP |
| nanoclaw-memory | 8000 | 8001 | HTTP |
| redis | 6379 | 6379 | TCP |
| otel-collector | 4317 | 4317 | gRPC |

### 网络隔离

```yaml
networks:
  nanoclaw-network:
    driver: bridge
    ipam:
      driver: default
      config:
        - subnet: 172.20.0.0/16
```

## 常见问题排查

### 1. 容器启动失败

```bash
# 查看容器日志
docker compose logs nanoclaw-api

# 查看容器详情
docker compose inspect nanoclaw-api

# 进入容器调试
docker compose exec nanoclaw-api sh
```

### 2. 服务无法通信

```bash
# 检查网络连通性
docker compose exec nanoclaw-api ping nanoclaw-memory

# 查看网络详情
docker network inspect nanoclaw nanoclaw-network
```

### 3. 性能问题

```bash
# 查看资源使用
docker stats

# 查看容器资源限制
docker inspect nanoclaw-api | grep -A 10 "Resources"
```

### 4. 数据丢失

```bash
# 检查卷是否正确挂载
docker volume inspect nanoclaw-deploy_nanoclaw-data

# 恢复数据
docker compose exec nanoclaw-api python -c "import restore; restore.run()"
```

### 5. 镜像构建失败

```bash
# 清理构建缓存
docker builder prune

# 重新构建
docker compose build --no-cache
```

## 最佳实践

1. **使用环境变量管理配置**：不要在镜像中硬编码配置
2. **实施健康检查**：确保所有服务都有健康检查
3. **日志管理**：使用结构化日志并集中收集
4. **资源限制**：为每个容器设置适当的资源限制
5. **安全更新**：定期更新基础镜像和依赖
6. **备份策略**：定期备份持久化数据
7. **监控告警**：设置关键指标的监控和告警

## 相关文档

- [部署文档](DEPLOYMENT.md) - 更详细的部署方案
- [设计文档](DESIGN.md) - 系统设计
- [功能文档](FEATURES.md) - 功能特性
