<template>
  <div class="admin-root admin-login">
    <div class="admin-login__visual">
      <div class="admin-login__visual-inner">
        <div class="admin-login__visual-logo">
          <img :src="`${baseUrl}logo.png`" alt="" />
        </div>
        <h2>运维控制台</h2>
        <p>与业务平台隔离的内部管理入口，统一账号体系、独立权限控制。</p>
      </div>
    </div>

    <div class="admin-login__form-area">
      <div class="admin-login__panel">
        <div class="admin-login__brand">
          <h1>登录后台</h1>
          <p>请使用具有管理权限的账号</p>
        </div>

        <el-form
          ref="formRef"
          class="admin-login__form"
          :model="form"
          :rules="rules"
          label-position="top"
          hide-required-asterisk
          @submit.prevent="handleLogin"
        >
          <el-form-item label="账号" prop="username">
            <el-input
              v-model="form.username"
              size="large"
              placeholder="请输入账号"
              clearable
              :prefix-icon="User"
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              size="large"
              show-password
              placeholder="请输入密码"
              :prefix-icon="Lock"
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-alert
            v-if="errorMsg"
            :title="errorMsg"
            type="error"
            show-icon
            :closable="false"
            class="admin-login__alert"
          />

          <el-button
            type="primary"
            size="large"
            class="admin-login__submit"
            :loading="loading"
            native-type="submit"
            @click="handleLogin"
          >
            登录后台
          </el-button>
        </el-form>

        <router-link to="/login" class="admin-login__portal-link">前往业务平台登录</router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 后台独立登录：共用 auth API，但无 admin.* 权限会登出并提示。
 */
import { reactive, ref, useTemplateRef } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { FormInstance, FormRules } from "element-plus";
import { Lock, User } from "@element-plus/icons-vue";
import { usePermission } from "@/composables/usePermission";
import { useUserStore } from "@/stores/user";

const baseUrl = import.meta.env.BASE_URL;
const userStore = useUserStore();
const router = useRouter();
const route = useRoute();
const { hasAdminAccess } = usePermission();
const formRef = useTemplateRef<FormInstance>("formRef");

const form = reactive({ username: "", password: "" });
const loading = ref(false);
const errorMsg = ref("");

const rules: FormRules = {
  username: [{ required: true, message: "请输入账号", trigger: ["blur", "change"] }],
  password: [{ required: true, message: "请输入密码", trigger: ["blur", "change"] }],
};

const handleLogin = async () => {
  if (loading.value) return;
  errorMsg.value = "";

  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  loading.value = true;
  try {
    await userStore.login({ ...form });
    if (!hasAdminAccess.value) {
      await userStore.logout();
      errorMsg.value = "该账号无后台管理权限";
      return;
    }
    const redirect = (route.query.redirect as string) || "/admin/dashboard";
    router.replace(redirect);
  } catch (error) {
    errorMsg.value = error instanceof Error ? error.message : "登录失败";
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped lang="scss">
@use "../styles/theme";

.admin-login {
  display: flex;
  min-height: 100dvh;
  background: var(--admin-content-bg);
}

.admin-login__visual {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 48px;
  background:
    radial-gradient(ellipse 70% 50% at 20% 20%, rgba(47, 107, 255, 0.12), transparent 55%),
    var(--gradient-hero);
  border-right: 1px solid var(--border-default);

  @media (max-width: 860px) {
    display: none;
  }
}

.admin-login__visual-inner {
  max-width: 400px;
  color: var(--text-primary);

  h2 {
    margin: 0 0 12px;
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }

  p {
    margin: 0;
    font-size: 14px;
    line-height: 1.65;
    color: var(--text-secondary);
  }
}

.admin-login__visual-logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
  margin-bottom: 28px;
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: 14px;
  box-shadow: var(--surface-shadow-sm);

  img {
    width: 30px;
    height: 30px;
  }
}

.admin-login__form-area {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
  background-color: var(--admin-content-bg);
  background-image: var(--admin-content-pattern);
  background-size: 24px 24px;
}

.admin-login__panel {
  width: 100%;
  max-width: 400px;
  padding: 36px;
  background: var(--admin-panel-bg);
  border: 1px solid var(--admin-panel-border);
  border-radius: var(--admin-panel-radius);
  box-shadow: var(--admin-panel-shadow);
}

.admin-login__brand {
  margin-bottom: 28px;

  h1 {
    margin: 0 0 6px;
    font-size: 22px;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.02em;
  }

  p {
    margin: 0;
    font-size: 13px;
    color: var(--text-tertiary);
  }
}

.admin-login__form {
  :deep(.el-form-item) {
    margin-bottom: 18px;
  }

  :deep(.el-form-item__label) {
    margin-bottom: 6px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-secondary);
  }

  :deep(.el-input__wrapper) {
    padding: 4px 12px;
    border-radius: 10px;
    box-shadow: 0 0 0 1px var(--border-default) inset;
    transition: box-shadow var(--transition-fast);

    &:hover {
      box-shadow: 0 0 0 1px var(--color-primary-border) inset;
    }

    &.is-focus {
      box-shadow: var(--input-shadow-focus);
    }
  }
}

.admin-login__alert {
  margin-bottom: 16px;
}

.admin-login__submit {
  width: 100%;
  height: 44px;
  margin-top: 8px;
  font-size: 15px;
  font-weight: 600;
  background: var(--color-primary);
  border: none;
  border-radius: 10px;
  transition:
    background var(--transition-fast),
    transform var(--transition-fast);

  &:hover,
  &:focus {
    background: var(--color-primary-hover);
  }

  &:active {
    background: var(--color-primary-active);
    transform: translateY(1px);
  }
}

.admin-login__portal-link {
  display: block;
  margin-top: 20px;
  font-size: 12px;
  color: var(--text-tertiary);
  text-align: center;
  text-decoration: none;

  &:hover {
    color: var(--color-primary);
  }
}
</style>
