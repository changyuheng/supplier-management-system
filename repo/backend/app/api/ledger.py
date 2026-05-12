# -*- coding: utf-8 -*-
"""
合作台账路由模块
处理续约、终止、黑名单操作和台账导出
"""
import io
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, role_required_any
from app.models.models import (
    User, Supplier, CooperationLedger, OperationLog
)
from app.schemas.schemas import LedgerOperation

router = APIRouter(prefix="/ledger", tags=["合作台账"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


@router.get("/", summary="获取台账列表")
def get_ledger(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    supplier_id: int = Query(None, description="供应商ID筛选"),
    event_type: str = Query(None, description="事件类型筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取合作台账列表，支持筛选
    """
    query = db.query(CooperationLedger)

    # 供应商筛选
    if supplier_id:
        query = query.filter(CooperationLedger.supplier_id == supplier_id)

    # 事件类型筛选
    if event_type:
        query = query.filter(CooperationLedger.event_type == event_type)

    # 按创建时间倒序
    query = query.order_by(CooperationLedger.created_at.desc())

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    # 补充供应商名称和操作人姓名
    result = []
    for item in items:
        supplier = db.query(Supplier).filter(Supplier.id == item.supplier_id).first()
        operator = db.query(User).filter(User.id == item.operator_id).first()
        result.append({
            "id": item.id,
            "supplier_id": item.supplier_id,
            "event_type": item.event_type,
            "description": item.description,
            "operator_id": item.operator_id,
            "created_at": item.created_at,
            "supplier_name": supplier.name if supplier else None,
            "operator_name": operator.real_name if operator else None
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": result
    }


@router.post("/renew", summary="续约登记")
def renew_cooperation(
    request: Request,
    data: LedgerOperation,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    续约登记（主管/管理员）
    """
    supplier = db.query(Supplier).filter(Supplier.id == data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 更新供应商状态为活跃
    supplier.cooperation_status = "active"

    # 记录台账
    description = data.description or f"{current_user.real_name} 办理了续约登记"
    ledger = CooperationLedger(
        supplier_id=data.supplier_id,
        event_type="renewal",
        description=description,
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "续约登记", "合作台账",
        f"供应商ID: {data.supplier_id} 续约登记",
        client_ip
    )

    return {"message": "续约登记成功"}


@router.post("/terminate", summary="合作终止")
def terminate_cooperation(
    request: Request,
    data: LedgerOperation,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    合作终止（主管/管理员）
    """
    supplier = db.query(Supplier).filter(Supplier.id == data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 更新供应商状态为不活跃
    supplier.cooperation_status = "inactive"

    # 记录台账
    description = data.description or f"{current_user.real_name} 办理了合作终止"
    ledger = CooperationLedger(
        supplier_id=data.supplier_id,
        event_type="termination",
        description=description,
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "合作终止", "合作台账",
        f"供应商ID: {data.supplier_id} 合作终止",
        client_ip
    )

    return {"message": "合作终止登记成功"}


@router.post("/blacklist", summary="黑名单录入")
def blacklist_supplier(
    request: Request,
    data: LedgerOperation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    黑名单录入（仅管理员）
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可录入黑名单"
        )

    supplier = db.query(Supplier).filter(Supplier.id == data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 更新供应商状态为黑名单
    supplier.cooperation_status = "blacklisted"

    # 记录台账
    description = data.description or f"{current_user.real_name} 将供应商录入黑名单"
    ledger = CooperationLedger(
        supplier_id=data.supplier_id,
        event_type="blacklist",
        description=description,
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "黑名单录入", "合作台账",
        f"供应商ID: {data.supplier_id} 录入黑名单",
        client_ip
    )

    return {"message": "黑名单录入成功"}


@router.get("/export", summary="导出台账Excel")
def export_ledger(
    supplier_id: int = Query(None, description="供应商ID筛选"),
    event_type: str = Query(None, description="事件类型筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出合作台账为Excel文件
    """
    from openpyxl import Workbook

    query = db.query(CooperationLedger)

    if supplier_id:
        query = query.filter(CooperationLedger.supplier_id == supplier_id)
    if event_type:
        query = query.filter(CooperationLedger.event_type == event_type)

    query = query.order_by(CooperationLedger.created_at.desc())
    items = query.all()

    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "合作台账"

    # 表头
    headers = ["ID", "供应商名称", "事件类型", "事件描述", "操作人", "操作时间"]
    ws.append(headers)

    # 事件类型映射
    event_type_map = {
        "application": "合作申请",
        "approval": "审批通过",
        "termination": "合作终止",
        "renewal": "续约",
        "evaluation": "评估",
        "blacklist": "黑名单"
    }

    # 填充数据
    for item in items:
        supplier = db.query(Supplier).filter(Supplier.id == item.supplier_id).first()
        operator = db.query(User).filter(User.id == item.operator_id).first()
        ws.append([
            item.id,
            supplier.name if supplier else "未知",
            event_type_map.get(item.event_type, item.event_type),
            item.description,
            operator.real_name if operator else "未知",
            item.created_at.strftime("%Y-%m-%d %H:%M:%S") if item.created_at else ""
        ])

    # 保存到内存
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    # 返回Excel文件
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=ledger_export_{datetime.now().strftime('%Y%m%d')}.xlsx"}
    )
