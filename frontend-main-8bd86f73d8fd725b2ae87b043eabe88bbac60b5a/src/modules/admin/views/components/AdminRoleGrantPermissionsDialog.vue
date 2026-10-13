<template>
  <el-dialog
    v-model="visible"
    class="admin-dialog"
    :title="`授权：${role?.name ?? ''}`"
    width="560px"
    destroy-on-close
  >
    <el-form class="admin-form" label-position="top">
      <el-form-item label="权限">
        <el-checkbox-group v-model="permissionCodes" class="admin-roles__checks">
          <el-checkbox
            v-for="item in permissions"
            :key="item.code"
            :label="item.code"
            :value="item.code"
          >
            <span class="admin-roles__perm-name">{{ item.name }}</span>
            <span class="admin-roles__perm-code">{{ item.code }}</span>
          </el-checkbox>
        </el-checkbox-group>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { grantAdminRolePermissionsApi } from "../../api/role";
import type { AdminPermission, AdminRole } from "../../types";

const props = defineProps<{
  role: AdminRole | null;
  permissions: AdminPermission[];
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const permissionCodes = ref<string[]>([]);

watch(visible, (open) => {
  if (!open) return;
  permissionCodes.value = [];
});

async function handleSubmit() {
  if (!props.role) return;

  submitting.value = true;
  try {
    const result = await grantAdminRolePermissionsApi(props.role.code, permissionCodes.value);
    ElMessage.success(`权限已更新（${result.permission_codes.length} 项）`);
    visible.value = false;
    emit("success");
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped lang="scss">
@use "../../styles/shared";

.admin-roles__checks {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
  max-height: 420px;
  padding: 4px 2px;
  overflow: auto;
}

.admin-roles__perm-name {
  margin-right: 8px;
  color: var(--text-primary);
}

.admin-roles__perm-code {
  font-size: 12px;
  color: var(--text-tertiary);
}
</style>
