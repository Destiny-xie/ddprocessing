<template>
  <AdminListPage
    ref="listPageRef"
    paginated
    title="用户管理"
    description="创建账号、禁用用户、分配角色"
    :query-key="adminKeys.users()"
    :fetcher="fetchUsers"
  >
    <template #actions>
      <el-button
        v-if="hasPermission('admin.user.create')"
        type="primary"
        @click="createVisible = true"
      >
        新建用户
      </el-button>
    </template>

    <template #default="{ data, tableHeight }">
      <el-table :data="data" :height="tableHeight" stripe>
        <el-table-column prop="username" label="账号" min-width="120" />
        <el-table-column prop="display_name" label="显示名" min-width="120" />
        <el-table-column prop="email" label="邮箱" min-width="160" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'active' ? 'success' : 'info'"
              size="small"
              effect="light"
            >
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最近登录" min-width="170">
          <template #default="{ row }">
            {{ row.last_login_at ? formatTime(row.last_login_at) : "—" }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="hasPermission('admin.user.update')"
              link
              type="primary"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              v-if="hasPermission('admin.user.grant_roles')"
              link
              type="primary"
              @click="openRoleDialog(row)"
            >
              授权
            </el-button>
            <el-button
              v-if="hasPermission('admin.user.disable') && row.status === 'active'"
              link
              type="danger"
              @click="handleDisable(row)"
            >
              禁用
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>
  </AdminListPage>

  <AdminUserCreateDialog v-model="createVisible" :roles="roles" @success="refreshList" />
  <AdminUserEditDialog v-model="editVisible" :user="currentUser" @success="refreshList" />
  <AdminUserGrantRolesDialog
    v-model="roleVisible"
    :user="currentUser"
    :roles="roles"
    @success="refreshList"
  />
</template>

<script setup lang="ts">
/** 用户 CRUD + 角色授权，对接 §12.1 */
import { onMounted, ref, useTemplateRef } from "vue";
import dayjs from "dayjs";
import { ElMessage, ElMessageBox } from "element-plus";
import AdminListPage from "../components/AdminListPage.vue";
import AdminUserCreateDialog from "./components/AdminUserCreateDialog.vue";
import AdminUserEditDialog from "./components/AdminUserEditDialog.vue";
import AdminUserGrantRolesDialog from "./components/AdminUserGrantRolesDialog.vue";
import { fetchAdminRoleListApi } from "../api/role";
import { disableAdminUserApi, fetchAdminUserListApi } from "../api/user";
import { usePermission } from "@/composables/usePermission";
import { adminKeys } from "@/query/keys";
import type { AdminListFetchParams, AdminRole, AdminUser } from "../types";

const { hasPermission } = usePermission();

const listPageRef = useTemplateRef("listPageRef");
const roles = ref<AdminRole[]>([]);
const currentUser = ref<AdminUser | null>(null);

const createVisible = ref(false);
const editVisible = ref(false);
const roleVisible = ref(false);

function formatTime(value: string) {
  return dayjs(value).format("YYYY-MM-DD HH:mm:ss");
}

function fetchUsers({ pageNumber, pageSize }: AdminListFetchParams) {
  return fetchAdminUserListApi({ pageNumber, pageSize });
}

async function refreshList() {
  await listPageRef.value?.refresh();
}

function openEditDialog(row: AdminUser) {
  currentUser.value = row;
  editVisible.value = true;
}

function openRoleDialog(row: AdminUser) {
  currentUser.value = row;
  roleVisible.value = true;
}

async function handleDisable(row: AdminUser) {
  await ElMessageBox.confirm(`确定禁用用户「${row.username}」？`, "确认禁用", { type: "warning" });
  await disableAdminUserApi(row.id);
  ElMessage.success("用户已禁用");
  await refreshList();
}

onMounted(async () => {
  const result = await fetchAdminRoleListApi({ pageNumber: 1, pageSize: 100 });
  roles.value = result.infoLists;
});
</script>

<style scoped lang="scss">
@use "../styles/shared";
</style>
