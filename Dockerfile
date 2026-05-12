# ============================================
# 供应商资源管理系统 - Dockerfile
# Vue3 + Element Plus + Python + FastAPI + SQLite
# ============================================

# ---- 阶段1: 前端构建 ----
FROM docker.1ms.run/library/node:18-alpine AS frontend-build

WORKDIR /app/frontend

COPY repo/frontend/package.json repo/frontend/package-lock.json* ./

# 使用淘宝镜像安装依赖
RUN npm config set registry https://registry.npmmirror.com && npm install

COPY repo/frontend/ ./

RUN npm run build


# ---- 阶段2: 后端依赖安装 ----
FROM docker.1ms.run/library/python:3.11-slim AS backend-build

WORKDIR /app

# 使用清华镜像源
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

COPY repo/backend/requirements.txt /app/backend/

RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY repo/backend/ /app/backend/


# ---- 阶段3: 最终运行镜像 ----
FROM docker.1ms.run/library/python:3.11-slim

# 安装Nginx（使用清华镜像源）
RUN echo 'deb http://mirrors.tuna.tsinghua.edu.cn/debian/ bookworm main contrib non-free' > /etc/apt/sources.list && \
    echo 'deb http://mirrors.tuna.tsinghua.edu.cn/debian-security/ bookworm-security main contrib non-free' >> /etc/apt/sources.list && \
    apt-get update && apt-get install -y --no-install-recommends nginx && rm -rf /var/lib/apt/lists/*

# 创建工作目录
WORKDIR /app

# 从构建阶段复制后端代码和依赖
COPY --from=backend-build /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=backend-build /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY --from=backend-build /app/backend /app/backend

# 从构建阶段复制前端构建产物
COPY --from=frontend-build /app/frontend/dist /app/frontend/dist

# 复制数据库初始化脚本
COPY repo/db/ /app/db/

# 复制Nginx配置
COPY repo/nginx.conf /etc/nginx/nginx.conf

# 复制启动脚本
COPY repo/start.sh /app/start.sh
RUN chmod +x /app/start.sh

# 创建必要目录
RUN mkdir -p /app/db /app/backend/uploads

# 设置环境变量
ENV DB_DIR=/app/db
ENV UPLOAD_DIR=/app/backend/uploads
ENV DATABASE_URL=sqlite:////app/db/supplier.db
ENV PYTHONPATH=/app/backend
ENV PYTHONUNBUFFERED=1

# 暴露端口
EXPOSE 80

# 启动
CMD ["python", "/app/start.sh"]
