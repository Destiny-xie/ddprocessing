<template>
  <aside class="agent-console" :class="{ 'agent-console--open': state.open }">
    <!-- 折叠按钮 -->
    <button
      v-if="!state.open"
      type="button"
      class="agent-console__open-btn"
      @click="toggleOpen()"
    >
      <el-icon class="agent-console__open-icon"><ChatDotRound /></el-icon>
      <span>Agent</span>
      <el-tag v-if="state.status === 'running'" size="small" type="warning" effect="light" class="agent-console__open-dot">…</el-tag>
    </button>

    <div v-show="state.open" class="agent-console__inner">
      <!-- 头部 -->
      <header class="agent-console__head">
        <div class="agent-console__head-left">
          <span class="agent-console__avatar">A</span>
          <div class="agent-console__head-text">
            <span class="agent-console__title">钻孔处理 Agent</span>
            <span class="agent-console__status" :class="{ 'agent-console__status--running': state.status === 'running' }">
              <i class="agent-console__status-dot" />
              {{ state.status === 'running' ? '处理中…' : '在线 · 等待指令' }}
            </span>
          </div>
        </div>
        <div class="agent-console__head-actions">
          <el-tooltip content="清空对话" placement="bottom">
            <el-button size="small" text @click="handleClear">
              <el-icon><Delete /></el-icon>
            </el-button>
          </el-tooltip>
          <el-tooltip content="收起" placement="bottom">
            <el-button size="small" text @click="toggleOpen()">
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </el-tooltip>
        </div>
      </header>

      <!-- 消息流 -->
      <div ref="listEl" class="agent-console__messages">
        <div v-if="!messages.length" class="agent-console__empty">
          <el-icon class="agent-console__empty-icon"><ChatLineRound /></el-icon>
          <p>你好，我是钻孔数据处理 Agent。<br />上传原始文件后，我可以自动完成结构化、质控、矿化分析与图件编制全流程。</p>
        </div>

        <template v-for="m in messages" :key="m.id">
          <!-- 用户 -->
          <div v-if="m.role === 'user'" class="agent-msg agent-msg--user">
            <div class="agent-msg__bubble">
              <span v-if="m.fileName" class="agent-msg__file">
                <el-icon><Document /></el-icon> 上传文件：{{ m.fileName }}
              </span>
              <span v-if="m.text">{{ m.text }}</span>
            </div>
            <span class="agent-msg__time">{{ m.time }}</span>
          </div>

          <!-- Agent -->
          <div v-else-if="m.role === 'agent'" class="agent-msg agent-msg--agent">
            <span class="agent-msg__avatar">A</span>
            <div class="agent-msg__body">
              <span v-if="m.stage" class="agent-msg__stage">{{ m.stage }}</span>
              <div class="agent-msg__bubble">
                <span class="agent-msg__text">{{ plain(m.text) }}</span>
                <!-- 统计标签 -->
                <div v-if="m.chips?.length" class="agent-msg__chips">
                  <span
                    v-for="c in m.chips"
                    :key="c.label"
                    class="agent-chip"
                    :class="c.tone ? `agent-chip--${c.tone}` : ''"
                  >
                    <b>{{ c.value }}</b>
                    <span>{{ c.label }}</span>
                  </span>
                </div>
                <!-- 查看详情动作 -->
                <div v-if="m.actions?.length" class="agent-msg__actions">
                  <el-button
                    v-for="a in m.actions"
                    :key="a.label"
                    size="small"
                    type="primary"
                    plain
                    @click="goto(a)"
                  >
                    <el-icon class="agent-msg__action-icon"><View /></el-icon>
                    {{ a.label }}
                  </el-button>
                </div>

                <!-- 对话内人工确认选项 -->
                <div v-if="m.choices?.length && !m.pickedKey" class="agent-msg__choices">
                  <label
                    v-for="opt in m.choices"
                    :key="opt.key"
                    class="agent-choice"
                    :class="{ 'agent-choice--active': choiceSel[m.id] === opt.key }"
                  >
                    <input
                      v-model="choiceSel[m.id]"
                      type="radio"
                      :name="`choice-${m.id}`"
                      :value="opt.key"
                      class="agent-choice__radio"
                    />
                    <span class="agent-choice__body">
                      <b>{{ opt.label }}</b>
                      <span v-if="opt.desc">{{ opt.desc }}</span>
                    </span>
                  </label>

                  <div v-if="choiceSel[m.id] === 'other'" class="agent-choice__other">
                    <el-input
                      v-model="m.otherNote"
                      size="small"
                      placeholder="请输入你的处理要求…"
                      @keydown.enter="confirmChoice(m)"
                    />
                  </div>

                  <div class="agent-choice__actions">
                    <el-button size="small" text @click="skipChoice(m)">暂不处理</el-button>
                    <el-button
                      size="small"
                      type="primary"
                      :disabled="!choiceSel[m.id]"
                      @click="confirmChoice(m)"
                    >
                      确认
                    </el-button>
                  </div>
                </div>
              </div>
              <span class="agent-msg__time">{{ m.time }}</span>
            </div>
          </div>

          <!-- 系统 -->
          <div v-else class="agent-sys">
            <span class="agent-sys__text">{{ m.text }}</span>
            <span class="agent-sys__time">{{ m.time }}</span>
          </div>
        </template>

        <!-- 正在思考 -->
        <div v-if="typing" class="agent-msg agent-msg--agent">
          <span class="agent-msg__avatar">A</span>
          <div class="agent-msg__bubble agent-msg__bubble--typing">
            <i class="agent-typing-dot" /><i class="agent-typing-dot" /><i class="agent-typing-dot" />
          </div>
        </div>
      </div>

      <!-- 建议指令 -->
      <div v-if="state.status === 'idle'" class="agent-console__suggests">
        <span class="agent-console__suggests-label">试试：</span>
        <button
          v-for="s in suggests"
          :key="s"
          type="button"
          class="agent-console__suggest"
          :disabled="running"
          @click="quickRun(s)"
        >
          {{ s }}
        </button>
      </div>

      <!-- 底部：上传 + 输入 -->
      <footer class="agent-console__foot">
        <div class="agent-console__upload-row">
          <el-upload
            :show-file-list="false"
            :auto-upload="false"
            multiple
            accept=".xlsx,.xls,.csv,.pdf,.doc,.docx,.jpg,.png,.zip"
            :on-change="handleFileChange"
          >
            <el-button size="small" text type="primary">
              <el-icon><UploadFilled /></el-icon>
              上传文件
            </el-button>
          </el-upload>
          <span class="agent-console__upload-hint">{{ uploadedName || '支持 Excel / PDF / 图片 / ZIP' }}</span>
        </div>

        <div class="agent-console__input-row">
          <el-input
            v-model="input"
            type="textarea"
            :rows="1"
            resize="none"
            autosize
            placeholder="输入指令，如：完成这批钻孔数据的全流程处理"
            @keydown.enter.prevent="send"
          />
          <el-button type="primary" :disabled="running || !input.trim()" @click="send">
            <el-icon v-if="!running"><Promotion /></el-icon>
            <el-icon v-else class="agent-console__send-spin"><Loading /></el-icon>
            发送
          </el-button>
        </div>
      </footer>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { nextTick, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import {
  ArrowRight,
  ChatDotRound,
  ChatLineRound,
  Delete,
  Document,
  Loading,
  Promotion,
  UploadFilled,
  View,
} from "@element-plus/icons-vue";
import { useAgentStore, type AgentMessage } from "@/stores/agent";
import { useReviewStore } from "@/stores/review";
import {
  buildReport,
  DEFAULT_UPLOAD,
  describeUpload,
  type DemoFile,
} from "@/mock/agentScript";

/** 去掉话术中的 markdown 粗体残留，纯文本展示 */
function plain(t: string): string {
  return t.replace(/\*\*/g, "");
}

const router = useRouter();
const reviewStore = useReviewStore();
const { messages, state, pushUser, pushAgent, pushSys, clear, sleep, toggleOpen } = useAgentStore();

const input = ref("");
const typing = ref(false);
const running = ref(false);
const uploadedName = ref("");
const listEl = ref<HTMLElement | null>(null);
const fileQueue = ref<DemoFile[]>([]);

const suggests = ["完成这批钻孔数据的全流程处理", "先做质量检查并修复异常", "圈定矿化段并生成柱状图", "生成勘探线剖面与三维断层"];

// ---- 自动滚动到底部 ----
async function scrollBottom() {
  await nextTick();
  const el = listEl.value;
  if (el) el.scrollTop = el.scrollHeight;
}
watch(
  () => messages.length,
  () => scrollBottom()
);
watch(typing, () => scrollBottom());

// ---- 文件上传 ----
function handleFileChange(file: any, _files: any[]) {
  const f: DemoFile = {
    name: file.name,
    kind: pickKind(file.name),
    size: fmtSize(file.size),
  };
  fileQueue.value.push(f);
  uploadedName.value = f.name;
  pushUser("", f.name);
  state.uploaded = true;
  state.uploadedName = f.name;
  const files = fileQueue.value.length ? fileQueue.value : [DEFAULT_UPLOAD];
  // Agent 确认文件清单
  pushAgent(describeUpload(files), {
    tone: "ok",
    actions: [{ label: "查看解析流程", path: "/structuring", tab: "raw" }],
  });
  pushAgent("需要我做什么？例如：“完成这批钻孔数据的全流程处理”，或点击下方建议指令快速开始。", {});
  scrollBottom();
}

function pickKind(name: string): string {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  const map: Record<string, string> = {
    xlsx: "Excel 化验表",
    xls: "Excel 化验表",
    csv: "CSV 数据表",
    pdf: "PDF 报告",
    doc: "Word 文档",
    docx: "Word 文档",
    jpg: "钻孔柱状图",
    jpeg: "钻孔柱状图",
    png: "钻孔柱状图",
    zip: "原始数据包",
  };
  return map[ext] ?? "原始文件";
}

function fmtSize(bytes?: number): string {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

// ---- 消息动作：跳转页面（可带子 Tab）----
function goto(a: { path: string; tab?: string }) {
  router.push({ path: a.path, query: a.tab ? { tab: a.tab } : {} });
}

// ---- 清空 ----
function handleClear() {
  if (state.status === "running") return;
  clear();
  uploadedName.value = "";
  fileQueue.value = [];
  ElMessage.success("对话已清空");
}

// ---- 快速指令 ----
function quickRun(s: string) {
  input.value = s;
  send();
}

// ============================================================
// 对话内人工确认
//   流程推出一条带 choices 的 agent 消息即暂停，
//   用户在对话框内点选（含 other 输入）后继续。
// ============================================================
const choiceSel = reactive<Record<string, string>>({});
let choiceResolve: ((v: { key: string; note?: string } | null) => void) | null = null;

/** 发布一条待确认消息并等待用户在对话内点选 */
function awaitChoice(msg: AgentMessage): Promise<{ key: string; note?: string } | null> {
  choiceSel[msg.id] = msg.choices?.[0]?.key ?? "";
  msg.otherNote = "";
  return new Promise((res) => {
    choiceResolve = res;
  });
}

function confirmChoice(msg: AgentMessage) {
  const key = choiceSel[msg.id];
  if (!key) return;
  if (key === "other" && !(msg.otherNote ?? "").trim()) {
    ElMessage.warning("请填写你的处理要求");
    return;
  }
  const opt = msg.choices?.find((c) => c.key === key);
  const v = { key, note: key === "other" ? msg.otherNote : undefined };
  msg.pickedKey = key;
  delete msg.choices; // 渲染为已答复
  delete choiceSel[msg.id];
  // 用一条"用户选择"气泡把确认动作留在对话里
  pushUser(`✅ 已选择：${opt?.label ?? key}${v.note ? `（${v.note}）` : ""}`);
  choiceResolve?.(v);
  choiceResolve = null;
}

function skipChoice(msg: AgentMessage) {
  msg.pickedKey = "skip";
  delete msg.choices;
  delete choiceSel[msg.id];
  pushUser("⏭ 暂不处理，先跳过此确认。");
  choiceResolve?.(null);
  choiceResolve = null;
}

/** 把一条消息的文本逐字打出（打字机节奏） */
async function typeMessage(
  text: string,
  extra: Omit<AgentMessage, "id" | "time" | "role" | "text"> = {}
) {
  typing.value = true;
  await sleep(450);
  const m = pushAgent("", { ...extra }); // 先插入空文本，chips/actions 稍后附上
  typing.value = false;
  const el = messages.find((x) => x.id === m.id)!;
  const charsPerTick = Math.max(1, Math.round(text.length / 220));
  for (let i = 0; i <= text.length; i += charsPerTick) {
    el.text = text.slice(0, i);
    await sleep(22);
  }
  el.text = text;
  if (extra.chips) el.chips = extra.chips;
  if (extra.actions) el.actions = extra.actions;
  await scrollBottom();
  return el;
}

/** 跳转 + 高亮步骤 */
async function nav(path: string | undefined, tab: string | undefined, step?: number) {
  if (!path) return;
  router.push({ path, query: tab ? { tab } : {} });
  if (typeof step === "number") reviewStore.setStep(step, Math.max(reviewStore.stepProgress.reached, step));
  await sleep(650);
}

// ============================================================
// 主流程：上传后的一句话 → 自动执行完整功能流程
// ============================================================
async function runFullDemo(command: string) {
  if (running.value) return;
  running.value = true;
  state.status = "running";
  const report = buildReport();
  const hasFile = state.uploaded || fileQueue.value.length > 0;

  try {
    // 1) 理解指令
    if (!hasFile) {
      pushUser(command);
      await typeMessage(
        "好的。不过还没有收到原始文件，我先按示例数据「总表.xlsx」开始，也可在上方上传你的文件。",
        { tone: "info" }
      );
    } else {
      pushUser(command);
      await typeMessage(
        `明白。我将基于已上传的数据执行完整处理流程，共 4 个阶段：数据集成与结构化 → 质量检查与异常治理 → 矿化分析与柱状图编绘 → 勘探线剖面与三维重建。过程中需要你确认的地方我会停下来征询。`,
        { stage: "任务规划", tone: "info" }
      );
    }

    // 2) 阶段① 结构化
    await typeMessage(
      "正在对原始文件执行 OCR 与规则解析：手写扫描图文字识别完成，平均置信度 0.92，术语词典同步完成归一化。现在切换页面展示原文与识别结果。",
      { stage: "① 数据集成与结构化", tone: "info" }
    );
    await nav("/structuring", "raw", 0);
    await sleep(700);
    const ocrMsg = await typeMessage(
      "左侧为扫描原图，右侧为 OCR 识别文本。识别结果中仍标注了少量“未识别字符 / 待校对”位置，请确认是否接受当前识别结果。",
      {
        stage: "① OCR 识别确认",
        tone: "info",
        actions: [{ label: "查看原文与识别对照", path: "/structuring", tab: "raw" }],
        choices: [
          { key: "default", label: "确认识别结果", desc: "接受当前 OCR 文本，进入结构化解析" },
          { key: "alt", label: "标记待校对项", desc: "保留未识别标记，后续人工逐项校对" },
          { key: "other", label: "其他（自定义处理要求）", desc: "输入你的处理方式" },
        ],
      }
    );
    const ocrChoice = await awaitChoice(ocrMsg);
    if (!ocrChoice || ocrChoice.key === "skip") {
      await typeMessage("好的，先跳过此确认，继续结构化解析。", { stage: "① OCR 确认", tone: "info" });
    } else if (ocrChoice.key === "alt") {
      await typeMessage("明白，保留待校对标记，其余内容直接进入结构化解析。", { stage: "① OCR 确认", tone: "ok" });
    } else if (ocrChoice.key === "other") {
      await typeMessage(`收到，按你的要求处理：${ocrChoice.note || "自定义处理"}。`, { stage: "① OCR 确认", tone: "ok" });
    } else {
      await typeMessage("已确认识别结果，继续完成术语归一与结构化解析。", { stage: "① OCR 确认", tone: "ok" });
    }
    await typeMessage(
      `解析完成。本批共产出 6 类逻辑对象：钻孔信息 ${report.holes} 条、测斜记录 ${report.survey} 条、地质分层 ${report.geologyCount} 层、采样化验 ${report.assayCount} 条、地质事件 ${report.events} 条。`,
      {
        stage: "① 结构化产出",
        tone: "ok",
        chips: [
          { label: "钻孔", value: String(report.holes), tone: "ok" },
          { label: "总进尺(m)", value: String(report.depth), tone: "ok" },
          { label: "样品", value: report.assayCount.toLocaleString(), tone: "ok" },
          { label: "地质分层", value: String(report.geologyCount), tone: "ok" },
        ],
      }
    );
    await sleep(500);
    await typeMessage(
      `【分析】采样化验与地质分层一一对应、无断档，进尺完整度 99.7%。分层粒度整体合适，可直接用于后续定名审查与质控。`,
      { stage: "① 分析", tone: "info" }
    );
    await typeMessage(
      `另外，我对长文本岩性描述做了自动解析，识别出母岩 / 蚀变 / 矿化 / 构造等要素，并给出规范定名建议，需要你确认是否采纳。`,
      { stage: "① 地质定名审查", tone: "info", actions: [{ label: "查看审查明细", path: "/structuring", tab: "review" }] }
    );
    await nav("/structuring", "review", 0);
    const namingMsg = await typeMessage(
      `本次共 ${report.geologyCount} 个地质分层，Agent 已按词典规范对定名统一与纠偏。是否采纳我给出的规范定名建议？`,
      {
        stage: "① 地质定名审查",
        tone: "info",
        choices: [
          { key: "default", label: "采纳建议定名并批量更新", desc: "以 Agent 规范定名为准，覆盖原始定名" },
          { key: "alt", label: "仅保留建议、不覆盖", desc: "原始定名保留，建议列入待人工复核" },
          { key: "other", label: "其他（自定义处理要求）", desc: "输入你的处理方式" },
        ],
      }
    );
    const namingChoice = await awaitChoice(namingMsg);
    if (!namingChoice || namingChoice.key === "skip") {
      await typeMessage("好的，先跳过此确认，继续后续流程。", { stage: "① 定名确认", tone: "info" });
    } else if (namingChoice.key === "alt") {
      await typeMessage("好的，我保留原始定名，仅将规范建议列入人工复核清单，不自动覆盖。", { stage: "① 定名确认", tone: "ok" });
    } else if (namingChoice.key === "other") {
      await typeMessage(`收到，按你的要求处理：${namingChoice.note || "自定义处理"}。`, { stage: "① 定名确认", tone: "ok" });
    } else {
      await typeMessage("已采纳规范定名并批量更新，同时记录本次变更以备追溯。", { stage: "① 定名确认", tone: "ok" });
    }

    // 3) 阶段② 质控
    await typeMessage(
      "下面进入质量检查：对三张标准表运行 11 项质检规则，按 fatal / high / medium / low 分级扫描。",
      { stage: "② 质量检查与异常治理", tone: "info" }
    );
    await nav("/quality", undefined, 1);
    await sleep(700);
    await typeMessage(
      `共发现异常 ${report.qcTotal} 条，其中致命 ${report.qcFatal}、严重 ${report.qcHigh}、中等 ${report.qcMedium}、轻微 ${report.qcLow}。`,
      {
        stage: "② 质检结果",
        tone: report.qcFatal > 0 ? "warn" : "ok",
        chips: [
          { label: "fatal", value: String(report.qcFatal), tone: "hot" },
          { label: "high", value: String(report.qcHigh), tone: "warn" },
          { label: "medium", value: String(report.qcMedium), tone: "ok" },
          { label: "low", value: String(report.qcLow), tone: "muted" },
        ],
      }
    );
    await sleep(500);
    await typeMessage(
      `【分析】致命与严重异常主要集中在采样化验表：个别样段起止深度倒置、采取率异常及金品位录入为负值。这类异常会直接影响下游矿化段圈定结果，建议优先处理。`,
      { stage: "② 分析", tone: report.qcFatal > 0 ? "warn" : "info" }
    );
    const repairMsg = await typeMessage(
      `Agent 已按规则为 ${report.qcTotal} 条异常预分配修复路线（自动修复 ${report.qcAutoFix}、隔离留存 ${report.qcQuarantine}、重新上传 ${report.qcReupload}）。请确认如何处理这批异常？`,
      {
        stage: "② 异常处理",
        tone: "info",
        choices: [
          { key: "default", label: "按建议路线自动处理", desc: `自动修复 ${report.qcAutoFix} + 隔离 ${report.qcQuarantine} + 重传 ${report.qcReupload}` },
          { key: "alt", label: "全部改为隔离留存", desc: "统一隔离，待人工逐条复核后再决定" },
          { key: "other", label: "其他（自定义处理要求）", desc: "输入你的处理方式" },
        ],
      }
    );
    const repairChoice = await awaitChoice(repairMsg);
    if (!repairChoice || repairChoice.key === "skip") {
      await typeMessage("好的，先跳过此确认，继续后续流程。", { stage: "② 异常处理", tone: "info" });
    } else if (repairChoice.key === "alt") {
      await typeMessage("明白，全部异常先隔离留存，不做自动修改，便于你逐条复核。", { stage: "② 异常处理", tone: "ok" });
    } else if (repairChoice.key === "other") {
      await typeMessage(`收到，按你的要求处理：${repairChoice.note || "自定义处理"}。`, { stage: "② 异常处理", tone: "ok" });
    } else {
      await typeMessage(
        `已按建议路线处理：自动修复 ${report.qcAutoFix} 条、隔离留存 ${report.qcQuarantine} 条、需重新上传 ${report.qcReupload} 条，处理前后对比已生成。`,
        { stage: "② 异常处理", tone: "ok", actions: [{ label: "查看修复前后对比", path: "/quality" }] }
      );
    }

    // 4) 阶段③ 矿化分析
    await typeMessage("进入矿化分析：基于质检后化验数据圈定疑似矿化段，并做五证据综合评分。", { stage: "③ 矿化分析与柱状图编绘", tone: "info" });
    await nav("/analysis", "mineral", 2);
    await sleep(700);
    await typeMessage(
      `以 ${report.demoHole} 为例（边界品位 0.5 g/t、夹石剔除 2m、最小厚度 1m），共圈定疑似矿化段 ${report.mineralCount} 段，最高品位 ${report.peakAu.toFixed(2)} g/t。`,
      {
        stage: "③ 矿化段识别",
        tone: "ok",
        chips: [
          { label: "疑似矿化段", value: String(report.mineralCount), tone: "hot" },
          { label: "峰值品位(g/t)", value: report.peakAu.toFixed(2), tone: "hot" },
        ],
        actions: [{ label: "查看矿化段详情", path: "/analysis", tab: "mineral" }],
      }
    );
    await sleep(500);
    await typeMessage(
      `【分析】圈定段以石英脉、硅化蚀变及碎裂岩类为主，品位×厚度组合得分最高；建议下一步对高分段补做原生晕元素与围岩对比验证。`,
      { stage: "③ 分析", tone: "info" }
    );
    await nav("/analysis", "column", 2);
    await typeMessage(
      "已按地质规范编绘钻孔柱状图：表头 / 岩性花纹柱 / 元素品位柱 / 测斜 / 表尾，比例尺 1:200，支持导出 PDF / PNG。",
      { stage: "③ 钻孔柱状图", tone: "ok", actions: [{ label: "查看柱状图", path: "/analysis", tab: "column" }] }
    );

    // 5) 阶段④ 勘探线剖面与三维
    await typeMessage("进入勘探线剖面与三维重建：据钻孔数据生成剖面图，并在三维场景中重建断层。", { stage: "④ 勘探线剖面与三维重建", tone: "info" });
    await nav("/section", "section", 3);
    await sleep(700);
    await typeMessage(
      "已生成 28 幅勘探线地质剖面图，断层解释 F1 / F2 及层间滑动带共 3 组，三维场景基于钻孔构造岩命中点与迹线完成重建。",
      {
        stage: "④ 剖面与断层",
        tone: "ok",
        chips: [
          { label: "勘探线剖面", value: "28", tone: "ok" },
          { label: "断层解释", value: String(report.faultCount), tone: "warn" },
        ],
        actions: [
          { label: "查看剖面图", path: "/section", tab: "section" },
          { label: "查看三维断层", path: "/section", tab: "fault3d" },
        ],
      }
    );
    await sleep(500);
    await typeMessage(
      `【分析】F1 断层贯穿多个钻孔且倾向稳定，为区内主要控矿构造；层间滑动带多沿泥质层发育。建议将断层解释纳入成果图，供地质复核。`,
      { stage: "④ 分析", tone: "info" }
    );

    // 6) 汇总
    await typeMessage(
      `✅ 全流程执行完成。本批 ${report.holes} 个钻孔、${report.assayCount.toLocaleString()} 个样品，产出 6 张标准表，处理 ${report.qcTotal} 处异常，圈定 ${report.mineralCount} 段疑似矿化段，编绘柱状图并生成 28 幅剖面。成果可随时导出。`,
      {
        stage: "成果汇总",
        tone: "ok",
        chips: [
          { label: "完成阶段", value: "4/4", tone: "ok" },
          { label: "疑似矿化段", value: String(report.mineralCount), tone: "hot" },
          { label: "异常已处理", value: String(report.qcTotal), tone: "ok" },
        ],
      }
    );
  } finally {
    running.value = false;
    state.status = "idle";
    scrollBottom();
  }
}

// ---- 发送 ----
function send() {
  const text = input.value.trim();
  if (!text || running.value) return;
  input.value = "";
  runFullDemo(text);
}

</script>

<style scoped lang="scss">
.agent-console {
  flex-shrink: 0;
  width: 48px;
  height: 100%;
  display: flex;
  transition: width 0.2s ease;

  &--open {
    width: 392px;
  }
}

.agent-console__inner {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  background: var(--surface-bg);
  border-left: 1px solid var(--border-default);
}

.agent-console__open-btn {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
  justify-content: center;
  width: 46px;
  height: 100%;
  font-size: 11px;
  font-weight: 600;
  color: var(--color-primary);
  cursor: pointer;
  background: var(--surface-bg);
  border: none;
  border-left: 1px solid var(--border-default);

  &:hover {
    background: var(--color-primary-bg);
  }
}

.agent-console__open-icon {
  font-size: 18px;
}

.agent-console__open-dot {
  position: absolute;
  top: 0;
  right: 0;
}

// 头
.agent-console__head {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-default);
}

.agent-console__head-left {
  display: flex;
  gap: 10px;
  align-items: center;
  min-width: 0;
}

.agent-console__avatar {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  font-size: 15px;
  font-weight: 700;
  color: var(--text-inverse);
  background: var(--color-primary);
  border-radius: var(--radius-lg);
}

.agent-console__head-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.agent-console__title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}

