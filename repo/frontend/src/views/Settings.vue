<template>
  <div class="settings-page">
    <el-row :gutter="20">
      <!-- 修改密码 -->
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>
            <span>修改密码</span>
          </template>
          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="100px"
            style="max-width: 400px;"
          >
            <el-form-item label="当前密码" prop="old_password">
              <el-input v-model="passwordForm.old_password" type="password" show-password placeholder="请输入当前密码" />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="passwordForm.new_password" type="password" show-password placeholder="请输入新密码" />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirm_password">
              <el-input v-model="passwordForm.confirm_password" type="password" show-password placeholder="请再次输入新密码" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="passwordLoading" @click="handleChangePassword">
                修改密码
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <!-- 系统参数设置 -->
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>
            <span>系统参数设置</span>
          </template>
          <el-form
            ref="settingsFormRef"
            :model="settingsForm"
            label-width="140px"
            style="max-width: 450px;"
          >
            <el-form-item label="预警评分阈值">
              <el-input-number v-model="settingsForm.warning_score_threshold" :min="1" :max="10" />
              <span style="margin-left: 8px; color: #909399; font-size: 12px;">低于此分数触发预警</span>
            </el-form-item>
            <el-form-item label="长期未合作天数">
              <el-input-number v-model="settingsForm.inactive_days" :min="30" :max="730" />
              <span style="margin-left: 8px; color: #909399; font-size: 12px;">超过此天数触发预警</span>
            </el-form-item>
            <el-form-item label="默认分页大小">
              <el-select v-model="settingsForm.default_page_size" style="width: 120px;">
                <el-option :label="10" :value="10" />
                <el-option :label="20" :value="20" />
                <el-option :label="50" :value="50" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="settingsLoading" @click="handleSaveSettings">
                保存设置
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>

    <!-- 数据库备份 -->
    <el-card shadow="never" style="margin-top: 20px;">
      <template #header>
        <span>数据库备份</span>
      </template>
      <el-alert
        title="备份数据库将下载当前系统的完整数据快照(.db文件)，请妥善保管。"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 16px;"
      />
      <el-button type="warning" :loading="backupLoading" @click="handleBackup">
        <el-icon><Download /></el-icon>下载数据库备份
      </el-button>
    </el-card>

    <!-- 操作日志 -->
    <el-card shadow="never" style="margin-top: 20px;">
      <template #header>
        <span>操作日志</span>
      </template>
      <el-table :data="logList" stripe border v-loading="logLoading">
        <el-table-column prop="operator_name" label="操作人" width="100" />
        <el-table-column prop="action" label="操作类型" width="140" />
        <el-table-column prop="target" label="操作对象" min-width="150" show-overflow-tooltip />
        <el-table-column prop="detail" label="操作详情" min-width="200" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP地址" width="130" />
        <el-table-column prop="created_at" label="操作时间" width="180" />
      </el-table>

      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="logPagination.page"
          v-model:page-size="logPagination.page_size"
          :total="logPagination.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchLogs"
          @current-change="fetchLogs"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { auth, settings } from '../api'

const passwordFormRef = ref(null)
const settingsFormRef = ref(null)
const passwordLoading = ref(false)
const settingsLoading = ref(false)
const backupLoading = ref(false)
const logLoading = ref(false)

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const settingsForm = reactive({
  warning_score_threshold: 5,
  inactive_days: 180,
  default_page_size: 10
})

const logList = ref([])
const logPagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  old_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const handleChangePassword = async () => {
  if (!passwordFormRef.value) return
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    passwordLoading.value = true
    try {
      await auth.changePassword({
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password
      })
      ElMessage.success('密码修改成功，请重新登录')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    } catch {
      // 错误已在拦截器中处理
    } finally {
      passwordLoading.value = false
    }
  })
}

const fetchSettings = async () => {
  try {
    const res = await settings.getAll()
    if (res) {
      if (res.warning_score_threshold !== undefined) settingsForm.warning_score_threshold = res.warning_score_threshold
      if (res.inactive_days !== undefined) settingsForm.inactive_days = res.inactive_days
      if (res.default_page_size !== undefined) settingsForm.default_page_size = res.default_page_size
    }
  } catch {
    // 错误已在拦截器中处理
  }
}

const handleSaveSettings = async () => {
  settingsLoading.value = true
  try {
    await settings.update(settingsForm)
    ElMessage.success('设置保存成功')
  } catch {
    // 错误已在拦截器中处理
  } finally {
    settingsLoading.value = false
  }
}

const handleBackup = async () => {
  backupLoading.value = true
  try {
    const res = await settings.backup()
    const url = window.URL.createObjectURL(res)
    const link = document.createElement('a')
    link.href = url
    link.download = `supplier_backup_${new Date().toISOString().slice(0, 10)}.db`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('备份下载成功')
  } catch {
    // 错误已在拦截器中处理
  } finally {
    backupLoading.value = false
  }
}

const fetchLogs = async () => {
  logLoading.value = true
  try {
    const res = await settings.getLogs({
      page: logPagination.page,
      page_size: logPagination.page_size
    })
    logList.value = res.items || res.data || []
    logPagination.total = res.total || 0
  } catch {
    // 错误已在拦截器中处理
  } finally {
    logLoading.value = false
  }
}

onMounted(() => {
  fetchSettings()
  fetchLogs()
})
</script>

<style scoped>
.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
