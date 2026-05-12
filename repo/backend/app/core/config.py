# -*- coding: utf-8 -*-
"""
应用配置模块
支持通过环境变量覆盖默认配置
"""
import os

# JWT密钥
SECRET_KEY = os.environ.get("SECRET_KEY", "supplier-management-secret-key-2024")

# JWT加密算法
ALGORITHM = "HS256"

# 访问令牌过期时间（分钟），默认8小时
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

# 数据库目录
DB_DIR = os.environ.get("DB_DIR", "./db")
os.makedirs(DB_DIR, exist_ok=True)

# 数据库连接地址
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(DB_DIR, 'supplier.db')}")

# 文件上传目录
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "./uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
