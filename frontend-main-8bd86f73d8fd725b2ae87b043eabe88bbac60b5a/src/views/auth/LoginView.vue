<template>
  <div class="login-page">
    <!-- 左侧品牌展示区 -->
    <div class="login-page__brand">
      <div class="login-page__brand-overlay" aria-hidden="true" />

      <div class="login-page__brand-top">
        <h1 class="login-page__brand-title">智探地下 · 洞见价值</h1>
        <p class="login-page__brand-desc">新一代矿产勘查智能体，让数据更懂地质，让发现更有价值</p>
      </div>
    </div>

    <!-- 右侧登录表单 -->
    <div class="login-page__right">
      <div class="login-page__right-inner">
        <header class="login-page__header">
          <img :src="`${baseUrl}dz.jpg`" alt="浙江地质" class="login-page__seal" />
          <div class="login-page__brand-row">
            <img :src="`${baseUrl}logo.png`" alt="" class="login-page__logo" />
            <h2 class="login-page__product">北斗天枢 · 数智地质人</h2>
          </div>
          <p class="login-page__product-desc">
            从航磁原始数据到质量控制、校正处理、图件与报告的智能化工作平台
          </p>
        </header>

        <div class="login-page__card">
          <el-form
            ref="formRef"
            class="login-page__form"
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
                placeholder="请输入密码"
                show-password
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
              class="login-page__alert"
            />

            <el-button
              type="primary"
              size="large"
              class="login-page__submit"
              :loading="loading"
              native-type="submit"
              @click="handleLogin"
            >
              登录
            </el-button>
          </el-form>
        </div>

        <div class="login-page__security">
          <el-icon class="login-page__security-icon" :size="14"><CircleCheck /></el-icon>
          <span>企业级数据安全保护</span>
        </div>

        <p class="login-page__footer">© {{ year }} 深脉矿业</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, useTemplateRef } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { FormInstance, FormRules } from "element-plus";
import { CircleCheck, Lock, User } from "@element-plus/icons-vue";
import { useUserStore } from "@/stores/user";

const baseUrl = import.meta.env.BASE_URL;

const userStore = useUserStore();
const router = useRouter();
const route = useRoute();
const formRef = useTemplateRef<FormInstance>("formRef");

const form = reactive({
  username: "",
  password: "",
});

const loading = ref(false);
const errorMsg = ref("");
const year = new Date().getFullYear();

const rules: FormRules = {
  username: [{ required: true, message: "请输入账号", trigger: "blur" }],
  password: [{ required: true, message: "请输入密码", trigger: "blur" }],
};

const handleLogin = async () => {
  if (loading.value) return;
  errorMsg.value = "";

  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;

  loading.value = true;
  try {
    await userStore.login({ ...form });
    const redirect = (route.query.redirect as string) || "/";
    router.replace(redirect);
  } catch (e) {
    errorMsg.value = e instanceof Error ? e.message : "登录失败，请检查账号密码";
  } finally {
    loading.value = false;
  }
};
</script>

<style lang="scss" scoped>
.login-page {
  display: grid;
  grid-template-columns: 62fr 38fr;
  height: 100dvh;
  min-height: 100dvh;
}

// ── 左侧品牌区 ──────────────────────────────────
.login-page__brand {
  position: relative;
  height: 100%;
  min-height: 100%;
  overflow: hidden;
  background-color: #030a18;
  background-image: url("./img/img-bg.jpg");
  background-repeat: no-repeat;
  background-position: center;
  background-size: cover;
}

.login-page__brand-top {
  position: relative;
  z-index: 2;
  padding: 80px 72px 0;
}

.login-page__brand-title {
  margin: 0 0 12px;
  font-size: 36px;
  font-weight: 700;
  line-height: 1.3;
  color: #ffffff;
  letter-spacing: 0.04em;
}

.login-page__brand-desc {
  max-width: 520px;
  margin: 0;
  font-size: 15px;
  line-height: 1.7;
  color: rgba(255, 255, 255, 0.72);
}

.login-page__deco--chart {
  bottom: 26%;
  left: 7%;
  width: min(44%, 310px);
}

.login-page__deco--compass {
  bottom: 5%;
  left: 5%;
  width: 120px;
}

.login-page__deco--scale {
  right: 6%;
  bottom: 5%;
  width: min(38%, 260px);
}

// ── 右侧表单区 ──────────────────────────────────
.login-page__right {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 32px;
  background: var(--content-bg);
}

.login-page__right-inner {
  width: 100%;
  max-width: 360px;
}

.login-page__header {
  margin-bottom: 24px;
  text-align: center;
}

.login-page__seal {
  display: block;
  width: 64px;
  height: 64px;
  margin: 0 auto 14px;
  object-fit: contain;
}

.login-page__brand-row {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  margin-bottom: 6px;
}

.login-page__logo {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
}

.login-page__product {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.01em;
}

.login-page__product-desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--text-tertiary);
}

.login-page__card {
  padding: 24px;
  background: var(--surface-bg);
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  box-shadow: var(--surface-shadow-sm);
}

.login-page__form {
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
    background: var(--input-bg);
    border-radius: var(--radius-md);
    box-shadow: 0 0 0 1px var(--input-border) inset;

    &:hover {
      box-shadow: 0 0 0 1px var(--color-primary-border) inset;
    }

    &.is-focus {
      box-shadow:
        0 0 0 2px var(--color-primary-border) inset,
        var(--input-shadow-focus) !important;
    }
  }
}

.login-page__alert {
  margin-bottom: 16px;
}

.login-page__submit {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  background: var(--color-primary);
  border: none;
  border-radius: var(--radius-md);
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

.login-page__security {
  display: flex;
  gap: 6px;
  align-items: center;
  justify-content: center;
  margin-top: 18px;
  font-size: 12px;
  color: var(--text-quaternary);
}

.login-page__security-icon {
  flex-shrink: 0;
  color: var(--color-success);
}

.login-page__footer {
  margin-top: 16px;
  font-size: 12px;
  color: var(--text-quaternary);
  text-align: center;
}

// ── 响应式 ──────────────────────────────────────
@media (max-width: 1100px) {
  .login-page__brand-top {
    padding: 56px 48px 0;
  }

  .login-page__brand-title {
    font-size: 30px;
  }

  .login-page__brand-desc {
    font-size: 14px;
  }

  .login-page__deco--chart {
    width: min(48%, 220px);
  }

  .login-page__deco--scale {
    width: min(44%, 200px);
  }
}

@media (max-width: 960px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .login-page__brand {
    display: none;
  }

  .login-page__right {
    min-height: 100dvh;
    padding: 40px 24px;
  }
}
</style>
