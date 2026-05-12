# -*- coding: utf-8 -*-
"""
数据库初始化脚本
在容器启动时执行，创建表结构和初始数据
"""
import sys
import os

# 确保后端目录在路径中
sys.path.insert(0, "/app/backend")

from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, SupplierCategory, SystemSetting


def init_database():
    """初始化数据库"""
    print("[数据库] 开始初始化...")

    # 创建所有表
    Base.metadata.create_all(bind=engine)
    print("[数据库] 表结构创建完成")

    db = SessionLocal()
    try:
        # 初始化默认管理员
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                hashed_password=get_password_hash("admin123"),
                real_name="系统管理员",
                role="admin",
                is_active=True
            )
            db.add(admin)
            print("[数据库] 默认管理员已创建: admin/admin123")

        # 初始化默认采购主管
        supervisor = db.query(User).filter(User.username == "supervisor01").first()
        if not supervisor:
            supervisor = User(
                username="supervisor01",
                hashed_password=get_password_hash("sup123"),
                real_name="采购主管",
                role="supervisor",
                is_active=True
            )
            db.add(supervisor)
            print("[数据库] 默认采购主管已创建: supervisor01/sup123")

        # 初始化默认采购员
        buyer = db.query(User).filter(User.username == "buyer01").first()
        if not buyer:
            buyer = User(
                username="buyer01",
                hashed_password=get_password_hash("buyer123"),
                real_name="采购员",
                role="buyer",
                is_active=True
            )
            db.add(buyer)
            print("[数据库] 默认采购员已创建: buyer01/buyer123")

        # 初始化默认供应商分类
        categories = [
            {"name": "物料供应商", "description": "提供生产物料和原材料的供应商", "sort_order": 1},
            {"name": "服务供应商", "description": "提供各类服务的供应商", "sort_order": 2},
            {"name": "设备供应商", "description": "提供生产设备的供应商", "sort_order": 3},
            {"name": "外协供应商", "description": "提供外协加工服务的供应商", "sort_order": 4},
            {"name": "包装供应商", "description": "提供包装材料的供应商", "sort_order": 5},
            {"name": "物流供应商", "description": "提供物流运输服务的供应商", "sort_order": 6},
        ]
        for cat_data in categories:
            existing = db.query(SupplierCategory).filter(
                SupplierCategory.name == cat_data["name"]
            ).first()
            if not existing:
                category = SupplierCategory(**cat_data)
                db.add(category)

        # 初始化系统默认设置
        default_settings = [
            {"key": "system_name", "value": "供应商资源管理系统", "description": "系统名称"},
            {"key": "evaluation_threshold", "value": "5.0", "description": "低评分预警阈值"},
            {"key": "inactive_days", "value": "90", "description": "长期未合作预警天数"},
            {"key": "backup_auto", "value": "false", "description": "是否自动备份"},
        ]
        for setting_data in default_settings:
            existing = db.query(SystemSetting).filter(
                SystemSetting.key == setting_data["key"]
            ).first()
            if not existing:
                setting = SystemSetting(**setting_data)
                db.add(setting)

        db.commit()
        print("[数据库] 初始数据创建完成")

    except Exception as e:
        print(f"[数据库] 初始化失败: {str(e)}")
        db.rollback()
    finally:
        db.close()

    print("[数据库] 初始化完成")


if __name__ == "__main__":
    init_database()
