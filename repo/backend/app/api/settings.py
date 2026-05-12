# -*- coding: utf-8 -*-
"""
系统设置路由模块
处理系统设置、数据库备份和操作日志查询
"""
import io
import sqlite3
import os
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import DATABASE_URL
from app.core.database import get_db, engine
from app.core.security import get_current_user
from app.models.models import User, SystemSetting, OperationLog
from app.schemas.schemas import SystemSettingUpdate

router = APIRouter(prefix="/settings", tags=["系统设置"])


@router.get("/", summary="获取所有设置")
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取所有系统设置
    """
    settings = db.query(SystemSetting).all()
    return {
        "items": [
            {
                "id": s.id,
                "key": s.key,
                "value": s.value,
                "description": s.description,
                "updated_at": s.updated_at
            }
            for s in settings
        ]
    }


@router.put("/", summary="更新设置")
def update_settings(
    request: Request,
    setting_data: SystemSettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新系统设置（仅管理员）
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可修改设置"
        )

    # 查找或创建设置项
    setting = db.query(SystemSetting).filter(
        SystemSetting.key == setting_data.key
    ).first()

    if setting:
        setting.value = setting_data.value
        setting.updated_at = datetime.now()
    else:
        setting = SystemSetting(
            key=setting_data.key,
            value=setting_data.value,
            description=""
        )
        db.add(setting)

    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log = OperationLog(
        user_id=current_user.id, username=current_user.username,
        action="更新设置", module="系统设置",
        detail=f"更新设置: {setting_data.key} = {setting_data.value}",
        ip_address=client_ip
    )
    db.add(log)
    db.commit()

    return {"message": "设置更新成功"}


@router.get("/backup", summary="导出数据库备份")
def backup_database(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出SQLite数据库备份（仅管理员）
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可备份数据库"
        )

    # 获取数据库文件路径
    db_path = DATABASE_URL.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="数据库文件不存在"
        )

    # 使用SQLite的备份API
    backup_filename = f"supplier_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    backup_path = os.path.join("./uploads", backup_filename)

    try:
        # 连接源数据库和目标数据库
        source_conn = sqlite3.connect(db_path)
        dest_conn = sqlite3.connect(backup_path)
        source_conn.backup(dest_conn)
        dest_conn.close()
        source_conn.close()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"数据库备份失败: {str(e)}"
        )

    # 读取备份文件到内存
    with open(backup_path, "rb") as f:
        backup_data = f.read()

    # 清理临时文件
    os.remove(backup_path)

    # 记录操作日志
    log = OperationLog(
        user_id=current_user.id, username=current_user.username,
        action="数据库备份", module="系统设置",
        detail=f"导出数据库备份: {backup_filename}"
    )
    db.add(log)
    db.commit()

    # 返回备份文件
    return StreamingResponse(
        io.BytesIO(backup_data),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={backup_filename}"}
    )


@router.get("/logs", summary="获取操作日志")
def get_operation_logs(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    module: str = Query(None, description="模块筛选"),
    action: str = Query(None, description="操作类型筛选"),
    username: str = Query(None, description="用户名筛选"),
    start_date: str = Query(None, description="开始日期(YYYY-MM-DD)"),
    end_date: str = Query(None, description="结束日期(YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取操作日志列表（仅管理员，支持分页和筛选）
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可查看操作日志"
        )

    query = db.query(OperationLog)

    # 模块筛选
    if module:
        query = query.filter(OperationLog.module == module)

    # 操作类型筛选
    if action:
        query = query.filter(OperationLog.action == action)

    # 用户名筛选
    if username:
        query = query.filter(OperationLog.username == username)

    # 日期范围筛选
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(OperationLog.created_at >= start_dt)
        except ValueError:
            pass

    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(OperationLog.created_at < end_dt)
        except ValueError:
            pass

    # 按创建时间倒序
    query = query.order_by(OperationLog.created_at.desc())

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": log.id,
                "user_id": log.user_id,
                "username": log.username,
                "action": log.action,
                "module": log.module,
                "detail": log.detail,
                "ip_address": log.ip_address,
                "created_at": log.created_at
            }
            for log in items
        ]
    }
