# -*- coding: utf-8 -*-
"""
供应商预警路由模块
处理供应商预警信息和操作流水台账
"""
import io
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    User, Supplier, CooperationEvaluation, CooperationLedger, OperationLog
)

router = APIRouter(prefix="/warnings", tags=["供应商预警"])


@router.get("/", summary="获取预警列表")
def get_warnings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取供应商预警列表
    - 低评分预警：最近评估总评分低于5分
    - 长期未合作预警：超过90天没有台账记录的活跃供应商
    """
    warnings = []

    # 1. 低评分预警：获取每个供应商最新评估
    from sqlalchemy import distinct
    subquery = (
        db.query(
            CooperationEvaluation.supplier_id,
            func.max(CooperationEvaluation.created_at).label("latest_eval")
        )
        .group_by(CooperationEvaluation.supplier_id)
        .subquery()
    )

    latest_evals = (
        db.query(CooperationEvaluation)
        .join(
            subquery,
            (CooperationEvaluation.supplier_id == subquery.c.supplier_id) &
            (CooperationEvaluation.created_at == subquery.c.latest_eval)
        )
        .all()
    )

    for eval_item in latest_evals:
        if eval_item.total_score < 5.0:
            supplier = db.query(Supplier).filter(Supplier.id == eval_item.supplier_id).first()
            if supplier:
                warnings.append({
                    "type": "low_score",
                    "supplier_id": supplier.id,
                    "supplier_name": supplier.name,
                    "message": f"供应商 {supplier.name} 最近评估评分较低: {eval_item.total_score}分",
                    "score": eval_item.total_score,
                    "evaluation_month": eval_item.evaluation_month,
                    "level": "high"
                })

    # 2. 长期未合作预警：活跃供应商超过90天没有台账记录
    active_suppliers = db.query(Supplier).filter(
        Supplier.cooperation_status == "active"
    ).all()

    ninety_days_ago = datetime.now() - timedelta(days=90)

    for supplier in active_suppliers:
        latest_ledger = (
            db.query(CooperationLedger)
            .filter(CooperationLedger.supplier_id == supplier.id)
            .order_by(CooperationLedger.created_at.desc())
            .first()
        )

        if not latest_ledger or latest_ledger.created_at < ninety_days_ago:
            last_date = latest_ledger.created_at.strftime("%Y-%m-%d") if latest_ledger else "无记录"
            warnings.append({
                "type": "no_cooperation",
                "supplier_id": supplier.id,
                "supplier_name": supplier.name,
                "message": f"供应商 {supplier.name} 超过90天无合作记录，最后记录日期: {last_date}",
                "last_record_date": last_date,
                "level": "medium"
            })

    # 3. 黑名单预警
    blacklisted = db.query(Supplier).filter(
        Supplier.cooperation_status == "blacklisted"
    ).all()

    for supplier in blacklisted:
        warnings.append({
            "type": "blacklisted",
            "supplier_id": supplier.id,
            "supplier_name": supplier.name,
            "message": f"供应商 {supplier.name} 已被列入黑名单",
            "level": "high"
        })

    # 按预警级别排序
    level_order = {"high": 0, "medium": 1, "low": 2}
    warnings.sort(key=lambda x: level_order.get(x.get("level"), 3))

    return {
        "total": len(warnings),
        "items": warnings
    }


@router.get("/ledger", summary="获取操作流水台账")
def get_operation_ledger(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    supplier_id: int = Query(None, description="供应商ID筛选"),
    event_type: str = Query(None, description="事件类型筛选"),
    start_date: str = Query(None, description="开始日期(YYYY-MM-DD)"),
    end_date: str = Query(None, description="结束日期(YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取操作流水台账，支持筛选和分页
    """
    query = db.query(CooperationLedger)

    # 供应商筛选
    if supplier_id:
        query = query.filter(CooperationLedger.supplier_id == supplier_id)

    # 事件类型筛选
    if event_type:
        query = query.filter(CooperationLedger.event_type == event_type)

    # 日期范围筛选
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(CooperationLedger.created_at >= start_dt)
        except ValueError:
            pass

    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(CooperationLedger.created_at < end_dt)
        except ValueError:
            pass

    # 按创建时间倒序
    query = query.order_by(CooperationLedger.created_at.desc())

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    # 事件类型映射
    event_type_map = {
        "application": "合作申请",
        "approval": "审批通过",
        "termination": "合作终止",
        "renewal": "续约",
        "evaluation": "评估",
        "blacklist": "黑名单"
    }

    # 补充关联信息
    result = []
    for item in items:
        supplier = db.query(Supplier).filter(Supplier.id == item.supplier_id).first()
        operator = db.query(User).filter(User.id == item.operator_id).first()
        result.append({
            "id": item.id,
            "supplier_id": item.supplier_id,
            "event_type": item.event_type,
            "event_type_name": event_type_map.get(item.event_type, item.event_type),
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


@router.get("/ledger/export", summary="导出流水台账Excel")
def export_operation_ledger(
    supplier_id: int = Query(None, description="供应商ID筛选"),
    event_type: str = Query(None, description="事件类型筛选"),
    start_date: str = Query(None, description="开始日期"),
    end_date: str = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出操作流水台账为Excel文件
    """
    from openpyxl import Workbook

    query = db.query(CooperationLedger)

    if supplier_id:
        query = query.filter(CooperationLedger.supplier_id == supplier_id)
    if event_type:
        query = query.filter(CooperationLedger.event_type == event_type)
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(CooperationLedger.created_at >= start_dt)
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(CooperationLedger.created_at < end_dt)
        except ValueError:
            pass

    query = query.order_by(CooperationLedger.created_at.desc())
    items = query.all()

    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "操作流水台账"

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

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=operation_ledger_{datetime.now().strftime('%Y%m%d')}.xlsx"}
    )
