import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { title: '登录', public: true }
  },
  {
    path: '/',
    component: () => import('../components/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('../views/Dashboard.vue'),
        meta: { title: '仪表盘', icon: 'Odometer', roles: ['admin', 'supervisor', 'buyer'] }
      },
      {
        path: 'categories',
        name: 'Categories',
        component: () => import('../views/Categories.vue'),
        meta: { title: '供应商分类管理', icon: 'Menu', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'suppliers',
        name: 'Suppliers',
        component: () => import('../views/Suppliers.vue'),
        meta: { title: '供应商档案管理', icon: 'OfficeBuilding', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'applications',
        name: 'Applications',
        component: () => import('../views/Applications.vue'),
        meta: { title: '合作申请管理', icon: 'DocumentAdd', roles: ['admin', 'supervisor', 'buyer'] }
      },
      {
        path: 'approvals',
        name: 'Approvals',
        component: () => import('../views/Approvals.vue'),
        meta: { title: '合作审批管理', icon: 'Select', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'evaluations',
        name: 'Evaluations',
        component: () => import('../views/Evaluations.vue'),
        meta: { title: '合作评估管理', icon: 'Star', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'ledger',
        name: 'Ledger',
        component: () => import('../views/Ledger.vue'),
        meta: { title: '合作终止/续约管理', icon: 'Notebook', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'warnings',
        name: 'Warnings',
        component: () => import('../views/Warnings.vue'),
        meta: { title: '供应商预警与台账', icon: 'Warning', roles: ['admin', 'supervisor'] }
      },
      {
        path: 'stats',
        name: 'Stats',
        component: () => import('../views/Stats.vue'),
        meta: { title: '数据统计查询', icon: 'DataAnalysis', roles: ['admin', 'supervisor', 'buyer'] }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('../views/Settings.vue'),
        meta: { title: '系统基础设置', icon: 'Setting', roles: ['admin'] }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title ? `${to.meta.title} - 供应商资源管理系统` : '供应商资源管理系统'

  const token = localStorage.getItem('token')
  const userStr = localStorage.getItem('user')
  let user = null
  try {
    user = userStr ? JSON.parse(userStr) : null
  } catch {
    user = null
  }

  // 公开页面直接放行
  if (to.meta.public) {
    if (token && to.path === '/login') {
      next('/dashboard')
    } else {
      next()
    }
    return
  }

  // 未登录跳转登录页
  if (!token || !user) {
    next('/login')
    return
  }

  // 角色权限控制
  const requiredRoles = to.meta.roles
  if (requiredRoles && !requiredRoles.includes(user.role)) {
    next('/dashboard')
    return
  }

  next()
})

export default router
