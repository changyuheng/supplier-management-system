# -*- coding: utf-8 -*-
"""
合作评估路由模块
处理合作评估的增删改查
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, role_required_any
from app.models.models import (
    User, Supplier, CooperationEvaluation, CooperationLedger, OperationLog
)
from app.schemas.schemas import (
    CooperationEvaluationCreate, CooperationEvaluationUpdate, CooperationEvaluationOut
)

router = APIRouter(prefix="/evaluations", tags=["合作评估"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


def update_supplier_credit_level(db: Session, supplier_id: int):
    """
    根据最新评估自动更新供应商信用评级
    评级规则：平均分 >= 8.5 -> A, >= 7 -> B, >= 5 -> C, < 5 -> D
    """
    from sqlalchemy import func

    # 获取该供应商最近3次评估的平均分
    recent_evals = (
        db.query(func.avg(CooperationEvaluation.total_score))
        .filter(CooperationEvaluation.supplier_id == supplier_id)
        .order_by(CooperationEvaluation.created_at.desc())
        .limit(3)
        .scalar()
    )

    if recent_evals is not None:
        avg_score = float(recent_evals)
        if avg_score >= 8.5:
            new_level = "A"
        elif avg_score >= 7:
            new_level = "B"
        elif avg_score >= 5:
            new_level = "C"
        else:
            new_level = "D"

        supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
        if supplier:
            old_level = supplier.credit_level
            supplier.credit_level = new_level
            db.commit()
            return old_level, new_level
    return None, None


@router.get("/", summary="获取评估列表")
def get_evaluations(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    supplier_id: int = Query(None, description="供应商ID筛选"),
    evaluation_month: str = Query(None, description="评估月份筛选(YYYY-MM)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取合作评估列表，支持按供应商、月份筛选
    """
    query = db.query(CooperationEvaluation)

    # 供应商筛选
    if supplier_id:
        query = query.filter(CooperationEvaluation.supplier_id == supplier_id)

    # 月份筛选
    if evaluation_month:
        query = query.filter(CooperationEvaluation.evaluation_month == evaluation_month)

    # 按创建时间倒序
    query = query.order_by(CooperationEvaluation.created_at.desc())

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    # 补充供应商名称和评估人姓名
    result = []
    for item in items:
        supplier = db.query(Supplier).filter(Supplier.id == item.supplier_id).first()
        evaluator = db.query(User).filter(User.id == item.evaluator_id).first()
        result.append({
            "id": item.id,
            "supplier_id": item.supplier_id,
            "evaluator_id": item.evaluator_id,
            "evaluation_month": item.evaluation_month,
            "delivery_speed_score": item.delivery_speed_score,
            "service_quality_score": item.service_quality_score,
            "after_sales_score": item.after_sales_score,
            "total_score": item.total_score,
            "comment": item.comment,
            "created_at": item.created_at,
            "supplier_name": supplier.name if supplier else None,
            "evaluator_name": evaluator.real_name if evaluator else None
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": result
    }


@router.post("/", response_model=CooperationEvaluationOut, summary="新增评估")
def create_evaluation(
    request: Request,
    eval_data: CooperationEvaluationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    新增合作评估（主管/管理员）
    评估后自动更新供应商信用评级
    """
    # 检查供应商是否存在
    supplier = db.query(Supplier).filter(Supplier.id == eval_data.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 计算总评分（三项平均分）
    total_score = round(
        (eval_data.delivery_speed_score + eval_data.service_quality_score + eval_data.after_sales_score) / 3, 2
    )

    evaluation = CooperationEvaluation(
        supplier_id=eval_data.supplier_id,
        evaluator_id=current_user.id,
        evaluation_month=eval_data.evaluation_month,
        delivery_speed_score=eval_data.delivery_speed_score,
        service_quality_score=eval_data.service_quality_score,
        after_sales_score=eval_data.after_sales_score,
        total_score=total_score,
        comment=eval_data.comment
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    # 自动更新供应商信用评级
    old_level, new_level = update_supplier_credit_level(db, eval_data.supplier_id)

    # 记录台账
    ledger = CooperationLedger(
        supplier_id=eval_data.supplier_id,
        event_type="evaluation",
        description=f"{current_user.real_name} 对供应商进行了评估，总评分: {total_score}"
                     + (f"，评级: {old_level} -> {new_level}" if old_level and new_level else ""),
        operator_id=current_user.id
    )
    db.add(ledger)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "新增评估", "合作评估",
        f"新增评估，供应商ID: {eval_data.supplier_id}, 月份: {eval_data.evaluation_month}, 总分: {total_score}",
        client_ip
    )

    return evaluation


@router.put("/{eval_id}", summary="编辑评估")
def update_evaluation(
    request: Request,
    eval_id: int,
    eval_data: CooperationEvaluationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    编辑合作评估（主管/管理员）
    """
    evaluation = db.query(CooperationEvaluation).filter(
        CooperationEvaluation.id == eval_id
    ).first()
    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评估不存在"
        )

    # 更新字段
    update_data = eval_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(evaluation, key, value)

    # 重新计算总评分
    evaluation.total_score = round(
        (evaluation.delivery_speed_score + evaluation.service_quality_score + evaluation.after_sales_score) / 3, 2
    )

    db.commit()
    db.refresh(evaluation)

    # 自动更新供应商信用评级
    update_supplier_credit_level(db, evaluation.supplier_id)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "编辑评估", "合作评估",
        f"编辑评估ID: {eval_id}",
        client_ip
    )

    return {"message": "修改成功", "total_score": evaluation.total_score}


@router.get("/supplier/{supplier_id}", summary="获取供应商所有评估")
def get_supplier_evaluations(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取某供应商的所有评估记录
    """
    evaluations = (
        db.query(CooperationEvaluation)
        .filter(CooperationEvaluation.supplier_id == supplier_id)
        .order_by(CooperationEvaluation.created_at.desc())
        .all()
    )

    result = []
    for item in evaluations:
        evaluator = db.query(User).filter(User.id == item.evaluator_id).first()
        result.append({
            "id": item.id,
            "supplier_id": item.supplier_id,
            "evaluator_id": item.evaluator_id,
            "evaluation_month": item.evaluation_month,
            "delivery_speed_score": item.delivery_speed_score,
            "service_quality_score": item.service_quality_score,
            "after_sales_score": item.after_sales_score,
            "total_score": item.total_score,
            "comment": item.comment,
            "created_at": item.created_at,
            "evaluator_name": evaluator.real_name if evaluator else None
        })

    return {"items": result}


@router.get("/supplier/{supplier_id}/latest", summary="获取最新评估")
def get_latest_evaluation(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取某供应商的最新评估记录
    """
    evaluation = (
        db.query(CooperationEvaluation)
        .filter(CooperationEvaluation.supplier_id == supplier_id)
        .order_by(CooperationEvaluation.created_at.desc())
        .first()
    )

    if not evaluation:
        return {"message": "暂无评估记录"}

    evaluator = db.query(User).filter(User.id == evaluation.evaluator_id).first()
    return {
        "id": evaluation.id,
        "supplier_id": evaluation.supplier_id,
        "evaluator_id": evaluation.evaluator_id,
        "evaluation_month": evaluation.evaluation_month,
        "delivery_speed_score": evaluation.delivery_speed_score,
        "service_quality_score": evaluation.service_quality_score,
        "after_sales_score": evaluation.after_sales_score,
        "total_score": evaluation.total_score,
        "comment": evaluation.comment,
        "created_at": evaluation.created_at,
        "evaluator_name": evaluator.real_name if evaluator else None
    }
