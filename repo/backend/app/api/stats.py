# -*- coding: utf-8 -*-
"""
数据统计路由模块
处理供应商数据的各种统计分析
"""
import io
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    User, Supplier, SupplierCategory, CooperationApplication,
    CooperationEvaluation, CooperationLedger
)

router = APIRouter(prefix="/stats", tags=["数据统计"])


@router.get("/overview", summary="总览统计")
def get_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    总览统计：供应商总数、各状态数量、本月新增等
    """
    # 供应商总数
    total_suppliers = db.query(func.count(Supplier.id)).scalar() or 0

    # 各状态供应商数量
    active_suppliers = db.query(func.count(Supplier.id)).filter(
        Supplier.cooperation_status == "active"
    ).scalar() or 0

    inactive_suppliers = db.query(func.count(Supplier.id)).filter(
        Supplier.cooperation_status == "inactive"
    ).scalar() or 0

    blacklisted_suppliers = db.query(func.count(Supplier.id)).filter(
        Supplier.cooperation_status == "blacklisted"
    ).scalar() or 0

    pending_suppliers = db.query(func.count(Supplier.id)).filter(
        Supplier.cooperation_status == "pending"
    ).scalar() or 0

    # 本月新增供应商
    month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_new_suppliers = db.query(func.count(Supplier.id)).filter(
        Supplier.created_at >= month_start
    ).scalar() or 0

    # 合作申请统计
    total_applications = db.query(func.count(CooperationApplication.id)).scalar() or 0
    pending_applications = db.query(func.count(CooperationApplication.id)).filter(
        CooperationApplication.status == "pending"
    ).scalar() or 0

    # 评估统计
    total_evaluations = db.query(func.count(CooperationEvaluation.id)).scalar() or 0
    avg_score = db.query(func.avg(CooperationEvaluation.total_score)).scalar()

    return {
        "total_suppliers": total_suppliers,
        "active_suppliers": active_suppliers,
        "inactive_suppliers": inactive_suppliers,
        "blacklisted_suppliers": blacklisted_suppliers,
        "pending_suppliers": pending_suppliers,
        "month_new_suppliers": month_new_suppliers,
        "total_applications": total_applications,
        "pending_applications": pending_applications,
        "total_evaluations": total_evaluations,
        "avg_score": round(float(avg_score), 2) if avg_score else None
    }


@router.get("/by-category", summary="按品类统计")
def get_stats_by_category(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    按供应商品类统计数量
    """
    results = (
        db.query(
            SupplierCategory.name,
            func.count(Supplier.id).label("count")
        )
        .outerjoin(Supplier, SupplierCategory.id == Supplier.category_id)
        .group_by(SupplierCategory.id, SupplierCategory.name)
        .order_by(func.count(Supplier.id).desc())
        .all()
    )

    return {
        "items": [
            {"category_name": item.name, "count": item.count}
            for item in results
        ]
    }


