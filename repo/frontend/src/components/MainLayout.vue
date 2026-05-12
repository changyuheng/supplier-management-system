<template>
  <el-container class="layout-container">
    <!-- 左侧菜单 -->
    <el-aside :width="isCollapse ? '64px' : '220px'" class="aside">
      <div class="logo">
        <el-icon :size="24"><OfficeBuilding /></el-icon>
        <span v-show="!isCollapse" class="logo-text">供应商管理系统</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
      >
        <template v-for="item in menuList" :key="item.path">
          <el-menu-item :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <!-- 顶部导航栏 -->
      <el-header class="header">
        <div class="header-left">
          <el-icon
            class="collapse-btn"
            :size="20"
            @click="isCollapse = !isCollapse"
          >
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentRoute.meta.title !== '仪表盘'">
              {{ currentRoute.meta.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-icon><User /></el-icon>
              <span class="username">{{ user?.username || '用户' }}</span>
              <span class="role-tag">{{ roleLabel }}</span>
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="settings">
                  <el-icon><Setting /></el-icon>系统设置
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()

const isCollapse = ref(false)

// 当前用户信息
const user = ref(null)
try {
  const userStr = localStorage.getItem('user')
  user.value = userStr ? JSON.parse(userStr) : null
} catch {
  user.value = null
}

// 角色标签
const roleLabel = computed(() => {
  const roleMap = {
    admin: '管理员',
    supervisor: '主管',
    buyer: '采购员'
  }
  return roleMap[user.value?.role] || '未知'
})

// 当前路由
const currentRoute = computed(() => route)
const activeMenu = computed(() => route.path)

// 菜单列表 - 根据角色过滤
const allMenus = [
  { path: '/dashboard', title: '仪表盘', icon: 'Odometer', roles: ['admin', 'supervisor', 'buyer'] },
  { path: '/categories', title: '供应商分类管理', icon: 'Menu', roles: ['admin', 'supervisor'] },
  { path: '/suppliers', title: '供应商档案管理', icon: 'OfficeBuilding', roles: ['admin', 'supervisor'] },
  { path: '/applications', title: '合作申请管理', icon: 'DocumentAdd', roles: ['admin', 'supervisor', 'buyer'] },
  { path: '/approvals', title: '合作审批管理', icon: 'Select', roles: ['admin', 'supervisor'] },
  { path: '/evaluations', title: '合作评估管理', icon: 'Star', roles: ['admin', 'supervisor'] },
  { path: '/ledger', title: '合作终止/续约管理', icon: 'Notebook', roles: ['admin', 'supervisor'] },
  { path: '/warnings', title: '供应商预警与台账', icon: 'Warning', roles: ['admin', 'supervisor'] },
  { path: '/stats', title: '数据统计查询', icon: 'DataAnalysis', roles: ['admin', 'supervisor', 'buyer'] },
  { path: '/settings', title: '系统基础设置', icon: 'Setting', roles: ['admin'] }
]

const menuList = computed(() => {
  const role = user.value?.role
  if (!role) return []
  return allMenus.filter(item => item.roles.includes(role))
})

// 下拉菜单命令处理
const handleCommand = (command) => {
  if (command === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.success('已退出登录')
      router.push('/login')
    }).catch(() => {})
  } else if (command === 'settings') {
    router.push('/settings')
  }
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.aside {
  background-color: #304156;
  transition: width 0.3s;
  overflow: hidden;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  gap: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.logo-text {
  white-space: nowrap;
  overflow: hidden;
}

.el-menu {
  border-right: none;
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.collapse-btn {
  cursor: pointer;
  color: #606266;
}

.collapse-btn:hover {
  color: #409eff;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #606266;
  font-size: 14px;
}

.user-info:hover {
  color: #409eff;
}

.username {
  font-weight: 500;
}

.role-tag {
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 4px;
  background-color: #ecf5ff;
  color: #409eff;
}

.main-content {
  background-color: #f0f2f5;
  padding: 20px;
  overflow-y: auto;
}
</style>
