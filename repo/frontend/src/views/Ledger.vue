<template>
  <div class="ledger-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>合作终止/续约管理</span>
          <el-button type="success" @click="handleExport">
            <el-icon><Download /></el-icon>导出Excel
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :inline="true" class="search-form">
        <el-form-item label="供应商名称">
          <el-input v-model="searchName" placeholder="请输入供应商名称" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchStatus" placeholder="全部" clearable style="width: 140px;">
            <el-option label="合作中" value="cooperating" />
            <el-option label="已终止" value="terminated" />
            <el-option label="黑名单" value="blacklisted" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchList">搜索</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- 台账列表 -->
      <el-table :data="list" stripe border v-loading="loading">
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="cooperation_start" label="合作开始日期" width="130" />
        <el-table-column prop="cooperation_end" label="合作结束日期" width="130" />
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="terminate_reason" label="终止原因" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.terminate_reason || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="blacklist_reason" label="黑名单原因" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.blacklist_reason || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="180" />
        <el-table-column label="操作" width="240" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'cooperating'"
              size="small"
              type="success"
              @click="handleRenew(row)"
            >续约</el-button>
            <el-button
              v-if="row.status === 'cooperating'"
              size="small"
              type="warning"
              @click="handleTerminate(row)"
            >终止</el-button>
            <el-button
              v-if="row.status !== 'blacklisted'"
              size="small"
              type="danger"
              @click="handleBlacklist(row)"
            >黑名单</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchList"
          @current-change="fetchList"
        />
      </div>
    </el-card>

    <!-- 续约对话框 -->
    <el-dialog v-model="renewDialogVisible" title="续约登记" width="450px" destroy-on-close>
      <el-form ref="renewFormRef" :model="renewForm" :rules="renewRules" label-width="100px">
        <el-form-item label="续约开始日期" prop="cooperation_start">
          <el-date-picker
            v-model="renewForm.cooperation_start"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="续约结束日期" prop="cooperation_end">
          <el-date-picker
            v-model="renewForm.cooperation_end"
            type="date"
            placeholder="选择日期"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="renewForm.remarks" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renewDialogVisible = false">取消</el-button>
        <el-button type="success" :loading="submitLoading" @click="submitRenew">确定续约</el-button>
      </template>
    </el-dialog>

    <!-- 终止对话框 -->
    <el-dialog v-model="terminateDialogVisible" title="终止合作" width="450px" destroy-on-close>
      <el-form ref="terminateFormRef" :model="terminateForm" :rules="terminateRules" label-width="100px">
        <el-form-item label="终止原因" prop="terminate_reason">
          <el-input v-model="terminateForm.terminate_reason" type="textarea" :rows="4" placeholder="请输入终止原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="terminateDialogVisible = false">取消</el-button>
        <el-button type="warning" :loading="submitLoading" @click="submitTerminate">确定终止</el-button>
      </template>
    </el-dialog>

    <!-- 黑名单对话框 -->
    <el-dialog v-model="blacklistDialogVisible" title="录入黑名单" width="450px" destroy-on-close>
      <el-form ref="blacklistFormRef" :model="blacklistForm" :rules="blacklistRules" label-width="100px">
        <el-form-item label="黑名单原因" prop="blacklist_reason">
          <el-input v-model="blacklistForm.blacklist_reason" type="textarea" :rows="4" placeholder="请输入录入黑名单的原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="blacklistDialogVisible = false">取消</el-button>
        <el-button type="danger" :loading="submitLoading" @click="submitBlacklist">确定录入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ledger } from '../api'

const loading = ref(false)
const submitLoading = ref(false)
const renewDialogVisible = ref(false)
const terminateDialogVisible = ref(false)
const blacklistDialogVisible = ref(false)
const searchName = ref('')
const searchStatus = ref('')
const list = ref([])
const currentRow = ref(null)
const renewFormRef = ref(null)
const terminateFormRef = ref(null)
const blacklistFormRef = ref(null)

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const renewForm = reactive({
  cooperation_start: '',
  cooperation_end: '',
  remarks: ''
})

const terminateForm = reactive({
  terminate_reason: ''
})

const blacklistForm = reactive({
  blacklist_reason: ''
})

const renewRules = {
  cooperation_start: [{ required: true, message: '请选择开始日期', trigger: 'change' }],
  cooperation_end: [{ required: true, message: '请选择结束日期', trigger: 'change' }]
}

const terminateRules = {
  terminate_reason: [{ required: true, message: '请输入终止原因', trigger: 'blur' }]
}

const blacklistRules = {
  blacklist_reason: [{ required: true, message: '请输入黑名单原因', trigger: 'blur' }]
}

const statusTagType = (status) => {
  const map = { cooperating: 'success', terminated: 'warning', blacklisted: 'danger' }
  return map[status] || 'info'
}

const statusLabel = (status) => {
  const map = { cooperating: '合作中', terminated: '已终止', blacklisted: '黑名单' }
  return map[status] || status
}

const fetchList = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size
    }
    if (searchName.value) params.name = searchName.value
    if (searchStatus.value) params.status = searchStatus.value
    const res = await ledger.getList(params)
    list.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchName.value = ''
  searchStatus.value = ''
  pagination.page = 1
  fetchList()
}

const handleRenew = (row) => {
  currentRow.value = row
  renewForm.cooperation_start = ''
  renewForm.cooperation_end = ''
  renewForm.remarks = ''
  renewDialogVisible.value = true
}

const submitRenew = async () => {
  if (!renewFormRef.value) return
  await renewFormRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await ledger.renew({ supplier_id: currentRow.value.id, ...renewForm })
      ElMessage.success('续约成功')
      renewDialogVisible.value = false
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    } finally {
      submitLoading.value = false
    }
  })
}

const handleTerminate = (row) => {
  currentRow.value = row
  terminateForm.terminate_reason = ''
  terminateDialogVisible.value = true
}

const submitTerminate = async () => {
  if (!terminateFormRef.value) return
  await terminateFormRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await ledger.terminate({ supplier_id: currentRow.value.id, ...terminateForm })
      ElMessage.success('已终止合作')
      terminateDialogVisible.value = false
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    } finally {
      submitLoading.value = false
    }
  })
}

const handleBlacklist = (row) => {
  currentRow.value = row
  blacklistForm.blacklist_reason = ''
  blacklistDialogVisible.value = true
}

const submitBlacklist = async () => {
  if (!blacklistFormRef.value) return
  await blacklistFormRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await ledger.blacklist({ supplier_id: currentRow.value.id, ...blacklistForm })
      ElMessage.success('已录入黑名单')
      blacklistDialogVisible.value = false
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    } finally {
      submitLoading.value = false
    }
  })
}

const handleExport = async () => {
  try {
    const res = await ledger.exportLedger()
    downloadBlob(res, '合作台账.xlsx')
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
  fetchList()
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
