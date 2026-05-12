<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">供应商总数</div>
              <div class="stat-value">{{ overview.total_suppliers || 0 }}</div>
            </div>
            <el-icon :size="48" color="#409eff"><OfficeBuilding /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">本月新增</div>
              <div class="stat-value">{{ overview.month_new || 0 }}</div>
            </div>
            <el-icon :size="48" color="#67c23a"><Plus /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">待审批</div>
              <div class="stat-value">{{ overview.pending_approvals || 0 }}</div>
            </div>
            <el-icon :size="48" color="#e6a23c"><Clock /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">预警数量</div>
              <div class="stat-value">{{ overview.warnings || 0 }}</div>
            </div>
            <el-icon :size="48" color="#f56c6c"><Warning /></el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>供应商分类分布</span>
          </template>
          <el-table :data="overview.category_stats || []" stripe>
            <el-table-column prop="category_name" label="分类名称" />
            <el-table-column prop="count" label="供应商数量" width="120" align="center" />
          </el-table>
          <el-empty v-if="!overview.category_stats?.length" description="暂无数据" />
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>供应商评级分布</span>
          </template>
          <el-table :data="overview.level_stats || []" stripe>
            <el-table-column prop="level" label="评级" width="120" align="center">
              <template #default="{ row }">
                <el-tag :type="levelTagType(row.level)">{{ row.level }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="count" label="供应商数量" width="120" align="center" />
          </el-table>
          <el-empty v-if="!overview.level_stats?.length" description="暂无数据" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <span>最近合作申请</span>
          </template>
          <el-table :data="recentApplications" stripe>
            <el-table-column prop="supplier_name" label="供应商名称" />
            <el-table-column prop="cooperation_need" label="合作需求" show-overflow-tooltip />
            <el-table-column prop="status" label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="申请时间" width="180" />
          </el-table>
          <el-empty v-if="!recentApplications.length" description="暂无数据" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { stats, applications } from '../api'

const overview = ref({})
const recentApplications = ref([])

const levelTagType = (level) => {
  const map = { '优秀': 'success', '良好': '', '一般': 'warning', '较差': 'danger' }
  return map[level] || 'info'
}

const statusTagType = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger' }
  return map[status] || 'info'
}

const statusLabel = (status) => {
  const map = { pending: '待审批', approved: '已通过', rejected: '已驳回' }
  return map[status] || status
}

const fetchOverview = async () => {
  try {
    const res = await stats.getOverview()
    overview.value = res
  } catch {
    // 错误已在拦截器中处理
  }
}

const fetchRecentApplications = async () => {
  try {
    const res = await applications.getList({ page: 1, page_size: 5 })
    recentApplications.value = res.items || res.data || []
  } catch {
    // 错误已在拦截器中处理
  }
}

onMounted(() => {
  fetchOverview()
  fetchRecentApplications()
})
</script>

<style scoped>
.stat-card {
  margin-bottom: 10px;
}

.stat-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-info {
  flex: 1;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}
</style>
