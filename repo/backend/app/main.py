# -*- coding: utf-8 -*-
"""
FastAPI主应用模块
供应商资源管理系统 - 后端入口
"""
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.core.config import UPLOAD_DIR
from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.models.models import (
    User, SupplierCategory, OperationLog
)
from app.api import auth, categories, suppliers, applications
from app.api import evaluations, ledger, warnings, stats, settings


# 创建所有数据库表
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化数据"""
    db = SessionLocal()
    try:
        # 初始化默认管理员用户
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                hashed_password=get_password_hash("admin123"),
                real_name="系统管理员",
                role="admin",
                is_active=True
            )
            db.add(admin_user)
            db.commit()
            print("[初始化] 默认管理员用户已创建: admin / admin123")

        # 初始化默认分类数据
        default_categories = [
            {"name": "原材料供应商", "description": "提供生产原材料的供应商", "sort_order": 1},
            {"name": "设备供应商", "description": "提供生产设备的供应商", "sort_order": 2},
            {"name": "服务供应商", "description": "提供各类服务的供应商", "sort_order": 3},
            {"name": "包装供应商", "description": "提供包装材料的供应商", "sort_order": 4},
            {"name": "物流供应商", "description": "提供物流运输服务的供应商", "sort_order": 5},
            {"name": "IT供应商", "description": "提供信息技术服务的供应商", "sort_order": 6},
        ]
        for cat_data in default_categories:
            existing = db.query(SupplierCategory).filter(
                SupplierCategory.name == cat_data["name"]
            ).first()
            if not existing:
                category = SupplierCategory(**cat_data)
                db.add(category)

        db.commit()
        print("[初始化] 默认分类数据已创建")

    except Exception as e:
        print(f"[初始化] 数据初始化失败: {str(e)}")
        db.rollback()
    finally:
        db.close()

    yield  # 应用运行中


# 创建FastAPI应用实例
app = FastAPI(
    title="供应商资源管理系统",
    description="供应商资源管理系统后端API，提供供应商档案管理、合作申请审批、评估、台账等功能",
    version="1.0.0",
    lifespan=lifespan
)


# CORS中间件 - 允许所有源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 操作日志中间件
@app.middleware("http")
async def operation_log_middleware(request: Request, call_next):
    """
    HTTP请求中间件
    记录所有写操作（POST/PUT/DELETE）的访问日志
    """
    response = await call_next(request)

    # 仅记录写操作
    if request.method in ["POST", "PUT", "DELETE"]:
        try:
            db = SessionLocal()
            try:
                log = OperationLog(
                    action=f"{request.method}请求",
                    module="系统",
                    detail=f"{request.method} {request.url.path}",
                    ip_address=request.client.host if request.client else ""
                )
                db.add(log)
                db.commit()
            except Exception:
                db.rollback()
            finally:
                db.close()
        except Exception:
            pass

    return response


# 挂载静态文件服务（上传文件目录）
import os
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


# 注册路由 - 带/api前缀
app.include_router(auth.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(suppliers.router, prefix="/api")
app.include_router(applications.router, prefix="/api")
app.include_router(evaluations.router, prefix="/api")
app.include_router(ledger.router, prefix="/api")
app.include_router(warnings.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(settings.router, prefix="/api")


@app.get("/", tags=["根路径"])
def root():
    """系统根路径，返回系统信息"""
    return {
        "system": "供应商资源管理系统",
        "version": "1.0.0",
        "docs": "/docs",
        "api": "/api"
    }


@app.get("/api/health", tags=["健康检查"])
def health_check():
    """健康检查接口"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}
