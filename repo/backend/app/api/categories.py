# -*- coding: utf-8 -*-
"""
供应商分类路由模块
处理分类的增删改查和排序
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, role_required_any
from app.models.models import User, SupplierCategory, OperationLog
from app.schemas.schemas import (
    SupplierCategoryCreate, SupplierCategoryUpdate, SupplierCategoryOut, SortUpdate
)

router = APIRouter(prefix="/categories", tags=["供应商分类"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


@router.get("/", summary="获取分类列表")
def get_categories(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: str = Query(None, description="搜索关键词"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取供应商分类列表，支持分页和搜索
    """
    query = db.query(SupplierCategory)

    # 搜索过滤
    if search:
        query = query.filter(SupplierCategory.name.contains(search))

    # 按排序序号排序
    query = query.order_by(SupplierCategory.sort_order, SupplierCategory.id)

    # 总数
    total = query.count()

    # 分页
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items
    }


@router.post("/", response_model=SupplierCategoryOut, summary="新增分类")
def create_category(
    request: Request,
    category_data: SupplierCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    新增供应商分类（主管/管理员）
    """
    # 检查分类名称是否已存在
    existing = db.query(SupplierCategory).filter(
        SupplierCategory.name == category_data.name
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="分类名称已存在"
        )

    category = SupplierCategory(**category_data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "新增分类", "供应商分类",
        f"新增分类: {category_data.name}",
        client_ip
    )

    return category


@router.put("/{category_id}", response_model=SupplierCategoryOut, summary="编辑分类")
def update_category(
    request: Request,
    category_id: int,
    category_data: SupplierCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    编辑供应商分类（主管/管理员）
    """
    category = db.query(SupplierCategory).filter(SupplierCategory.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分类不存在"
        )

    # 更新字段
    update_data = category_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "编辑分类", "供应商分类",
        f"编辑分类ID: {category_id}, 名称: {category.name}",
        client_ip
    )

    return category


@router.delete("/{category_id}", summary="删除分类")
def delete_category(
    request: Request,
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    删除供应商分类（主管/管理员）
    """
    category = db.query(SupplierCategory).filter(SupplierCategory.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分类不存在"
        )

    db.delete(category)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "删除分类", "供应商分类",
        f"删除分类ID: {category_id}, 名称: {category.name}",
        client_ip
    )

    return {"message": "删除成功"}


@router.put("/sort", summary="批量排序")
def batch_sort(
    request: Request,
    sort_data: SortUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    批量更新分类排序（主管/管理员）
    """
    for item in sort_data.items:
        category = db.query(SupplierCategory).filter(
            SupplierCategory.id == item.get("id")
        ).first()
        if category:
            category.sort_order = item.get("sort_order", 0)

    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "批量排序", "供应商分类",
        f"批量更新了 {len(sort_data.items)} 个分类的排序",
        client_ip
    )

    return {"message": "排序更新成功"}
