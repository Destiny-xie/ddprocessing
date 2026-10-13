import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

export const routes: RouteRecordRaw[] = [
  {
    path: "/",
    component: () => import("@/layouts/DemoLayout.vue"),
    children: [
      { path: "", redirect: "/structuring" },
      {
        path: "structuring",
        name: "Structuring",
        component: () => import("@/views/Page1Structuring.vue"),
        meta: { title: "数据集成与结构化" },
      },
      {
        path: "quality",
        name: "Quality",
        component: () => import("@/views/Page2Quality.vue"),
        meta: { title: "数据质量与异常治理" },
      },
      {
        path: "analysis",
        name: "Analysis",
        component: () => import("@/views/Page3Analysis.vue"),
        meta: { title: "矿化分析与柱状图编绘" },
      },
      {
        path: "section",
        name: "Section",
        component: () => import("@/views/Page4Section.vue"),
        meta: { title: "勘探线剖面与三维重建" },
      },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: () => ({ left: 0, top: 0 }),
});

export default router;
