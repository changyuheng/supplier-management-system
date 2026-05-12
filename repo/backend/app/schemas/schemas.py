# -*- coding: utf-8 -*-
"""
Pydantic数据模型模块
用于请求参数验证和响应数据序列化
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


# ==================== 认证相关 ====================

class Token(BaseModel):
    """JWT令牌响应"""
    access_token: str
    token_type: str = "bearer"
    user: dict


class TokenData(BaseModel):
    """令牌数据"""
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str = Field(..., min_length=1, max_length=50, description="用户名")
    password: str = Field(..., min_length=1, description="密码")


class UserCreate(BaseModel):
    """创建用户请求"""
    username: str = Field(..., min_length=1, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, description="密码")
    real_name: str = Field(..., min_length=1, max_length=50, description="真实姓名")
    role: str = Field(default="buyer", description="角色: buyer/supervisor/admin")


class UserUpdate(BaseModel):
    """更新用户请求"""
    real_name: Optional[str] = Field(None, max_length=50, description="真实姓名")
    role: Optional[str] = Field(None, description="角色")
    is_active: Optional[bool] = Field(None, description="是否启用")


class PasswordChange(BaseModel):
    """修改密码请求"""
    old_password: str = Field(..., min_length=1, description="旧密码")
    new_password: str = Field(..., min_length=6, description="新密码")


class UserOut(BaseModel):
    """用户输出"""
    id: int
    username: str
    real_name: str
    role: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== 供应商分类相关 ====================

class SupplierCategoryCreate(BaseModel):
    """创建分类请求"""
    name: str = Field(..., min_length=1, max_length=100, description="分类名称")
    description: Optional[str] = Field(None, description="分类描述")
    sort_order: int = Field(default=0, description="排序序号")


class SupplierCategoryUpdate(BaseModel):
    """更新分类请求"""
    name: Optional[str] = Field(None, max_length=100, description="分类名称")
    description: Optional[str] = Field(None, description="分类描述")
    sort_order: Optional[int] = Field(None, description="排序序号")
    is_active: Optional[bool] = Field(None, description="是否启用")


class SupplierCategoryOut(BaseModel):
    """分类输出"""
    id: int
    name: str
    description: Optional[str] = None
    sort_order: int
    is_active: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== 供应商相关 ====================

class SupplierCreate(BaseModel):
    """创建供应商请求"""
    name: str = Field(..., min_length=1, max_length=200, description="供应商名称")
    contact_person: Optional[str] = Field(None, max_length=100, description="联系人")
    phone: Optional[str] = Field(None, max_length=50, description="联系电话")
    address: Optional[str] = Field(None, max_length=500, description="地址")
    category_id: Optional[int] = Field(None, description="分类ID")
    cooperation_category: Optional[str] = Field(None, description="合作品类")
    credit_level: str = Field(default="C", description="信用评级: A/B/C/D")
    cooperation_status: str = Field(default="pending", description="合作状态")


class SupplierUpdate(BaseModel):
    """更新供应商请求"""
    name: Optional[str] = Field(None, max_length=200, description="供应商名称")
    contact_person: Optional[str] = Field(None, max_length=100, description="联系人")
    phone: Optional[str] = Field(None, max_length=50, description="联系电话")
    address: Optional[str] = Field(None, max_length=500, description="地址")
    category_id: Optional[int] = Field(None, description="分类ID")
    cooperation_category: Optional[str] = Field(None, description="合作品类")
    credit_level: Optional[str] = Field(None, description="信用评级")


class SupplierOut(BaseModel):
    """供应商输出"""
    id: int
    name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    category_id: Optional[int] = None
    cooperation_category: Optional[str] = None
    credit_level: str
    license_path: Optional[str] = None
    cooperation_status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    category: Optional[SupplierCategoryOut] = None

    class Config:
        from_attributes = True


# ==================== 合作申请相关 ====================

class CooperationApplicationCreate(BaseModel):
    """创建合作申请请求"""
    supplier_id: int = Field(..., description="供应商ID")
    cooperation_need: str = Field(..., min_length=1, description="合作需求")
    budget: Optional[float] = Field(None, description="预算金额")
    cooperation_period: Optional[str] = Field(None, description="合作周期")


class CooperationApplicationUpdate(BaseModel):
    """更新合作申请请求"""
    cooperation_need: Optional[str] = Field(None, description="合作需求")
    budget: Optional[float] = Field(None, description="预算金额")
    cooperation_period: Optional[str] = Field(None, description="合作周期")


class CooperationApplicationOut(BaseModel):
    """合作申请输出"""
    id: int
    supplier_id: int
    applicant_id: int
    cooperation_need: str
    budget: Optional[float] = None
    cooperation_period: Optional[str] = None
    status: str
    reject_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    supplier: Optional[SupplierOut] = None
    applicant_name: Optional[str] = None

    class Config:
        from_attributes = True


# ==================== 合作评估相关 ====================

class CooperationEvaluationCreate(BaseModel):
    """创建合作评估请求"""
    supplier_id: int = Field(..., description="供应商ID")
    evaluation_month: str = Field(..., min_length=7, max_length=7, description="评估月份(YYYY-MM)")
    delivery_speed_score: float = Field(..., ge=1, le=10, description="交付速度评分(1-10)")
    service_quality_score: float = Field(..., ge=1, le=10, description="服务质量评分(1-10)")
    after_sales_score: float = Field(..., ge=1, le=10, description="售后服务评分(1-10)")
    comment: Optional[str] = Field(None, description="评价备注")


class CooperationEvaluationUpdate(BaseModel):
    """更新合作评估请求"""
    evaluation_month: Optional[str] = Field(None, min_length=7, max_length=7, description="评估月份")
    delivery_speed_score: Optional[float] = Field(None, ge=1, le=10, description="交付速度评分")
    service_quality_score: Optional[float] = Field(None, ge=1, le=10, description="服务质量评分")
    after_sales_score: Optional[float] = Field(None, ge=1, le=10, description="售后服务评分")
    comment: Optional[str] = Field(None, description="评价备注")


class CooperationEvaluationOut(BaseModel):
    """合作评估输出"""
    id: int
    supplier_id: int
    evaluator_id: int
    evaluation_month: str
    delivery_speed_score: float
    service_quality_score: float
    after_sales_score: float
    total_score: float
    comment: Optional[str] = None
    created_at: Optional[datetime] = None
    supplier_name: Optional[str] = None
    evaluator_name: Optional[str] = None

    class Config:
        from_attributes = True


# ==================== 合作台账相关 ====================

class CooperationLedgerOut(BaseModel):
    """合作台账输出"""
    id: int
    supplier_id: int
    event_type: str
    description: str
    operator_id: int
    created_at: Optional[datetime] = None
    supplier_name: Optional[str] = None
    operator_name: Optional[str] = None

    class Config:
        from_attributes = True


# ==================== 操作日志相关 ====================

class OperationLogOut(BaseModel):
    """操作日志输出"""
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    module: str
    detail: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== 统计相关 ====================

class StatsQuery(BaseModel):
    """统计查询参数"""
    start_date: Optional[str] = Field(None, description="开始日期(YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="结束日期(YYYY-MM-DD)")


class StatsOut(BaseModel):
    """统计输出"""
    total_suppliers: int = 0
    active_suppliers: int = 0
    inactive_suppliers: int = 0
    blacklisted_suppliers: int = 0
    pending_suppliers: int = 0
    month_new_suppliers: int = 0
    total_applications: int = 0
    pending_applications: int = 0
    total_evaluations: int = 0
    avg_score: Optional[float] = None


# ==================== 系统设置相关 ====================

class SystemSettingUpdate(BaseModel):
    """系统设置更新请求"""
    key: str = Field(..., description="设置键名")
    value: Optional[str] = Field(None, description="设置值")


# ==================== 通用分页响应 ====================

class PaginatedResponse(BaseModel):
    """分页响应"""
    total: int
    page: int
    page_size: int
    items: list


# ==================== 台账操作请求 ====================

class LedgerOperation(BaseModel):
    """台账操作请求"""
    supplier_id: int = Field(..., description="供应商ID")
    description: Optional[str] = Field(None, description="描述")


class RejectOperation(BaseModel):
    """驳回操作请求"""
    reject_reason: str = Field(..., min_length=1, description="驳回原因")


class SortUpdate(BaseModel):
    """批量排序请求"""
    items: List[dict] = Field(..., description="排序项列表 [{id: 1, sort_order: 0}, ...]")