@router.get("/by-level", summary="按评级统计")
def get_stats_by_level(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    按供应商信用评级统计数量
    """
    results = (
        db.query(
            Supplier.credit_level,
            func.count(Supplier.id).label("count")
        )
        .group_by(Supplier.credit_level)
        .order_by(Supplier.credit_level)
        .all()
    )

    level_map = {"A": "A级(优秀)", "B": "B级(良好)", "C": "C级(一般)", "D": "D级(较差)"}

    return {
        "items": [
            {
                "credit_level": item.credit_level,
                "level_name": level_map.get(item.credit_level, item.credit_level),
                "count": item.count
            }
            for item in results
        ]
    }


@router.get("/by-time", summary="按时间统计")
def get_stats_by_time(
    months: int = Query(6, ge=1, le=24, description="统计月份数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    按月份统计供应商新增数量
    """
    results = []
    for i in range(months - 1, -1, -1):
        month_date = datetime.now() - timedelta(days=i * 30)
        month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(seconds=1)

        count = db.query(func.count(Supplier.id)).filter(
            Supplier.created_at >= month_start,
            Supplier.created_at <= month_end
        ).scalar() or 0

        results.append({
            "month": month_start.strftime("%Y-%m"),
            "count": count
        })

    return {"items": results}


@router.get("/ranking", summary="供货占比排行")
def get_supplier_ranking(
    limit: int = Query(10, ge=1, le=50, description="返回数量"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    供应商供货占比排行（按台账记录数量排序）
    """
    results = (
        db.query(
            Supplier.id,
            Supplier.name,
            Supplier.cooperation_category,
            func.count(CooperationLedger.id).label("record_count")
        )
        .outerjoin(CooperationLedger, Supplier.id == CooperationLedger.supplier_id)
        .filter(Supplier.cooperation_status == "active")
        .group_by(Supplier.id, Supplier.name, Supplier.cooperation_category)
        .order_by(func.count(CooperationLedger.id).desc())
        .limit(limit)
        .all()
    )

    total_records = sum(item.record_count for item in results) or 1

    return {
        "items": [
            {
                "supplier_id": item.id,
                "supplier_name": item.name,
                "cooperation_category": item.cooperation_category,
                "record_count": item.record_count,
                "percentage": round(item.record_count / total_records * 100, 2)
            }
            for item in results
        ]
    }


@router.get("/export", summary="导出统计报表Excel")
def export_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    导出综合统计报表为Excel文件
    """
    from openpyxl import Workbook

    wb = Workbook()

    # ===== Sheet 1: 总览 =====
    ws1 = wb.active
    ws1.title = "总览统计"

    total_suppliers = db.query(func.count(Supplier.id)).scalar() or 0
    active = db.query(func.count(Supplier.id)).filter(Supplier.cooperation_status == "active").scalar() or 0
    inactive = db.query(func.count(Supplier.id)).filter(Supplier.cooperation_status == "inactive").scalar() or 0
    blacklisted = db.query(func.count(Supplier.id)).filter(Supplier.cooperation_status == "blacklisted").scalar() or 0
    pending = db.query(func.count(Supplier.id)).filter(Supplier.cooperation_status == "pending").scalar() or 0

    ws1.append(["统计项", "数量"])
    ws1.append(["供应商总数", total_suppliers])
    ws1.append(["活跃供应商", active])
    ws1.append(["不活跃供应商", inactive])
    ws1.append(["黑名单供应商", blacklisted])
    ws1.append(["待审核供应商", pending])

    # ===== Sheet 2: 按品类统计 =====
    ws2 = wb.create_sheet("品类统计")
    ws2.append(["品类名称", "供应商数量"])

    cat_results = (
        db.query(SupplierCategory.name, func.count(Supplier.id).label("count"))
        .outerjoin(Supplier, SupplierCategory.id == Supplier.category_id)
        .group_by(SupplierCategory.id, SupplierCategory.name)
        .order_by(func.count(Supplier.id).desc())
        .all()
    )
    for item in cat_results:
        ws2.append([item.name, item.count])

    # ===== Sheet 3: 按评级统计 =====
    ws3 = wb.create_sheet("评级统计")
    ws3.append(["信用评级", "供应商数量"])

    level_results = (
        db.query(Supplier.credit_level, func.count(Supplier.id).label("count"))
        .group_by(Supplier.credit_level)
        .order_by(Supplier.credit_level)
        .all()
    )
    for item in level_results:
        ws3.append([item.credit_level, item.count])

    # ===== Sheet 4: 供应商明细 =====
    ws4 = wb.create_sheet("供应商明细")
    ws4.append(["ID", "名称", "联系人", "电话", "合作品类", "信用评级", "合作状态", "创建时间"])

    suppliers = db.query(Supplier).order_by(Supplier.created_at.desc()).all()
    status_map = {
        "active": "活跃", "inactive": "不活跃",
        "blacklisted": "黑名单", "pending": "待审核"
    }
    for s in suppliers:
        ws4.append([
            s.id, s.name, s.contact_person, s.phone,
            s.cooperation_category, s.credit_level,
            status_map.get(s.cooperation_status, s.cooperation_status),
            s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else ""
        ])

    # 保存到内存
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=stats_report_{datetime.now().strftime('%Y%m%d')}.xlsx"}
    )
