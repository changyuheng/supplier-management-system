<template>
  <div class="categories-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>供应商分类管理</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>新增分类
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :inline="true" class="search-form">
        <el-form-item label="分类名称">
          <el-input v-model="searchName" placeholder="请输入分类名称" clearable @clear="fetchList" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchList">搜索</el-button>
        </el-form-item>
      </el-form>

      <!-- 分类列表 -->
      <el-table :data="filteredList" stripe border v-loading="loading">
        <el-table-column prop="name" label="分类名称" min-width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="80" align="center" />
        <el-table-column prop="is_active" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" align="center" fixed="right">
          <template #default="{ row, $index }">
            <el-button size="small" @click="handleMoveUp($index)" :disabled="$index === 0">
              <el-icon><Top /></el-icon>
            </el-button>
            <el-button size="small" @click="handleMoveDown($index)" :disabled="$index === filteredList.length - 1">
              <el-icon><Bottom /></el-icon>
            </el-button>
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑分类' : '新增分类'"
      width="500px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="排序" prop="sort_order">
          <el-input-number v-model="form.sort_order" :min="0" :max="999" />
        </el-form-item>
        <el-form-item label="状态" prop="is_active">
          <el-switch v-model="form.is_active" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { categories } from '../api'

const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const searchName = ref('')
const list = ref([])
const formRef = ref(null)

const form = ref({
  name: '',
  description: '',
  sort_order: 0,
  is_active: true
})

const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }]
}

const filteredList = computed(() => {
  if (!searchName.value) return list.value
  return list.value.filter(item =>
    item.name.toLowerCase().includes(searchName.value.toLowerCase())
  )
})

const fetchList = async () => {
  loading.value = true
  try {
    const res = await categories.getList()
    list.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleAdd = () => {
  isEdit.value = false
  editId.value = null
  form.value = { name: '', description: '', sort_order: 0, is_active: true }
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true
  editId.value = row.id
  form.value = { ...row }
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitLoading.value = true
    try {
      if (isEdit.value) {
        await categories.update(editId.value, form.value)
        ElMessage.success('更新成功')
      } else {
        await categories.create(form.value)
        ElMessage.success('创建成功')
      }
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
  ElMessageBox.confirm(`确定要删除分类"${row.name}"吗？`, '删除确认', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await categories.delete(row.id)
      ElMessage.success('删除成功')
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    }
  }).catch(() => {})
}

const handleMoveUp = async (index) => {
  if (index <= 0) return
  const item = filteredList.value[index]
  const prevItem = filteredList.value[index - 1]
  try {
    await categories.sort({
      item_id: item.id,
      direction: 'up'
    })
    fetchList()
  } catch {
    // 错误已在拦截器中处理
  }
}

const handleMoveDown = async (index) => {
  if (index >= filteredList.value.length - 1) return
  const item = filteredList.value[index]
  try {
    await categories.sort({
      item_id: item.id,
      direction: 'down'
    })
    fetchList()
  } catch {
    // 错误已在拦截器中处理
  }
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
</style>