.agent-console__status {
  display: inline-flex;
  gap: 5px;
  align-items: center;
  font-size: 11px;
  color: var(--text-tertiary);

  &--running {
    color: var(--color-warning);
  }
}

.agent-console__status-dot {
  width: 7px;
  height: 7px;
  background: var(--color-success);
  border-radius: var(--radius-full);

  .agent-console__status--running & {
    background: var(--color-warning);
    animation: agentPulse 1s ease-in-out infinite;
  }
}

@keyframes agentPulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.3;
  }
}

.agent-console__head-actions {
  display: flex;
  gap: 2px;
  align-items: center;
}

// 消息流
.agent-console__messages {
  flex: 1;
  padding: 14px;
  overflow-y: auto;
  background: var(--bg-page);
}

.agent-console__empty {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  justify-content: center;
  padding: 40px 16px;
  text-align: center;

  p {
    margin: 0;
    font-size: 12px;
    line-height: 1.7;
    color: var(--text-tertiary);
  }
}

.agent-console__empty-icon {
  font-size: 34px;
  color: var(--border-strong);
}

.agent-msg {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;

  &--user {
    justify-content: flex-end;

    .agent-msg__avatar {
      display: none;
    }
  }
}

.agent-msg__avatar {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  margin-top: 2px;
  font-size: 12px;
  font-weight: 700;
  color: var(--text-inverse);
  background: var(--color-primary);
  border-radius: var(--radius-md);
}

