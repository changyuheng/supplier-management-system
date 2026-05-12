import request from '../utils/request'

// ==================== 认证相关 ====================
export const auth = {
  login: (data) => request.post('/auth/login', data),
  register: (data) => request.post('/auth/register', data),
  getMe: () => request.get('/auth/me'),
  changePassword: (data) => request.put('/auth/password', data)
}

// ==================== 供应商分类 ====================
export const categories = {
  getList: (params) => request.get('/categories', { params }),
  create: (data) => request.post('/categories', data),
  update: (id, data) => request.put(`/categories/${id}`, data),
  delete: (id) => request.delete(`/categories/${id}`),
  sort: (data) => request.put('/categories/sort', data)
}

// ==================== 供应商档案 ====================
export const suppliers = {
  getList: (params) => request.get('/suppliers', { params }),
  getDetail: (id) => request.get(`/suppliers/${id}`),
  create: (data) => request.post('/suppliers', data),
  update: (id, data) => request.put(`/suppliers/${id}`, data),
  delete: (id) => request.delete(`/suppliers/${id}`),
  updateStatus: (id, data) => request.put(`/suppliers/${id}/status`, data),
  uploadLicense: (id, formData) =>
    request.post(`/suppliers/${id}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }),
  downloadLicense: (id) => request.get(`/suppliers/${id}/license`, { responseType: 'blob' })
}

// ==================== 合作申请 ====================
export const applications = {
  getList: (params) => request.get('/applications', { params }),
  create: (data) => request.post('/applications', data),
  update: (id, data) => request.put(`/applications/${id}`, data),
  delete: (id) => request.delete(`/applications/${id}`),
  approve: (id, data) => request.put(`/applications/${id}/approve`, data),
  reject: (id, data) => request.put(`/applications/${id}/reject`, data)
}

// ==================== 合作评估 ====================
export const evaluations = {
  getList: (params) => request.get('/evaluations', { params }),
  create: (data) => request.post('/evaluations', data),
  update: (id, data) => request.put(`/evaluations/${id}`, data),
  getBySupplier: (supplierId, params) =>
    request.get(`/evaluations/supplier/${supplierId}`, { params }),
  getLatest: (supplierId) => request.get(`/evaluations/supplier/${supplierId}/latest`)
}

// ==================== 合作台账 ====================
export const ledger = {
  getList: (params) => request.get('/ledger', { params }),
  renew: (data) => request.post('/ledger/renew', data),
  terminate: (data) => request.post('/ledger/terminate', data),
  blacklist: (data) => request.post('/ledger/blacklist', data),
  exportLedger: (params) =>
    request.get('/ledger/export', { params, responseType: 'blob' })
}

// ==================== 预警与台账 ====================
export const warnings = {
  getList: (params) => request.get('/warnings', { params }),
  getLedger: (params) => request.get('/warnings/ledger', { params }),
  exportLedger: (params) =>
    request.get('/warnings/ledger/export', { params, responseType: 'blob' })
}

// ==================== 数据统计 ====================
export const stats = {
  getOverview: () => request.get('/stats/overview'),
  getByCategory: (params) => request.get('/stats/by-category', { params }),
  getByLevel: (params) => request.get('/stats/by-level', { params }),
  getByTime: (params) => request.get('/stats/by-time', { params }),
  getRanking: (params) => request.get('/stats/ranking', { params }),
  exportStats: (params) =>
    request.get('/stats/export', { params, responseType: 'blob' })
}

// ==================== 系统设置 ====================
export const settings = {
  getAll: () => request.get('/settings'),
  update: (data) => request.put('/settings', data),
  backup: () => request.get('/settings/backup', { responseType: 'blob' }),
  getLogs: (params) => request.get('/settings/logs', { params })
}
