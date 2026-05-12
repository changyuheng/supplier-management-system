<template>
  <div class="warnings-page">
    <!-- 预警列表 -->
    <el-card shadow="never" style="margin-bottom: 20px;">
      <template #header>
        <div class="card-header">
          <span>供应商预警</span>
          <el-button type="primary" @click="fetchWarnings">
            <el-icon><Refresh /></el-icon>刷新
          </el-button>
        </div>
      </template>

      <el-table :data="warningList" stripe border v-loading="warningLoading">
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="warning_type" label="预警类型" width="140" align="center">
          <template #default="{ row }">
            <el-tag :type="row.warning_type === 'low_score' ? 'danger' : 'warning'">
              {{ row.warning_type === 'low_score' ? '低评分预警' : '长期未合作预警' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="warning_detail" label="预警详情" min-width="200" show-overflow-tooltip />
        <el-table-column prop="latest_score" label="最新评分" width="100" align="center">
          <template #default="{ row }">
            <span v-if="row.latest_score">{{ row.latest_score.toFixed(1) }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="last_cooperation_date" label="最后合作日期" width="140" />
      </el-table>
      <el-empty v-if="!warningLoading && !warningList.length" description="暂无预警信息" />
    </el-card>

    <!-- 操作流水台账 -->
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>操作流水台账</span>
          <el-button type="success" @click="handleExport">
            <el-icon><Download /></el-icon>导出Excel
          </el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <el-form :inline="true" class="search-form">
        <el-form-item label="供应商名称">
          <el-input v-model="ledgerSearch.supplier_name" placeholder="请输入" clearable />
        </el-form-item>
        <el-form-item label="操作类型">
          <el-select v-model="ledgerSearch.operation_type" placeholder="全部" clearable style="width: 140px;">
            <el-option label="续约" value="renew" />
            <el-option label="终止" value="terminate" />
            <el-option label="黑名单" value="blacklist" />
            <el-option label="评估" value="evaluate" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchLedger">搜索</el-button>
          <el-button @click="resetLedgerSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="ledgerList" stripe border v-loading="ledgerLoading">
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="operation_type" label="操作类型" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="operationTagType(row.operation_type)">
              {{ operationLabel(row.operation_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="operation_detail" label="操作详情" min-width="200" show-overflow-tooltip />
        <el-table-column prop="operator_name" label="操作人" width="100" />
        <el-table-column prop="created_at" label="操作时间" width="180" />
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="ledgerPagination.page"
          v-model:page-size="ledgerPagination.page_size"
          :total="ledgerPagination.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchLedger"
          @current-change="fetchLedger"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { warnings } from '../api'

const warningLoading = ref(false)
const ledgerLoading = ref(false)
const warningList = ref([])
const ledgerList = ref([])

const ledgerSearch = reactive({
  supplier_name: '',
  operation_type: ''
})

const ledgerPagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const operationTagType = (type) => {
  const map = { renew: 'success', terminate: 'warning', blacklist: 'danger', evaluate: '' }
  return map[type] || 'info'
}

const operationLabel = (type) => {
  const map = { renew: '续约', terminate: '终止', blacklist: '黑名单', evaluate: '评估' }
  return map[type] || type
}

const fetchWarnings = async () => {
  warningLoading.value = true
  try {
    const res = await warnings.getList()
    warningList.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    warningLoading.value = false
  }
}

const fetchLedger = async () => {
  ledgerLoading.value = true
  try {
    const params = {
      page: ledgerPagination.page,
      page_size: ledgerPagination.page_size,
      ...ledgerSearch
    }
    const res = await warnings.getLedger(params)
    ledgerList.value = res.items || res.data || []
    ledgerPagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    ledgerLoading.value = false
  }
}

const resetLedgerSearch = () => {
  ledgerSearch.supplier_name = ''
  ledgerSearch.operation_type = ''
  ledgerPagination.page = 1
  fetchLedger()
}

const handleExport = async () => {
  try {
    const res = await warnings.exportLedger(ledgerSearch)
    downloadBlob(res, '操作流水台账.xlsx')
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
  fetchWarnings()
  fetchLedger()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-form {
  margin-bottom: 16px;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