.agent-msg__body {
  display: flex;
  flex-direction: column;
  max-width: 78%;
}

.agent-msg__stage {
  margin-bottom: 4px;
  font-size: 11px;
  font-weight: 600;
  color: var(--color-primary);
}

.agent-msg__bubble {
  padding: 10px 12px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--text-primary);
  background: var(--surface-bg);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  border-top-left-radius: 2px;

  &--typing {
    display: flex;
    gap: 4px;
    align-items: center;
    min-height: 24px;
  }
}

.agent-msg--user .agent-msg__bubble {
  color: var(--text-inverse);
  background: var(--color-primary);
  border-color: var(--color-primary);
  border-radius: var(--radius-md);
  border-top-right-radius: 2px;
}

.agent-msg__text {
  white-space: pre-wrap;
  word-break: break-word;

  :deep(b) {
    font-weight: 700;
    color: var(--color-primary);
  }
}

.agent-msg__file {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  margin-bottom: 4px;
  font-weight: 600;
}

.agent-msg__time {
  margin-top: 3px;
  font-size: 10px;
  color: var(--text-tertiary);
}

.agent-msg--agent .agent-msg__time {
  padding-left: 2px;
}

.agent-msg--user .agent-msg__time {
  padding-right: 2px;
}

.agent-msg__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.agent-chip {
  display: inline-flex;
  flex-direction: column;
  gap: 0;
  padding: 5px 9px;
  font-size: 10px;
  color: var(--text-secondary);
  background: var(--bg-subtle);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);

  b {
    font-size: 13px;
    font-weight: 700;
    color: var(--text-primary);
  }

  &--ok {
    b {
      color: var(--color-success);
    }
  }

  &--warn {
    border-color: var(--color-warning-border);
    b {
      color: var(--color-warning);
    }
  }

  &--hot {
    border-color: var(--color-error-border);
    b {
      color: var(--color-error);
    }
  }
}

