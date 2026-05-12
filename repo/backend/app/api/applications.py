# -*- coding: utf-8 -*-
"""
合作申请路由模块
处理合作申请的增删改查和审批流程
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, role_required_any
from app.models.models import (
    User, Supplier, CooperationApplication, CooperationLedger, OperationLog
)
from app.schemas.schemas import (
    CooperationApplicationCreate, CooperationApplicationUpdate,
    CooperationApplicationOut, RejectOperation
)

router = APIRouter(prefix="/applications", tags=["合作申请"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


@router.get("/", summary="获取申请列表")
def get_applications(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status_filter: str = Query(None, description="状态筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取合作申请列表
    - 采购员只能看自己的申请
    - 主管/管理员可以看全部
    """
    query = db.query(CooperationApplication)

    # 权限过滤：采购员只能看自己的
    if current_user.role == "buyer":
        query = query.filter(CooperationApplication.applicant_id == current_user.id)

    # 状态筛选
    if status_filter:
        query = query.filter(CooperationApplication.status == status_filter)

    # 按创建时间倒序
    query = query.order_by(CooperationApplication.created_at.desc())

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    # 补充供应商名称和申请人姓名
    result = []
    for item in items:
        supplier = db.query(Supplier).filter(Supplier.id == item.supplier_id).first()
        result.append({
            "id": item.id,
            "supplier_id": item.supplier_id,
            "applicant_id": item.applicant_id,
            "cooperation_need": item.cooperation_need,
            "budget": item.budget,
            "cooperation_period": item.cooperation_period,
            "status": item.status,
            "reject_reason": item.reject_reason,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
            "supplier_name": supplier.name if supplier else None,
            "applicant_name": current_user.real_name if item.applicant_id == current_user.id else None
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": result
    }


@router.post("/", response_model=CooperationApplicationOut, summary="新增合作申请")
def create_application(
    request: Request,
    app_data: CooperationApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    新增合作申请（所有角色）
    """
    # 检查供应商是否存在
    supplier = db.query(Supplier).filter(Supplier.id == app_data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    application = CooperationApplication(
        supplier_id=app_data.supplier_id,
        applicant_id=current_user.id,
        cooperation_need=app_data.cooperation_need,
        budget=app_data.budget,
        cooperation_period=app_data.cooperation_period,
        status="pending"
    )
    db.add(application)
    db.commit()
    db.refresh(application)

    # 记录台账
    ledger = CooperationLedger(
        supplier_id=app_data.supplier_id,
        event_type="application",
        description=f"{current_user.real_name} 提交了合作申请: {app_data.cooperation_need}",
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "新增申请", "合作申请",
        f"新增合作申请，供应商ID: {app_data.supplier_id}",
        client_ip
    )

    return application


@router.put("/{app_id}", summary="修改申请")
def update_application(
    request: Request,
    app_id: int,
    app_data: CooperationApplicationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    修改合作申请（仅pending状态，申请人自己）
    """
    application = db.query(CooperationApplication).filter(
        CooperationApplication.id == app_id
    ).first()
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="申请不存在"
        )

    # 检查状态
    if application.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只能修改待审批的申请"
        )

    # 检查是否是申请人
    if application.applicant_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能修改自己的申请"
        )

    # 更新字段
    update_data = app_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(application, key, value)

    db.commit()
    db.refresh(application)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "修改申请", "合作申请",
        f"修改申请ID: {app_id}",
        client_ip
    )

    return {"message": "修改成功"}


@router.delete("/{app_id}", summary="删除申请")
def delete_application(
    request: Request,
    app_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除合作申请（仅pending状态）
    """
    application = db.query(CooperationApplication).filter(
        CooperationApplication.id == app_id
    ).first()
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="申请不存在"
        )

    # 检查状态
    if application.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只能删除待审批的申请"
        )

    # 检查是否是申请人或管理员
    if application.applicant_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="只能删除自己的申请"
        )

    db.delete(application)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "删除申请", "合作申请",
        f"删除申请ID: {app_id}",
        client_ip
    )

    return {"message": "删除成功"}


@router.put("/{app_id}/approve", summary="审批通过")
def approve_application(
    request: Request,
    app_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    审批通过合作申请（主管/管理员）
    审批通过后自动创建供应商档案（如果尚未激活）并记录台账
    """
    application = db.query(CooperationApplication).filter(
        CooperationApplication.id == app_id
    ).first()
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="申请不存在"
        )

    if application.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该申请已审批"
        )

    # 更新申请状态
    application.status = "approved"
    db.commit()

    # 自动激活供应商档案
    supplier = db.query(Supplier).filter(Supplier.id == application.supplier_id).first()
    if supplier:
        supplier.cooperation_status = "active"
        db.commit()

    # 记录台账
    ledger = CooperationLedger(
        supplier_id=application.supplier_id,
        event_type="approval",
        description=f"{current_user.real_name} 审批通过了合作申请(ID: {app_id})",
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "审批通过", "合作申请",
        f"审批通过申请ID: {app_id}, 供应商ID: {application.supplier_id}",
        client_ip
    )

    return {"message": "审批通过"}


@router.put("/{app_id}/reject", summary="审批驳回")
def reject_application(
    request: Request,
    app_id: int,
    reject_data: RejectOperation,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    审批驳回合作申请（主管/管理员，需填原因）
    """
    application = db.query(CooperationApplication).filter(
        CooperationApplication.id == app_id
    ).first()
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="申请不存在"
        )

    if application.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该申请已审批"
        )

    # 更新申请状态
    application.status = "rejected"
    application.reject_reason = reject_data.reject_reason
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "审批驳回", "合作申请",
        f"驳回申请ID: {app_id}, 原因: {reject_data.reject_reason}",
        client_ip
    )

    return {"message": "已驳回"}
