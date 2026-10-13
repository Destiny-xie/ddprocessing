<template>
  <AdminListPage
    ref="listPageRef"
    paginated
    title="角色权限"
    description="查看角色并为角色授予后台权限"
    :query-key="adminKeys.roles()"
    :fetcher="fetchRoles"
  >
    <template #actions>
      <el-button
        v-if="hasPermission('admin.role.create')"
        type="primary"
        @click="createVisible = true"
      >
        新建角色
      </el-button>
    </template>

    <template #default="{ data, tableHeight }">
      <el-table :data="data" :height="tableHeight" stripe>
        <el-table-column prop="code" label="角色编码" min-width="140" />
        <el-table-column prop="name" label="名称" min-width="120" />
        <el-table-column prop="platform" label="平台" width="100" />
        <el-table-column prop="role_scope" label="范围" width="100" />
        <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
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
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="hasPermission('admin.role.update')"
              link
              type="primary"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              v-if="hasPermission('admin.role.grant_permissions')"
              link
              type="primary"
              @click="openGrantDialog(row)"
            >
              授权
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>
  </AdminListPage>

  <AdminRoleCreateDialog v-model="createVisible" @success="refreshList" />
  <AdminRoleEditDialog v-model="editVisible" :role="currentRole" @success="refreshList" />
  <AdminRoleGrantPermissionsDialog
    v-model="grantVisible"
    :role="currentRole"
    :permissions="permissions"
    @success="refreshList"
  />
</template>

<script setup lang="ts">
/** 角色列表 + 权限勾选授权 + 创建/编辑，对接 §12.2 */
import { onMounted, ref, useTemplateRef } from "vue";
import AdminListPage from "../components/AdminListPage.vue";
import AdminRoleCreateDialog from "./components/AdminRoleCreateDialog.vue";
import AdminRoleEditDialog from "./components/AdminRoleEditDialog.vue";
import AdminRoleGrantPermissionsDialog from "./components/AdminRoleGrantPermissionsDialog.vue";
import { fetchAdminPermissionListApi, fetchAdminRoleListApi } from "../api/role";
import { usePermission } from "@/composables/usePermission";
import { adminKeys } from "@/query/keys";
import type { AdminListFetchParams, AdminPermission, AdminRole } from "../types";

const { hasPermission } = usePermission();

const listPageRef = useTemplateRef("listPageRef");
const permissions = ref<AdminPermission[]>([]);
const currentRole = ref<AdminRole | null>(null);

const createVisible = ref(false);
const editVisible = ref(false);
const grantVisible = ref(false);

function fetchRoles({ pageNumber, pageSize }: AdminListFetchParams) {
  return fetchAdminRoleListApi({ pageNumber, pageSize });
}

async function refreshList() {
  await listPageRef.value?.refresh();
}

function openEditDialog(row: AdminRole) {
  currentRole.value = row;
  editVisible.value = true;
}

function openGrantDialog(row: AdminRole) {
  currentRole.value = row;
  grantVisible.value = true;
}

onMounted(async () => {
  const result = await fetchAdminPermissionListApi({ pageNumber: 1, pageSize: 100 });
  permissions.value = result.infoLists;
});
</script>
