<template>
  <div class="stats-page">
    <!-- 时间范围筛选 -->
    <el-card shadow="never" style="margin-bottom: 20px;">
      <el-form :inline="true">
        <el-form-item label="开始日期">
          <el-date-picker
            v-model="dateRange.start"
            type="date"
            placeholder="选择开始日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker
            v-model="dateRange.end"
            type="date"
            placeholder="选择结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchAllStats">
            <el-icon><Search /></el-icon>查询
          </el-button>
          <el-button type="success" @click="handleExport">
            <el-icon><Download /></el-icon>导出报表
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 统计卡片 -->
    <el-row :gutter="20" style="margin-bottom: 20px;">
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">供应商总数</div>
              <div class="stat-value">{{ overview.total_suppliers || 0 }}</div>
            </div>
            <el-icon :size="40" color="#409eff"><OfficeBuilding /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">合作中</div>
              <div class="stat-value">{{ overview.cooperating || 0 }}</div>
            </div>
            <el-icon :size="40" color="#67c23a"><Connection /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">已终止</div>
              <div class="stat-value">{{ overview.terminated || 0 }}</div>
            </div>
            <el-icon :size="40" color="#e6a23c"><CircleClose /></el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-info">
              <div class="stat-label">黑名单</div>
              <div class="stat-value">{{ overview.blacklisted || 0 }}</div>
            </div>
            <el-icon :size="40" color="#f56c6c"><Warning /></el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-bottom: 20px;">
      <!-- 按品类统计 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>按品类统计</span>
          </template>
          <el-table :data="categoryStats" stripe v-loading="categoryLoading">
            <el-table-column prop="category_name" label="品类名称" />
            <el-table-column prop="count" label="供应商数量" width="120" align="center" />
            <el-table-column prop="percentage" label="占比" width="100" align="center">
              <template #default="{ row }">
                {{ row.percentage ? row.percentage + '%' : '-' }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!categoryLoading && !categoryStats.length" description="暂无数据" />
        </el-card>
      </el-col>

      <!-- 按评级统计 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>按评级统计</span>
          </template>
          <el-table :data="levelStats" stripe v-loading="levelLoading">
            <el-table-column prop="level" label="评级" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="levelTagType(row.level)">{{ row.level }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="count" label="供应商数量" width="120" align="center" />
            <el-table-column prop="percentage" label="占比" width="100" align="center">
              <template #default="{ row }">
                {{ row.percentage ? row.percentage + '%' : '-' }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!levelLoading && !levelStats.length" description="暂无数据" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 供货占比排行 -->
    <el-card shadow="hover">
      <template #header>
        <span>供货占比排行</span>
      </template>
      <el-table :data="rankingList" stripe v-loading="rankingLoading">
        <el-table-column type="index" label="排名" width="70" align="center" />
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="category_name" label="品类" width="120" />
        <el-table-column prop="cooperation_count" label="合作次数" width="100" align="center" />
        <el-table-column prop="total_amount" label="合作金额(万元)" width="140" align="center" />
        <el-table-column prop="average_score" label="平均评分" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="scoreTagType(row.average_score)">{{ row.average_score?.toFixed(1) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!rankingLoading && !rankingList.length" description="暂无数据" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { stats } from '../api'

const categoryLoading = ref(false)
const levelLoading = ref(false)
const rankingLoading = ref(false)

const overview = ref({})
const categoryStats = ref([])
const levelStats = ref([])
const rankingList = ref([])

const dateRange = reactive({
  start: '',
  end: ''
})

const levelTagType = (level) => {
  const map = { '优秀': 'success', '良好': '', '一般': 'warning', '较差': 'danger' }
  return map[level] || 'info'
}

const scoreTagType = (score) => {
  if (score >= 8) return 'success'
  if (score >= 6) return ''
  if (score >= 4) return 'warning'
  return 'danger'
}

const fetchAllStats = async () => {
  const params = {}
  if (dateRange.start) params.start_date = dateRange.start
  if (dateRange.end) params.end_date = dateRange.end

  fetchOverview(params)
  fetchCategoryStats(params)
  fetchLevelStats(params)
  fetchRanking(params)
}

const fetchOverview = async (params) => {
  try {
    const res = await stats.getOverview(params)
    overview.value = res
  } catch {
    // 错误已在拦截器中处理
  }
}

const fetchCategoryStats = async (params) => {
  categoryLoading.value = true
  try {
    const res = await stats.getByCategory(params)
    categoryStats.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    categoryLoading.value = false
  }
}

const fetchLevelStats = async (params) => {
  levelLoading.value = true
  try {
    const res = await stats.getByLevel(params)
    levelStats.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    levelLoading.value = false
  }
}

const fetchRanking = async (params) => {
  rankingLoading.value = true
  try {
    const res = await stats.getRanking(params)
    rankingList.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    rankingLoading.value = false
  }
}

const handleExport = async () => {
  try {
    const params = {}
    if (dateRange.start) params.start_date = dateRange.start
    if (dateRange.end) params.end_date = dateRange.end
    const res = await stats.exportStats(params)
    downloadBlob(res, '数据统计报表.xlsx')
    ElMessage.success('导出成功')
  } catch {
    // 错误已在拦截器中处理
  }
}

const downloadBlob = (blob, filename) => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

onMounted(() => {
  fetchAllStats()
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
