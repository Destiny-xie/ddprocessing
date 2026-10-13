# DDProcessing Agent — Skills / Tools / Operators / Repositories 映射表

## data-profile：对钻孔数据集进行整体画像与基础预处理，按需执行品位规范化、缺失填充、岩性对齐、样长计算

- **profile_dataset**：扫描数据集，返回孔数、样品数、总进尺、深度跨度
    - `standardize_depth_types`：将 from_depth / to_depth 等深度列统一转为 float64
- **normalize_au_grade_tool**：将 `<0.10` 等低于检出限的值转为数值（取检出限一半）
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值，标记 `au_below_detection`
- **fill_missing_au_grade_tool**：用默认极低背景值（0.001g/t）填充缺失的 Au 品位
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `fill_missing_au_grade`：对 NaN 填充默认背景值，记录填充数量到 `df.attrs`
- **align_lithology_upward_tool**：同钻孔内缺失岩性向上对齐，不跨孔污染
    - `align_lithology_upward`：按 hole_id 分组 ffill，不同钻孔间不互相污染
- **compute_sample_length_tool**：计算理论样长（to - from），标记偏差 >1cm 的段
    - `compute_sample_length`：计算 to-from 作为 computed_sample_length，与记录值对比，偏差 >1cm 标记 deviation

本 Skill 涉及的 Repository：
- `dataset_repository.load_dataset`：以上全部 5 个 tool 均调用 — 从本地 CSV（默认 fixture 或用户上传路径）加载合并宽表

## quality-check：8 类质控检测覆盖样长、深度、岩心、坐标、角度、孔长，分 fatal/high/medium/low 四级；low 级支持预览后确认修复

- **check_sample_length**：检测样长与计算值是否一致（low，可自动修复）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_sample_length_mismatch`：读取 `sample_length_flag`，输出 deviation 行
- **check_depth_overlap**：检测相邻段深度重叠（按重叠程度分 low/medium/high）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_depth_overlap`：扫描每孔相邻行，重叠 ≤tolerance=low，>1m=high，其余=medium
- **check_depth_gap**：检测相邻段深度间隙（微小间隙可自动闭合）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_depth_gap`：扫描每孔相邻行，间隙 ≤tolerance=low（可闭合），其余=medium
- **check_invalid_depth_order**：检测起始深度 >= 终止深度的逻辑硬错误（fatal，禁止自动修复）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_invalid_depth_order`：检查 from_depth >= to_depth，标记为 fatal
- **check_core_gt_sample**：检测岩矿心长大于样长（high，不可自动修复）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_core_gt_sample`：比较 core_length 与 sample_length，超标标记为 high
- **check_coord_anomaly**：检测孔位坐标量级异常（high，可能坐标系或投影带有误）
    - `detect_coord_anomaly`：孔级检查，某孔坐标与中位数比值 >10 或 <0.1 标记为 high
- **check_angle_out_of_range**：检测 X 轴夹角是否在 [0,180] 范围内（high）
    - `detect_angle_out_of_range`：检查 x_angle 是否在 [0, 180] 内，超出标记为 high
- **check_length_inconsistency**：检测采样表、位置表、形态表三表孔长一致性
    - `detect_length_inconsistency`：对比 D1（采样表 max to_depth）/D2（collar total_depth）/D3（survey measured_depth）
- **preview_quality_fix**：预览可自动修复的低风险问题，生成 confirmation_id
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_sample_length_mismatch` + `detect_depth_overlap` + `detect_depth_gap`：检出三类 low 级问题
    - `detect_invalid_depth_order` + `detect_core_gt_sample` + `detect_coord_anomaly` + `detect_angle_out_of_range` + `detect_length_inconsistency`：检出其余五类问题（用于汇总统计）
    - `fix_sample_length`：将 sample_length 替换为 computed_sample_length
    - `fix_tiny_overlap`：等分重叠区边界，只处理 low 级
    - `close_tiny_gap`：延伸上段 to_depth 至下段 from_depth，只处理 low 级
    - `generate_repair_diff`：生成修复前后的人类可读对比文本
- **apply_quality_fix**：确认后执行低风险修复（需传入 confirmation_id）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `compute_sample_length`：计算理论样长并标记偏差
    - `detect_sample_length_mismatch` + `detect_depth_overlap` + `detect_depth_gap`：检出三类 low 级问题
    - `fix_sample_length`：将 sample_length 替换为 computed_sample_length
    - `fix_tiny_overlap`：等分重叠区边界
    - `close_tiny_gap`：延伸上段闭合微小间隙

