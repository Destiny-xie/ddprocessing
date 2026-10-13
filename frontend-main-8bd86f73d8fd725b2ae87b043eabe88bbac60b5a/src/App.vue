<template>
  <el-config-provider :locale="zhCn">
    <div v-if="loading" class="route-progress" />
    <router-view v-slot="{ Component, route }">
      <Transition name="page-fade" mode="out-in">
        <!-- 用顶层 matched 做 key，避免 /admin/* 子路由切换时整页重挂载布局 -->
        <component :is="Component" :key="route.matched[0]?.path ?? route.path" />
      </Transition>
    </router-view>
  </el-config-provider>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import zhCn from "element-plus/es/locale/lang/zh-cn";

const loading = ref(false);
const router = useRouter();

router.beforeEach(() => {
  loading.value = true;
});
router.afterEach(() => {
  setTimeout(() => {
    loading.value = false;
  }, 180);
});
</script>

<style>
.route-progress {
  position: fixed;
  top: 0;
  right: 0;
  left: 0;
  z-index: 9999;
  height: 2px;
  background: var(--gradient-primary);
  transform-origin: left;
  animation: route-progress-anim 1.2s ease-in-out infinite;
}

@keyframes route-progress-anim {
  0% {
    opacity: 1;
    transform: scaleX(0);
  }
  50% {
    opacity: 1;
    transform: scaleX(0.7);
  }
  100% {
    opacity: 0;
    transform: scaleX(1);
  }
}
</style>
