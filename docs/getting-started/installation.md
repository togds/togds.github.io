# 安装部署

## 环境要求

在开始安装之前，请确保您的环境满足以下要求：

### 硬件要求

| 资源 | 最低配置 | 推荐配置 |
|------|----------|----------|
| CPU | 4 核 | 8 核+ |
| 内存 | 8 GB | 16 GB+ |
| 磁盘 | 100 GB | 500 GB+ |

### 软件要求

- Docker 20.10+
- Docker Compose v2.0+
- Git 2.20+

## 安装步骤

### 1. 克隆项目

```bash
git clone https://github.com/your-github-username/aiopsdoc.git
cd aiopsdoc
```

### 2. 启动服务

```bash
docker compose up -d
```

### 3. 验证安装

打开浏览器访问 `http://localhost:8080`，确认服务正常启动。

## 后续步骤

安装完成后，您可以前往 [功能模块](../modules/index.md) 了解平台的各项功能。
