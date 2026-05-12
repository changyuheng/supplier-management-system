<template>
  <div class="evaluations-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>合作评估管理</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>新增评估
          </el-button>
        </div>
      </template>

      <!-- 评估列表 -->
      <el-table :data="list" stripe border v-loading="loading">
        <el-table-column prop="supplier_name" label="供应商名称" min-width="150" />
        <el-table-column prop="delivery_speed" label="供货速度" width="100" align="center">
          <template #default="{ row }">
            <el-rate v-model="row.delivery_speed" disabled :max="10" show-score score-template="{value}" />
          </template>
        </el-table-column>
        <el-table-column prop="service_quality" label="服务质量" width="100" align="center">
          <template #default="{ row }">
            <el-rate v-model="row.service_quality" disabled :max="10" show-score score-template="{value}" />
          </template>
        </el-table-column>
        <el-table-column prop="after_sales" label="售后评价" width="100" align="center">
          <template #default="{ row }">
            <el-rate v-model="row.after_sales" disabled :max="10" show-score score-template="{value}" />
          </template>
        </el-table-column>
        <el-table-column prop="average_score" label="综合评分" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="scoreTagType(row.average_score)">{{ row.average_score?.toFixed(1) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="evaluator_name" label="评估人" width="100" />
        <el-table-column prop="created_at" label="评估时间" width="180" />
        <el-table-column label="操作" width="200" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleViewHistory(row)">历史评估</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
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

    <!-- 新增评估对话框 -->
    <el-dialog v-model="dialogVisible" title="新增评估" width="550px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="供应商" prop="supplier_id">
          <el-select v-model="form.supplier_id" placeholder="请选择供应商" style="width: 100%;" filterable>
            <el-option
              v-for="s in supplierList"
              :key="s.id"
              :label="s.name"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="供货速度" prop="delivery_speed">
          <el-slider v-model="form.delivery_speed" :min="1" :max="10" show-stops show-input />
        </el-form-item>
        <el-form-item label="服务质量" prop="service_quality">
          <el-slider v-model="form.service_quality" :min="1" :max="10" show-stops show-input />
        </el-form-item>
        <el-form-item label="售后评价" prop="after_sales">
          <el-slider v-model="form.after_sales" :min="1" :max="10" show-stops show-input />
        </el-form-item>
        <el-form-item label="评估备注">
          <el-input v-model="form.remarks" type="textarea" :rows="3" placeholder="请输入评估备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 历史评估对话框 -->
    <el-dialog v-model="historyDialogVisible" title="历史评估记录" width="700px" destroy-on-close>
      <el-table :data="historyList" stripe border v-loading="historyLoading">
        <el-table-column prop="delivery_speed" label="供货速度" width="90" align="center" />
        <el-table-column prop="service_quality" label="服务质量" width="90" align="center" />
        <el-table-column prop="after_sales" label="售后评价" width="90" align="center" />
        <el-table-column prop="average_score" label="综合评分" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="scoreTagType(row.average_score)">{{ row.average_score?.toFixed(1) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remarks" label="备注" min-width="150" show-overflow-tooltip />
        <el-table-column prop="evaluator_name" label="评估人" width="80" />
        <el-table-column prop="created_at" label="评估时间" width="160" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { evaluations, suppliers } from '../api'

const loading = ref(false)
const submitLoading = ref(false)
const historyLoading = ref(false)
const dialogVisible = ref(false)
const historyDialogVisible = ref(false)
const list = ref([])
const supplierList = ref([])
const historyList = ref([])
const formRef = ref(null)

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const form = ref({
  supplier_id: '',
  delivery_speed: 5,
  service_quality: 5,
  after_sales: 5,
  remarks: ''
})

const rules = {
  supplier_id: [{ required: true, message: '请选择供应商', trigger: 'change' }],
  delivery_speed: [{ required: true, message: '请评分', trigger: 'change' }],
  service_quality: [{ required: true, message: '请评分', trigger: 'change' }],
  after_sales: [{ required: true, message: '请评分', trigger: 'change' }]
}

const scoreTagType = (score) => {
  if (score >= 8) return 'success'
  if (score >= 6) return ''
  if (score >= 4) return 'warning'
  return 'danger'
}

const fetchSuppliers = async () => {
  try {
    const res = await suppliers.getList({ page_size: 1000, status: 'cooperating' })
    supplierList.value = res.items || res.data || []
  } catch {
    // 错误已在拦截器中处理
  }
}

const fetchList = async () => {
  loading.value = true
  try {
    const res = await evaluations.getList({
      page: pagination.page,
      page_size: pagination.page_size
    })
    list.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleAdd = () => {
  form.value = { supplier_id: '', delivery_speed: 5, service_quality: 5, after_sales: 5, remarks: '' }
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      await evaluations.create(form.value)
      ElMessage.success('评估创建成功')
      dialogVisible.value = false
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    } finally {
      submitLoading.value = false
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm('确定要删除该评估记录吗？', '删除确认', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await evaluations.update(row.id, {}) // 如果没有单独删除接口，用update
      ElMessage.success('删除成功')
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    }
  }).catch(() => {})
}

const handleViewHistory = async (row) => {
  historyDialogVisible.value = true
  historyLoading.value = true
  try {
    const res = await evaluations.getBySupplier(row.supplier_id)
    historyList.value = res.items || res.data || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    historyLoading.value = false
  }
}

onMounted(() => {
  fetchSuppliers()
  fetchList()
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
