# -*- coding: utf-8 -*-
"""
供应商档案路由模块
处理供应商的增删改查、状态管理、文件上传下载
"""
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import UPLOAD_DIR
from app.core.database import get_db
from app.core.security import get_current_user, role_required_any
from app.models.models import User, Supplier, SupplierCategory, OperationLog
from app.schemas.schemas import SupplierCreate, SupplierUpdate, SupplierOut

router = APIRouter(prefix="/suppliers", tags=["供应商档案"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


@router.get("/", summary="获取供应商列表")
def get_suppliers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: str = Query(None, description="搜索关键词"),
    category_id: int = Query(None, description="分类ID筛选"),
    cooperation_status: str = Query(None, description="合作状态筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取供应商列表，支持分页、搜索、分类筛选、状态筛选
    """
    query = db.query(Supplier)

    # 搜索过滤
    if search:
        query = query.filter(
            Supplier.name.contains(search) |
            Supplier.contact_person.contains(search) |
            Supplier.phone.contains(search)
        )

    # 分类筛选
    if category_id:
        query = query.filter(Supplier.category_id == category_id)

    # 状态筛选
    if cooperation_status:
        query = query.filter(Supplier.cooperation_status == cooperation_status)

    # 按创建时间倒序
    query = query.order_by(Supplier.created_at.desc())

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


@router.post("/", response_model=SupplierOut, summary="新增供应商")
def create_supplier(
    request: Request,
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    新增供应商档案（主管/管理员）
    """
    supplier = Supplier(**supplier_data.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "新增供应商", "供应商档案",
        f"新增供应商: {supplier_data.name}",
        client_ip
    )

    return supplier


@router.get("/{supplier_id}", response_model=SupplierOut, summary="获取供应商详情")
def get_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取供应商详细信息
    """
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )
    return supplier


@router.put("/{supplier_id}", response_model=SupplierOut, summary="编辑供应商")
def update_supplier(
    request: Request,
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    编辑供应商信息（主管/管理员）
    """
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 更新字段
    update_data = supplier_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(supplier, key, value)

    db.commit()
    db.refresh(supplier)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "编辑供应商", "供应商档案",
        f"编辑供应商ID: {supplier_id}, 名称: {supplier.name}",
        client_ip
    )

    return supplier


@router.delete("/{supplier_id}", summary="删除供应商")
def delete_supplier(
    request: Request,
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除供应商（仅管理员）
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可删除供应商"
        )

    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    supplier_name = supplier.name
    db.delete(supplier)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "删除供应商", "供应商档案",
        f"删除供应商ID: {supplier_id}, 名称: {supplier_name}",
        client_ip
    )

    return {"message": "删除成功"}


@router.put("/{supplier_id}/status", summary="修改合作状态")
def update_supplier_status(
    request: Request,
    supplier_id: int,
    status_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    修改供应商合作状态（主管/管理员）
    """
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    new_status = status_data.get("status")
    valid_statuses = ["active", "inactive", "blacklisted", "pending"]
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的状态值，可选: {', '.join(valid_statuses)}"
        )

    old_status = supplier.cooperation_status
    supplier.cooperation_status = new_status
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "修改状态", "供应商档案",
        f"供应商ID: {supplier_id}, 状态: {old_status} -> {new_status}",
        client_ip
    )

    return {"message": "状态更新成功", "status": new_status}


@router.post("/{supplier_id}/upload", summary="上传营业执照")
async def upload_license(
    request: Request,
    supplier_id: int,
    file: UploadFile = File(..., description="营业执照文件"),
    db: Session = Depends(get_db),
    current_user: User = Depends(role_required_any("supervisor", "admin"))
):
    """
    上传供应商营业执照（主管/管理员）
    """
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    # 生成唯一文件名
    file_ext = os.path.splitext(file.filename)[1] if file.filename else ".png"
    unique_filename = f"license_{supplier_id}_{uuid.uuid4().hex}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    # 保存文件
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # 更新供应商营业执照路径
    supplier.license_path = f"/uploads/{unique_filename}"
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "上传营业执照", "供应商档案",
        f"供应商ID: {supplier_id}, 文件: {file.filename}",
        client_ip
    )

    return {"message": "上传成功", "path": supplier.license_path}


@router.get("/{supplier_id}/license", summary="下载营业执照")
def download_license(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    下载供应商营业执照
    """
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="供应商不存在"
        )

    if not supplier.license_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="营业执照未上传"
        )

    # 从URL路径中提取文件系统路径
    file_name = supplier.license_path.replace("/uploads/", "")
    file_path = os.path.join(UPLOAD_DIR, file_name)

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="营业执照文件不存在"
        )

    return FileResponse(
        path=file_path,
        filename=f"营业执照_{supplier.name}{os.path.splitext(file_name)[1]}",
        media_type="application/octet-stream"
    )