本 Skill 涉及的 Repository：
- `dataset_repository.load_dataset`：以上全部 10 个 tool 均调用 — 加载合并宽表
- `result_repository.save_quality_report`：被 `preview_quality_fix` 调用 — 将完整质控报告（含 8 类检测结果及汇总统计）持久化为 JSON，供 delivery 打包时读取
- `result_repository.save_repair_log`：被 `apply_quality_fix` 调用 — 将修复操作日志（含 confirmation_id、修复前后值、影响钻孔）持久化为 JSON，供 delivery 打包时读取

## mineralization：基于 Au 品位识别矿化段，含夹石合并、岩性/蚀变/描述关键词加权评分、质控降级；只输出疑似结论，严禁确定性矿体词汇

- **identify_by_grade_tool**：仅品位阈值筛选，返回候选行数和总数
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `identify_by_grade`：标记 `is_candidate` 列（Au≥阈值 且 非检出限 且 非NaN）
- **merge_intervals_tool**：品位筛选 + 夹石穿越合并，样长加权平均品位
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `identify_by_grade`：标记 `is_candidate` 列
    - `merge_continuous_intervals`：单次扫描合并相邻候选段，夹石 ≤waste_thickness_m 可穿越，Σ(Au×样长)/Σ(样长) 计算品位
- **score_confidence_tool**：岩性/蚀变/描述关键词加权 + 置信评分（不含质量降级）
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `identify_by_grade`：标记 `is_candidate` 列
    - `merge_continuous_intervals`：合并相邻候选段
    - `apply_lithology_weight`：扫描区间内 lithology 列关键词命中（金矿化碎裂岩等），追加 HitEvidence
    - `apply_alteration_weight`：扫描描述列蚀变关键词命中（黄铁矿化、硅化等），追加 HitEvidence
    - `apply_description_weight`：扫描描述列矿化关键词命中（可见明金等），追加 HitEvidence
    - `score_confidence`：按证据数量(≥3)+品位(max≥1.0 或 avg≥0.5) 评 high/medium/low
    - `classify_interval_type`：置信+品位映射为 suspected_mineralization / suspected_anomaly / key_review
- **run_mineralization**：完整流程：筛选 → 合并 → 加权 → 评分 → 质控降级 → 持久化
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `identify_by_grade`：标记 `is_candidate` 列
    - `merge_continuous_intervals`：合并相邻候选段
    - `apply_lithology_weight`：岩性关键词命中加权
    - `apply_alteration_weight`：蚀变关键词命中加权
    - `apply_description_weight`：描述关键词命中加权
    - `score_confidence`：综合证据数量+品位评置信等级
    - `classify_interval_type`：判定矿化段类型
    - `compute_sample_length`：计算理论样长（供质控检测使用）
    - `detect_depth_overlap` + `detect_sample_length_mismatch` + `detect_coord_anomaly` + `detect_angle_out_of_range` + `detect_core_gt_sample` + `detect_invalid_depth_order`：跨模块复用 quality_rules 算子，对矿化段做质控降级
    - `downgrade_for_quality_issues`：矿化段与 medium+ 级质控问题重叠时降级为 review_required
    - `build_mineralized_intervals`：将中间 dict 转为 Pydantic MineralizedInterval 对象

本 Skill 涉及的 Repository：
- `dataset_repository.load_dataset`：以上全部 4 个 tool 均调用（`run_mineralization` 内部调用两次：矿化识别一次、质控检测一次）
- `result_repository.save_mineralization_result`：被 `run_mineralization` 调用 — 将矿化识别结果（含所有段、置信等级、汇总统计）持久化为 JSON，供 delivery 打包时读取

## statistics：分组统计（孔号/岩性/地层）与特征提取，含厚度分箱、有利度评分、多阈值特征对比（T006）、围岩岩性分析（T007）

- **run_group_count**：按维度（hole_id / lithology / formation_code）分组统计行数
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `group_by_dimension`：按指定列名生成 DataFrameGroupBy
    - `calculate_count`：对每组执行 size()，返回行数
