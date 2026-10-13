<template>
  <el-dialog v-model="visible" class="admin-dialog" title="授权角色" width="420px" destroy-on-close>
    <el-form class="admin-form" label-position="top">
      <el-form-item label="角色">
        <el-select v-model="roleCodes" multiple class="admin-page__w-full" placeholder="选择角色">
          <el-option v-for="role in roles" :key="role.code" :label="role.name" :value="role.code" />
        </el-select>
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
import { grantAdminUserRolesApi } from "../../api/user";
import type { AdminRole, AdminUser } from "../../types";

const props = defineProps<{
  user: AdminUser | null;
  roles: AdminRole[];
}>();

const visible = defineModel<boolean>({ required: true });
const emit = defineEmits<{ success: [] }>();

const submitting = ref(false);
const roleCodes = ref<string[]>([]);

watch(visible, (open) => {
  if (!open) return;
  roleCodes.value = [];
});

async function handleSubmit() {
  if (!props.user) return;

  submitting.value = true;
  try {
    const result = await grantAdminUserRolesApi(props.user.id, roleCodes.value);
    ElMessage.success(`角色已更新：${result.role_codes.join(", ") || "无"}`);
    visible.value = false;
    emit("success");
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped lang="scss">
@use "../../styles/shared";
</style>