.agent-msg__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.agent-msg__action-icon {
  margin-right: 3px;
}

.agent-typing-dot {
  width: 6px;
  height: 6px;
  background: var(--text-tertiary);
  border-radius: var(--radius-full);
  animation: typingBounce 1.2s infinite;

  &:nth-child(2) {
    animation-delay: 0.15s;
  }

  &:nth-child(3) {
    animation-delay: 0.3s;
  }
}

@keyframes typingBounce {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  30% {
    transform: translateY(-3px);
    opacity: 1;
  }
}

// 系统消息
.agent-sys {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  padding: 4px 8px;
  margin: 6px 0 14px;
}

.agent-sys__text {
  font-size: 11px;
  color: var(--text-tertiary);
}

.agent-sys__time {
  font-size: 10px;
  color: var(--border-strong);
}

// 建议指令
.agent-console__suggests {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  padding: 8px 12px;
  border-top: 1px solid var(--border-default);
  background: var(--bg-subtle);
}

.agent-console__suggests-label {
  font-size: 11px;
  color: var(--text-tertiary);
}

.agent-console__suggest {
  padding: 3px 9px;
  font-size: 11px;
  color: var(--color-primary);
  cursor: pointer;
  background: var(--surface-bg);
  border: 1px solid var(--color-primary-border);
  border-radius: var(--radius-full);
  transition: background var(--transition-fast);

  &:hover:not(:disabled) {
    background: var(--color-primary-bg);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}

// 底部
.agent-console__foot {
  padding: 10px 12px;
  border-top: 1px solid var(--border-default);
}

.agent-console__upload-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}

.agent-console__upload-hint {
  flex: 1;
  overflow: hidden;
  font-size: 11px;
  color: var(--text-tertiary);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-console__input-row {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.agent-console__input-row .el-textarea {
  flex: 1;
}

.agent-console__send-spin {
  animation: agentSpin 1s linear infinite;
}

@keyframes agentSpin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// ---- 对话内人工确认 ----
.agent-msg__choices {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--border-default);
}

.agent-choice {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 7px 10px;
  cursor: pointer;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  transition:
    border-color var(--transition-fast),
    background var(--transition-fast);

  &:hover {
    border-color: var(--color-primary-border);
  }

  &--active {
    background: var(--color-primary-bg);
    border-color: var(--color-primary-border);
  }
}

.agent-choice__radio {
  flex-shrink: 0;
  width: 14px;
  height: 14px;
  margin-top: 1px;
  accent-color: var(--color-primary);
}

.agent-choice__body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 11px;
  color: var(--text-tertiary);

  b {
    font-size: 12px;
    font-weight: 600;
    color: var(--text-primary);
  }
}

.agent-choice__other {
  margin-top: 2px;
}

.agent-choice__actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 2px;
}
</style>
