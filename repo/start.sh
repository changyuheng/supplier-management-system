# -*- coding: utf-8 -*-
"""
容器启动脚本
初始化数据库并启动后端和Nginx服务
"""
import os
import sys
import subprocess

# 确保目录存在
os.makedirs("/app/db", exist_ok=True)
os.makedirs("/app/backend/uploads", exist_ok=True)

# 初始化数据库
print("=== 初始化数据库 ===")
sys.path.insert(0, "/app/backend")
from app.core.database import engine, Base, SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, SupplierCategory, SystemSetting

Base.metadata.create_all(bind=engine)
print("表结构创建完成")

db = SessionLocal()
try:
    # 默认管理员
    if not db.query(User).filter(User.username == "admin").first():
        db.add(User(username="admin", hashed_password=get_password_hash("admin123"), real_name="系统管理员", role="admin", is_active=True))
        print("创建管理员: admin/admin123")

    # 默认采购主管
    if not db.query(User).filter(User.username == "supervisor01").first():
        db.add(User(username="supervisor01", hashed_password=get_password_hash("sup123"), real_name="采购主管", role="supervisor", is_active=True))
        print("创建采购主管: supervisor01/sup123")

    # 默认采购员
    if not db.query(User).filter(User.username == "buyer01").first():
        db.add(User(username="buyer01", hashed_password=get_password_hash("buyer123"), real_name="采购员", role="buyer", is_active=True))
        print("创建采购员: buyer01/buyer123")

    # 默认分类
    categories = [
        {"name": "物料供应商", "description": "提供生产物料和原材料的供应商", "sort_order": 1},
        {"name": "服务供应商", "description": "提供各类服务的供应商", "sort_order": 2},
        {"name": "设备供应商", "description": "提供生产设备的供应商", "sort_order": 3},
        {"name": "外协供应商", "description": "提供外协加工服务的供应商", "sort_order": 4},
        {"name": "包装供应商", "description": "提供包装材料的供应商", "sort_order": 5},
        {"name": "物流供应商", "description": "提供物流运输服务的供应商", "sort_order": 6},
    ]
    for c in categories:
        if not db.query(SupplierCategory).filter(SupplierCategory.name == c["name"]).first():
            db.add(SupplierCategory(**c))
    print("默认分类创建完成")

    # 默认设置
    settings = [
        {"key": "system_name", "value": "供应商资源管理系统", "description": "系统名称"},
        {"key": "evaluation_threshold", "value": "5.0", "description": "低评分预警阈值"},
        {"key": "inactive_days", "value": "90", "description": "长期未合作预警天数"},
    ]
    for s in settings:
        if not db.query(SystemSetting).filter(SystemSetting.key == s["key"]).first():
            db.add(SystemSetting(**s))
    print("默认设置创建完成")

    db.commit()
except Exception as e:
    print(f"初始化失败: {e}")
    db.rollback()
finally:
    db.close()

print("=== 数据库初始化完成 ===")

# 启动后端服务
print("=== 启动后端服务 ===")
os.chdir("/app/backend")
subprocess.Popen([
    sys.executable, "-m", "uvicorn", "app.main:app",
    "--host", "0.0.0.0", "--port", "8000"
])

# 启动Nginx
print("=== 启动Nginx ===")
os.system("nginx -g 'daemon off;'")
