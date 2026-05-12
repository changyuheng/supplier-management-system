# -*- coding: utf-8 -*-
"""
认证路由模块
处理用户登录、注册、获取当前用户信息、修改密码
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    get_password_hash, verify_password, create_access_token, get_current_user
)
from app.models.models import User, OperationLog
from app.schemas.schemas import (
    Token, UserLogin, UserCreate, UserUpdate, UserOut, PasswordChange
)

router = APIRouter(prefix="/auth", tags=["认证管理"])


def log_operation(db: Session, user_id: int, username: str, action: str,
                  module: str, detail: str, ip: str = ""):
    """记录操作日志"""
    log = OperationLog(
        user_id=user_id, username=username, action=action,
        module=module, detail=detail, ip_address=ip
    )
    db.add(log)
    db.commit()


@router.post("/login", response_model=Token, summary="用户登录")
def login(request: Request, login_data: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录，获取JWT令牌
    """
    user = db.query(User).filter(User.username == login_data.username).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )

    # 创建访问令牌
    access_token = create_access_token(data={"sub": str(user.id)})

    # 记录登录日志
    client_ip = request.client.host if request.client else ""
    log_operation(db, user.id, user.username, "登录", "认证", f"用户 {user.username} 登录成功", client_ip)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role
        }
    }


@router.post("/register", response_model=UserOut, summary="注册用户")
def register(
    request: Request,
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    注册新用户（仅管理员可操作）
    """
    # 权限检查：仅管理员可注册用户
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，仅管理员可注册用户"
        )

    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 创建新用户
    new_user = User(
        username=user_data.username,
        hashed_password=get_password_hash(user_data.password),
        real_name=user_data.real_name,
        role=user_data.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log_operation(
        db, current_user.id, current_user.username,
        "注册用户", "认证",
        f"注册用户: {user_data.username}, 角色: {user_data.role}",
        client_ip
    )

    return new_user


@router.get("/me", response_model=UserOut, summary="获取当前用户信息")
def get_me(current_user: User = Depends(get_current_user)):
    """
    获取当前登录用户的信息
    """
    return current_user


@router.put("/password", summary="修改密码")
def change_password(
    request: Request,
    password_data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    修改当前用户密码
    """
    # 验证旧密码
    if not verify_password(password_data.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="旧密码错误"
        )

    # 更新密码
    current_user.hashed_password = get_password_hash(password_data.new_password)
    db.commit()

    # 记录操作日志
    client_ip = request.client.host if request.client else ""
    log = OperationLog(
        user_id=current_user.id, username=current_user.username,
        action="修改密码", module="认证", detail="用户修改了密码",
        ip_address=client_ip
    )
    db.add(log)
    db.commit()

    return {"message": "密码修改成功"}
