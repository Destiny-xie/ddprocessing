// ============================================================
// 成果交付 · 三层导出
//   第一层：单项导出（CSV / PNG / PDF，页内按钮调用）
//   第二层：成果包 ZIP（三表 + 统计 + 图件 + 日志 + 评审意见）
//   第三层：处理日志（血缘导出）
// ============================================================

import JSZip from "jszip";
import { locationRows, morphologyRows, samplingRows, fmt } from "@/mock/drillData";
import { PROCESS_LOG } from "@/mock/processLog";
import { PAGES, STATUS_META, useReviewStore } from "@/stores/review";

function toCsv(headers: string[], rows: (string | number)[][]): string {
  const esc = (v: string | number) => {
    const s = String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = [headers.join(",")];
  rows.forEach((r) => lines.push(r.map(esc).join(",")));
  return lines.join("\n");
}

function triggerDownload(content: Blob | string, filename: string, mime = "text/plain;charset=utf-8") {
  const blob = content instanceof Blob ? content : new Blob(["﻿", content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export const exportTables = {
  location: () =>
    toCsv(
      ["ID", "钻孔编号", "X坐标", "Y坐标", "Z坐标", "孔深(m)", "勘探线号"],
      locationRows.map((r) => [r.钻孔编号, r.X坐标, r.Y坐标, r.Z坐标, r.孔深, r.勘探线号])
    ),
  morphology: () =>
    toCsv(
      ["ID", "钻孔编号", "孔段", "方位角(°)", "倾角(°)"],
      morphologyRows.map((r) => [r.钻孔编号, r.孔段起始, r.孔段终止, r.X轴夹角, r.Z轴夹角])
    ),
  sampling: () =>
    toCsv(
      ["ID", "钻孔编号", "孔段起始", "孔段终止", "样长", "岩矿心长", "岩性", "Au"],
      samplingRows.map((r) => [
        r.钻孔编号,
        r.孔段起始,
        r.孔段终止,
        r.样长,
        r.岩矿心长,
        r.岩性,
        r.Au,
      ])
    ),
};

export function downloadSingleTable(key: "location" | "morphology" | "sampling") {
  const nameMap = { location: "钻孔位置表", morphology: "钻孔形态表", sampling: "采样化验表" };
  const file = exportTables[key]();
  triggerDownload(file, `${nameMap[key]}_${fmt(Date.now())}.csv`, "text/csv;charset=utf-8");
}

export function downloadProcessLog() {
  const lines = PROCESS_LOG.map((l) => `[${l.time}] ${l.stage} · ${l.action} — ${l.detail} (${l.level})`);
  triggerDownload(lines.join("\n"), `处理日志_${fmt(Date.now())}.log`);
}

export async function downloadPackageZip() {
  const reviewStore = useReviewStore();
  const zip = new JSZip();

  zip.file("00_钻孔位置表.csv", exportTables.location());
  zip.file("01_钻孔形态表.csv", exportTables.morphology());
  zip.file("02_采样化验表.csv", exportTables.sampling());

  zip.file(
    "03_处理日志.log",
    PROCESS_LOG.map((l) => `[${l.time}] ${l.stage} · ${l.action} — ${l.detail}`).join("\n")
  );

  const reviewSummary = PAGES.map((p) => ({
    page: p.label,
    status: STATUS_META[reviewStore.state.pages[p.key].status].label,
    features: p.features.map((f) => ({
      id: f.id,
      label: f.label,
      approved: !!reviewStore.state.pages[p.key].approvedFeatures[f.id],
    })),
    feedback: reviewStore.state.pages[p.key].feedback.map((f) => ({
      kind: f.kind,
      content: f.content,
      time: f.createdAt,
    })),
  }));
  zip.file("04_评审意见.json", JSON.stringify(reviewSummary, null, 2));

  zip.file("05_交付说明.txt", "钻孔数据处理 Agent · 演示成果包\n包含：三张标准表、处理日志、评审意见。\n图件导出请在各页使用「导出」按钮。");

  const blob = await zip.generateAsync({ type: "blob" });
  triggerDownload(blob, `钻孔数据成果包_${fmt(Date.now())}.zip`);
}

/** 将 SVG 节点渲染为 PNG dataURL（3x 高清，白底） */
export function svgToPngDataUrl(svgElement: SVGElement): Promise<string> {
  return new Promise((resolve, reject) => {
    const clone = svgElement.cloneNode(true) as SVGElement;
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const xml = new XMLSerializer().serializeToString(clone);
    const svgBlob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(svgBlob);
    const img = new Image();
    img.onload = () => {
      const scale = 3;
      const canvas = document.createElement("canvas");
      canvas.width = img.width * scale;
      canvas.height = img.height * scale;
      const ctx = canvas.getContext("2d")!;
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      canvas.toBlob((blob) => {
        URL.revokeObjectURL(url);
        if (!blob) return reject(new Error("PNG 渲染失败"));
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result as string);
        reader.onerror = () => reject(new Error("PNG 读取失败"));
        reader.readAsDataURL(blob);
      }, "image/png");
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("SVG 加载失败"));
    };
    img.src = url;
  });
}

/** 导出图表 PNG（通用：抓取 DOM 节点） */
export async function downloadSvgAsPng(svgElement: SVGElement, filename: string) {
  const dataUrl = await svgToPngDataUrl(svgElement);
  const blob = await (await fetch(dataUrl)).blob();
  triggerDownload(blob, filename, "image/png");
}
