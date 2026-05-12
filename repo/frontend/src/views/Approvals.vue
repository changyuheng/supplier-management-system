<template>
  <div class="approvals-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>合作审批管理</span>
        </div>
      </template>

      <!-- 状态筛选 -->
      <el-form :inline="true" class="search-form">
        <el-form-item label="审批状态">
          <el-select v-model="searchStatus" placeholder="全部" clearable style="width: 140px;">
            <el-option label="待审批" value="pending" />
            <el-option label="已通过" value="approved" />
            <el-option label="已驳回" value="rejected" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchList">搜索</el-button>
        </el-form-item>
      </el-form>

      <!-- 审批列表 -->
      <el-table :data="list" stripe border v-loading="loading">
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="cooperation_need" label="合作需求" min-width="200" show-overflow-tooltip />
        <el-table-column prop="budget" label="预算(万元)" width="120" align="center" />
        <el-table-column prop="cooperation_period" label="合作周期" width="120" align="center" />
        <el-table-column prop="applicant_name" label="申请人" width="100" />
        <el-table-column prop="status" label="审批状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reject_reason" label="驳回原因" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.reject_reason || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="申请时间" width="180" />
        <el-table-column label="操作" width="180" align="center" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button size="small" type="success" @click="handleApprove(row)">通过</el-button>
              <el-button size="small" type="danger" @click="handleReject(row)">驳回</el-button>
            </template>
            <span v-else style="color: #c0c4cc; font-size: 12px;">已处理</span>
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

    <!-- 驳回对话框 -->
    <el-dialog v-model="rejectDialogVisible" title="驳回申请" width="450px" destroy-on-close>
      <el-form ref="rejectFormRef" :model="rejectForm" :rules="rejectRules" label-width="80px">
        <el-form-item label="驳回原因" prop="reject_reason">
          <el-input
            v-model="rejectForm.reject_reason"
            type="textarea"
            :rows="4"
            placeholder="请输入驳回原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="danger" :loading="submitLoading" @click="submitReject">确定驳回</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { applications } from '../api'

const loading = ref(false)
const submitLoading = ref(false)
const rejectDialogVisible = ref(false)
const searchStatus = ref('')
const list = ref([])
const currentRow = ref(null)
const rejectFormRef = ref(null)

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const rejectForm = reactive({
  reject_reason: ''
})

const rejectRules = {
  reject_reason: [{ required: true, message: '请输入驳回原因', trigger: 'blur' }]
}

const statusTagType = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger' }
  return map[status] || 'info'
}

const statusLabel = (status) => {
  const map = { pending: '待审批', approved: '已通过', rejected: '已驳回' }
  return map[status] || status
}

const fetchList = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size
    }
    if (searchStatus.value) params.status = searchStatus.value
    const res = await applications.getList(params)
    list.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleApprove = (row) => {
  ElMessageBox.confirm(`确定通过"${row.supplier_name}"的合作申请吗？`, '审批确认', {
    confirmButtonText: '确定通过',
    cancelButtonText: '取消',
    type: 'success'
  }).then(async () => {
    try {
      await applications.approve(row.id, { comment: '审批通过' })
      ElMessage.success('审批通过')
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    }
  }).catch(() => {})
}

const handleReject = (row) => {
  currentRow.value = row
  rejectForm.reject_reason = ''
  rejectDialogVisible.value = true
}

const submitReject = async () => {
  if (!rejectFormRef.value) return
  await rejectFormRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await applications.reject(currentRow.value.id, {
        reject_reason: rejectForm.reject_reason
      })
      ElMessage.success('已驳回')
      rejectDialogVisible.value = false
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    } finally {
      submitLoading.value = false
    }
  })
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
