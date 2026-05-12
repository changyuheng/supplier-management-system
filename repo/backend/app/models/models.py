# -*- coding: utf-8 -*-
"""
数据库ORM模型模块
定义所有数据库表结构
"""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, Enum
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True, nullable=False, comment="用户名")
    hashed_password = Column(String(255), nullable=False, comment="密码哈希")
    real_name = Column(String(50), nullable=False, comment="真实姓名")
    role = Column(String(20), nullable=False, default="buyer", comment="角色: buyer/supervisor/admin")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 关联关系
    applications = relationship("CooperationApplication", back_populates="applicant", foreign_keys="CooperationApplication.applicant_id")
    evaluations = relationship("CooperationEvaluation", back_populates="evaluator")
    operation_logs = relationship("OperationLog", back_populates="user")
    ledger_operations = relationship("CooperationLedger", back_populates="operator")


class SupplierCategory(Base):
    """供应商分类表"""
    __tablename__ = "supplier_categories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="分类名称")
    description = Column(Text, nullable=True, comment="分类描述")
    sort_order = Column(Integer, default=0, comment="排序序号")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # 关联关系
    suppliers = relationship("Supplier", back_populates="category")


class Supplier(Base):
    """供应商档案表"""
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(200), nullable=False, comment="供应商名称")
    contact_person = Column(String(100), nullable=True, comment="联系人")
    phone = Column(String(50), nullable=True, comment="联系电话")
    address = Column(String(500), nullable=True, comment="地址")
    category_id = Column(Integer, ForeignKey("supplier_categories.id"), nullable=True, comment="分类ID")
    cooperation_category = Column(String(200), nullable=True, comment="合作品类")
    credit_level = Column(String(10), default="C", comment="信用评级: A/B/C/D")
    license_path = Column(String(500), nullable=True, comment="营业执照路径")
    cooperation_status = Column(
        String(20), default="pending", comment="合作状态: active/inactive/blacklisted/pending"
    )
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 关联关系
    category = relationship("SupplierCategory", back_populates="suppliers")
    applications = relationship("CooperationApplication", back_populates="supplier")
    evaluations = relationship("CooperationEvaluation", back_populates="supplier")
    ledger_records = relationship("CooperationLedger", back_populates="supplier")


class CooperationApplication(Base):
    """合作申请表"""
    __tablename__ = "cooperation_applications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False, comment="供应商ID")
    applicant_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="申请人ID")
    cooperation_need = Column(Text, nullable=False, comment="合作需求")
    budget = Column(Float, nullable=True, comment="预算金额")
    cooperation_period = Column(String(200), nullable=True, comment="合作周期")
    status = Column(
        String(20), default="pending", comment="状态: pending/approved/rejected"
    )
    reject_reason = Column(Text, nullable=True, comment="驳回原因")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    # 关联关系
    supplier = relationship("Supplier", back_populates="applications")
    applicant = relationship("User", back_populates="applications", foreign_keys=[applicant_id])


class CooperationEvaluation(Base):
    """合作评估表"""
    __tablename__ = "cooperation_evaluations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False, comment="供应商ID")
    evaluator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="评估人ID")
    evaluation_month = Column(String(10), nullable=False, comment="评估月份(YYYY-MM)")
    delivery_speed_score = Column(Float, nullable=False, comment="交付速度评分(1-10)")
    service_quality_score = Column(Float, nullable=False, comment="服务质量评分(1-10)")
    after_sales_score = Column(Float, nullable=False, comment="售后服务评分(1-10)")
    total_score = Column(Float, nullable=False, comment="总评分")
    comment = Column(Text, nullable=True, comment="评价备注")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # 关联关系
    supplier = relationship("Supplier", back_populates="evaluations")
    evaluator = relationship("User", back_populates="evaluations")


class CooperationLedger(Base):
    """合作台账表"""
    __tablename__ = "cooperation_ledgers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False, comment="供应商ID")
    event_type = Column(
        String(20), nullable=False,
        comment="事件类型: application/approval/termination/renewal/evaluation/blacklist"
    )
    description = Column(Text, nullable=False, comment="事件描述")
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, comment="操作人ID")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # 关联关系
    supplier = relationship("Supplier", back_populates="ledger_records")
    operator = relationship("User", back_populates="ledger_operations")


class OperationLog(Base):
    """操作日志表"""
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, comment="操作用户ID")
    username = Column(String(50), nullable=True, comment="操作用户名")
    action = Column(String(50), nullable=False, comment="操作类型")
    module = Column(String(50), nullable=False, comment="操作模块")
    detail = Column(Text, nullable=True, comment="操作详情")
    ip_address = Column(String(50), nullable=True, comment="IP地址")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")

    # 关联关系
    user = relationship("User", back_populates="operation_logs")


class SystemSetting(Base):
    """系统设置表"""
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, comment="设置键名")
    value = Column(Text, nullable=True, comment="设置值")
    description = Column(String(200), nullable=True, comment="设置描述")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
