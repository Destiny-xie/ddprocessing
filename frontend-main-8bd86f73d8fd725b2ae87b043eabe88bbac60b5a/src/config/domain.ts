/** 业务领域名称，通过环境变量 VITE_APP_DOMAIN_NAME 配置 */
export const domainName = import.meta.env.VITE_APP_DOMAIN_NAME || "航磁";

/** 基于领域名称派生的常用 UI 文案 */
export const domainLabels = {
  /** @deprecated 使用 conversation */
  task: `${domainName}处理`,
  conversation: `${domainName}会话`,
  data: `${domainName}数据`,
  project: `${domainName}项目`,
  newProject: `新${domainName}项目`,
  /** @deprecated 使用 newConversation */
  newTask: `新${domainName}会话`,
  newConversation: `新${domainName}会话`,
  dataProcessing: `${domainName}数据处理`,
  processingGoal: `${domainName}处理目标`,
  loadData: `加载${domainName}数据`,
} as const;
