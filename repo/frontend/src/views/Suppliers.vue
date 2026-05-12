<template>
  <div class="suppliers-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>供应商档案管理</span>
          <el-button type="primary" @click="handleAdd">
            <el-icon><Plus /></el-icon>新增供应商
          </el-button>
        </div>
      </template>

      <!-- 搜索栏 -->
      <el-form :inline="true" class="search-form">
        <el-form-item label="供应商名称">
          <el-input v-model="searchParams.name" placeholder="请输入名称" clearable />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="searchParams.category_id" placeholder="全部" clearable style="width: 160px;">
            <el-option v-for="cat in categoryList" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="合作状态">
          <el-select v-model="searchParams.status" placeholder="全部" clearable style="width: 140px;">
            <el-option label="潜在" value="potential" />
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

      <!-- 供应商列表 -->
      <el-table :data="list" stripe border v-loading="loading">
        <el-table-column prop="name" label="供应商名称" min-width="150" />
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="contact_person" label="联系人" width="100" />
        <el-table-column prop="contact_phone" label="联系电话" width="130" />
        <el-table-column prop="address" label="地址" min-width="180" show-overflow-tooltip />
        <el-table-column prop="status" label="合作状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="license_path" label="营业执照" width="100" align="center">
          <template #default="{ row }">
            <el-button v-if="row.license_path" size="small" type="primary" link @click="handleViewLicense(row)">
              查看
            </el-button>
            <span v-else style="color: #c0c4cc;">未上传</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="260" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" @click="handleUploadLicense(row)">上传执照</el-button>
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

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑供应商' : '新增供应商'"
      width="650px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="供应商名称" prop="name">
              <el-input v-model="form.name" placeholder="请输入供应商名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="分类" prop="category_id">
              <el-select v-model="form.category_id" placeholder="请选择分类" style="width: 100%;">
                <el-option v-for="cat in categoryList" :key="cat.id" :label="cat.name" :value="cat.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contact_person">
              <el-input v-model="form.contact_person" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="contact_phone">
              <el-input v-model="form.contact_phone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" placeholder="请输入地址" />
        </el-form-item>
        <el-form-item label="合作状态" prop="status">
          <el-select v-model="form.status" placeholder="请选择状态" style="width: 100%;">
            <el-option label="潜在" value="potential" />
            <el-option label="合作中" value="cooperating" />
            <el-option label="已终止" value="terminated" />
            <el-option label="黑名单" value="blacklisted" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remarks" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 上传营业执照对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传营业执照" width="450px" destroy-on-close>
      <el-upload
        ref="uploadRef"
        :action="`/api/suppliers/${uploadSupplierId}/upload`"
        :headers="uploadHeaders"
        name="file"
        :limit="1"
        :on-success="handleUploadSuccess"
        :on-error="handleUploadError"
        :before-upload="beforeUpload"
        accept=".jpg,.jpeg,.png,.pdf"
      >
        <el-button type="primary">选择文件</el-button>
        <template #tip>
          <div class="el-upload__tip">支持 jpg/png/pdf 格式，文件大小不超过 5MB</div>
        </template>
      </el-upload>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { suppliers, categories } from '../api'

const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const uploadDialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const list = ref([])
const categoryList = ref([])
const uploadSupplierId = ref(null)
const formRef = ref(null)

const searchParams = reactive({
  name: '',
  category_id: '',
  status: ''
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const form = ref({
  name: '',
  category_id: '',
  contact_person: '',
  contact_phone: '',
  email: '',
  address: '',
  status: 'potential',
  remarks: ''
})

const rules = {
  name: [{ required: true, message: '请输入供应商名称', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  contact_person: [{ required: true, message: '请输入联系人', trigger: 'blur' }],
  contact_phone: [{ required: true, message: '请输入联系电话', trigger: 'blur' }],
  status: [{ required: true, message: '请选择合作状态', trigger: 'change' }]
}

const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return token ? { Authorization: `Bearer ${token}` } : {}
})

const statusTagType = (status) => {
  const map = { potential: 'info', cooperating: 'success', terminated: 'warning', blacklisted: 'danger' }
  return map[status] || 'info'
}

const statusLabel = (status) => {
  const map = { potential: '潜在', cooperating: '合作中', terminated: '已终止', blacklisted: '黑名单' }
  return map[status] || status
}

const fetchCategories = async () => {
  try {
    const res = await categories.getList()
    categoryList.value = res.items || res.data || res || []
  } catch {
    // 错误已在拦截器中处理
  }
}

const fetchList = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      ...searchParams
    }
    const res = await suppliers.getList(params)
    list.value = res.items || res.data || []
    pagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchParams.name = ''
  searchParams.category_id = ''
  searchParams.status = ''
  pagination.page = 1
  fetchList()
}

const handleAdd = () => {
  isEdit.value = false
  editId.value = null
  form.value = {
    name: '', category_id: '', contact_person: '', contact_phone: '',
    email: '', address: '', status: 'potential', remarks: ''
  }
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
        await suppliers.update(editId.value, form.value)
        ElMessage.success('更新成功')
      } else {
        await suppliers.create(form.value)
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
  ElMessageBox.confirm(`确定要删除供应商"${row.name}"吗？`, '删除确认', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await suppliers.delete(row.id)
      ElMessage.success('删除成功')
      fetchList()
    } catch {
      // 错误已在拦截器中处理
    }
  }).catch(() => {})
}

const handleUploadLicense = (row) => {
  uploadSupplierId.value = row.id
  uploadDialogVisible.value = true
}

const beforeUpload = (file) => {
  const isLt5M = file.size / 1024 / 1024 < 5
  if (!isLt5M) {
    ElMessage.error('文件大小不能超过 5MB')
    return false
  }
  return true
}

const handleUploadSuccess = () => {
  ElMessage.success('上传成功')
  uploadDialogVisible.value = false
  fetchList()
}

const handleUploadError = () => {
  ElMessage.error('上传失败')
}

const handleViewLicense = (row) => {
  if (row.license_path) {
    window.open(row.license_path.startsWith('http') ? row.license_path : row.license_path, '_blank')
  }
}

onMounted(() => {
  fetchCategories()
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