- **run_group_total_thickness**：按维度分组统计累计厚度(m)
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `group_by_dimension`：按指定列名生成 DataFrameGroupBy
    - `calculate_total_thickness`：对每组累计 (to_depth - from_depth) 之和
- **run_group_avg_grade**：按维度分组统计样长加权平均 Au 品位(g/t)
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `group_by_dimension`：按指定列名生成 DataFrameGroupBy
    - `calculate_average_grade`：Σ(Au × 样长) / Σ(样长) 按组计算
- **run_group_max_grade**：按维度分组统计最高 Au 品位(g/t)
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `group_by_dimension`：按指定列名生成 DataFrameGroupBy
    - `calculate_max_grade`：对每组取 au_grade_numeric 最大值
- **run_group_avg_thickness**：按维度分组统计平均厚度(m)
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `group_by_dimension`：按指定列名生成 DataFrameGroupBy
    - `calculate_average_thickness`：对每组计算 (to_depth - from_depth) 均值
- **run_thickness_bins**：厚度分箱统计（0-2/2-5/5-10/10-20/20-50m），用于直方图
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `build_thickness_bins`：将 (to_depth - from_depth) 按指定分箱切割并计数
- **lithology_score_tool**：统计有利岩性关键词命中行数和命中率
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `score_favorable_lithology`：检查 lithology 列关键词（金矿化碎裂岩等），返回 0/1 得分
- **alteration_score_tool**：统计有利蚀变关键词命中行数和命中率
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `score_favorable_alteration`：检查描述列蚀变关键词（黄铁矿化、硅化等），返回 0/1 得分
- **prospectivity_score_tool**：综合成矿有利度评分，返回 Top N 行
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `calculate_prospectivity_score`：Au-minmax 归一化×0.5 + lithology_score×0.3 + alteration_score×0.2
- **run_feature_strength**：多阈值特征强度对比（T006），各阈值下岩性分布和关键词频率排名
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `analyze_feature_strength`：对每个 Au 阈值，排名候选行中 lithology 分布和 mineralization/alteration 关键词频率
- **run_wallrock_analysis**：围岩岩性分布分析（T007），矿化段上下盘多 buffer 距离岩性统计
    - `standardize_depth_types`：将深度列统一转为 float64
    - `normalize_au_grade`：解析 `<0.10` 格式，取检出限一半为数值
    - `identify_by_grade`：标记 `is_candidate` 列（跨模块复用 mineral_rules 算子）
    - `merge_continuous_intervals`：合并相邻候选段（跨模块复用 mineral_rules 算子）
    - `analyze_wallrock_distribution`：以各矿化段为中心，统计上盘(hanging_wall)和下盘(foot_wall)多 buffer 距离的岩性分布

本 Skill 涉及的 Repository：
- `dataset_repository.load_dataset`：以上全部 11 个 tool 均调用 — 加载合并宽表

## delivery：成果完整性检查 → 预览文件清单 → 确认后生成 ZIP，输出到前端下载目录，兼容 Leapfrog/Micromine

- **validate_delivery_readiness**：检查质控报告、矿化清单、修复日志等成果项是否就绪（无 operator，直接检测 `.deer-flow/ddprocessing/results/` 目录下由 result_repository 生成的 JSON 文件是否存在）
- **preview_delivery_package**：预览成果包文件列表和预估大小，生成 confirmation_id（无 operator）
- **build_delivery_package**：确认后生成 ZIP 成果包（需 confirmation_id），输出到 `/mnt/user-data/outputs/`（无 operator）

本 Skill 涉及的 Repository：
- `dataset_repository.load_dataset`：被 `preview_delivery_package` 和 `build_delivery_package` 调用 — 加载合并宽表（用于估算大小和导出 CSV）
- `artifact_repository.save_csv_artifact`：被 `build_delivery_package` 调用 — 将采样表 DataFrame 保存为 CSV 文件
- `artifact_repository.save_md_artifact`：被 `build_delivery_package` 调用 — 将质控报告、矿化清单、修复日志转为 Markdown 文本并保存
- `artifact_repository.save_zip_artifact`：被 `build_delivery_package` 调用 — 将所有成果文件打包为 ZIP
- `artifact_repository.get_download_ref`：被 `build_delivery_package` 调用 — 获取 ZIP 文件本地路径，用于复制到 `/mnt/user-data/outputs/`
