#!/usr/bin/env python3
import argparse
import dataclasses
import datetime as dt
import glob
import json
import os
import re
import statistics
import textwrap
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


@dataclasses.dataclass
class ResultRow:
    source_file: str
    status: str
    iterations: int | None
    duration_seconds: float | None
    collect_status: str
    test_status: str
    line_coverage: float | None
    function_coverage: float | None
    stop_reason: str

    @property
    def coverage_pass(self) -> bool:
        if self.line_coverage is None:
            return False
        return self.line_coverage > 60.0

    @property
    def status_category(self) -> str:
        if "语法/导入错误" in self.status:
            return "语法或导入错误"
        if "达到最大迭代次数" in self.status:
            return "达到最大迭代次数"
        if "成功" in self.status and self.test_status == "success":
            return "成功"
        if "成功" in self.status and self.test_status == "partial":
            return "部分成功"
        return "其他"

    @property
    def risk_level(self) -> str:
        if self.status_category in {"语法或导入错误", "达到最大迭代次数"}:
            return "高"
        if self.line_coverage is None or self.line_coverage <= 60.0:
            return "高"
        if self.test_status == "partial":
            return "中"
        return "低"


@dataclasses.dataclass
class LogInsight:
    log_path: str | None
    total_rounds: int
    agent_counts: dict[str, int]
    pytest_passed: int | None
    pytest_failed: int | None
    coverage_values: list[float]
    error_types: dict[str, int]
    decisions: list[str]
    key_findings: list[str]
    improvement_hints: list[str]
    llm_analysis: str
    first_run_claim_count: int
    rerun_claim_count: int
    iteration_inconsistency: bool
    iteration_markers: list[int]
    coverage_stagnation: bool


def parse_percent(value: str) -> float | None:
    value = value.strip()
    if not value or value in {"N/A", "NA", "-"}:
        return None
    if value.endswith("%"):
        try:
            return float(value[:-1].strip())
        except ValueError:
            return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_int(value: str) -> int | None:
    value = value.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def parse_float(value: str) -> float | None:
    value = value.strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_result_rows(result_text: str) -> list[ResultRow]:
    rows: list[ResultRow] = []
    pattern = re.compile(
        r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|?$"
    )
    for raw_line in result_text.splitlines():
        line = raw_line.rstrip()
        match = pattern.match(line)
        if not match:
            continue
        source, status, iterations, duration, collect_s, test_s, line_cov, func_cov, stop_reason = match.groups()
        source = source.strip()
        if source in {"文件", "------"}:
            continue
        rows.append(
            ResultRow(
                source_file=source,
                status=status.strip(),
                iterations=parse_int(iterations),
                duration_seconds=parse_float(duration),
                collect_status=collect_s.strip(),
                test_status=test_s.strip(),
                line_coverage=parse_percent(line_cov),
                function_coverage=parse_percent(func_cov),
                stop_reason=stop_reason.strip(),
            )
        )
    return rows


def find_log_for_source(log_dir: Path, source_file: str) -> Path | None:
    stem = source_file.replace("/", "_").replace("\\", "_")
    pattern = str(log_dir / f"{stem}_*.log")
    candidates = [Path(p) for p in glob.glob(pattern)]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def source_to_report_name(source_file: str) -> str:
    normalized = source_file.replace("/", "_").replace("\\", "_")
    if "." in normalized:
        normalized = normalized.rsplit(".", 1)[0]
    return normalized + "_analysis.md"


def compact_log_for_llm(log_text: str, max_lines: int = 220) -> str:
    keywords = (
        "启动 Agent",
        "Pytest",
        "pytest",
        "tests passed",
        "passed,",
        "failed",
        "FAIL",
        "PASSED",
        "ERROR",
        "Traceback",
        "go test",
        "ctest",
        "mvn test",
        "gradle test",
        "BUILD FAILURE",
        "BUILD SUCCESS",
        "Coverage",
        "line coverage",
        "Line coverage",
        "Termination Decision",
        "Next Steps",
        "Hints",
        "Summary",
        "build_status",
        "test_status",
    )
    selected: list[str] = []
    for line in log_text.splitlines():
        if any(k in line for k in keywords):
            selected.append(line.strip())
    head = [line.strip() for line in log_text.splitlines()[:80] if line.strip()]
    tail = [line.strip() for line in log_text.splitlines()[-80:] if line.strip()]
    merged = head + selected + tail
    dedup: list[str] = []
    seen = set()
    for item in merged:
        if item in seen:
            continue
        seen.add(item)
        dedup.append(item)
        if len(dedup) >= max_lines:
            break
    return "\n".join(dedup)


def call_qwen_analysis(
    api_key: str | None,
    model: str,
    source_file: str,
    row: ResultRow,
    compact_log: str,
    base_url: str,
    extra_signals: str,
) -> str:
    if not api_key:
        return ""
    prompt = textwrap.dedent(
        f"""
        你是资深测试工程与Agent流程优化专家。请分析以下日志，输出中文Markdown，结构固定：
        1) 关键问题概览（3-6条）
        2) 根因分析（流程/提示词/测试设计/环境隔离）
        3) 证据点（引用日志现象，不要编造）
        4) 下一轮可执行改进方案（至少8条，按优先级）
        5) 对生成Agent提示词的改写建议（给出可直接使用的提示词片段）

        目标源码: {source_file}
        结果状态: {row.status}
        行覆盖率: {row.line_coverage if row.line_coverage is not None else "N/A"}%
        测试状态: {row.test_status}
        停止原因: {row.stop_reason}
        规则引擎额外信号: {extra_signals}

        日志摘要:
        {compact_log}
        """
    ).strip()
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你输出专业、客观、可执行的工程分析，避免空话。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
        obj = json.loads(body)
        return obj["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
        return ""


def extract_coverage_series(log_text: str) -> list[float]:
    points: list[tuple[int, float]] = []
    for m in re.finditer(r"Line coverage:\s*([0-9]+(?:\.[0-9]+)?)%", log_text):
        points.append((m.start(), float(m.group(1))))
    for m in re.finditer(r"line coverage:\s*([0-9]+(?:\.[0-9]+)?)%", log_text):
        points.append((m.start(), float(m.group(1))))
    for m in re.finditer(r"Line Rate[^0-9]*([0-9]*\.?[0-9]+)", log_text):
        raw = float(m.group(1))
        points.append((m.start(), raw * 100 if raw <= 1 else raw))
    for m in re.finditer(r"line_rate\s*(?:is|:)\s*([0-9]*\.?[0-9]+)", log_text):
        raw = float(m.group(1))
        points.append((m.start(), raw * 100 if raw <= 1 else raw))
    for m in re.finditer(r'"line_rate"\s*:\s*([0-9]*\.?[0-9]+)', log_text):
        raw = float(m.group(1))
        points.append((m.start(), raw * 100 if raw <= 1 else raw))
    points.sort(key=lambda x: x[0])
    return [round(v, 4) for _, v in points]


def extract_iteration_markers(log_text: str) -> list[int]:
    vals = [int(x) for x in re.findall(r"Iteration[^0-9]*([0-9]+)", log_text)]
    vals.extend(int(x) for x in re.findall(r"`iteration`\s+field[^0-9]*`([0-9]+)`", log_text))
    vals.extend(int(x) for x in re.findall(r'"iteration"\s*:\s*([0-9]+)', log_text))
    return vals


def analyze_log_text(
    log_text: str,
) -> tuple[dict[str, int], int, int | None, int | None, list[float], list[str], list[str], int, int, bool, list[int], bool]:
    agent_counts = Counter(re.findall(r"启动 Agent:\s*([^\n]+)", log_text))
    total_rounds = sum(agent_counts.values())
    passed_failed_match = re.findall(r"(\d+)\s+passed,\s+(\d+)\s+failed", log_text)
    testx_match = re.findall(r"(\d+)\s+tests passed(?:,\s*(\d+)\s+tests failed)?", log_text, flags=re.IGNORECASE)
    passed = failed = None
    if passed_failed_match:
        p, f = passed_failed_match[-1]
        passed, failed = int(p), int(f)
    elif testx_match:
        p, f = testx_match[-1]
        passed = int(p)
        failed = int(f) if f else 0
    coverage_values = extract_coverage_series(log_text)
    decisions = re.findall(r"Decision.*", log_text)
    hints = re.findall(r'Add a test for\s+`?([A-Za-z0-9_\.]+)', log_text)
    first_run_claim_count = len(re.findall(r"Since this is a first run", log_text, flags=re.IGNORECASE))
    rerun_claim_count = len(re.findall(r"re-run|This is a re-run", log_text, flags=re.IGNORECASE))
    generate_rounds = len(re.findall(r"启动 Agent:\s*python-agent-generate", log_text))
    iteration_inconsistency = first_run_claim_count > 0 and (rerun_claim_count > 0 or generate_rounds >= 2)
    iteration_markers = extract_iteration_markers(log_text)
    coverage_stagnation = False
    if len(coverage_values) >= 2 and max(coverage_values) - min(coverage_values) <= 0.2:
        coverage_stagnation = True
    if len(iteration_markers) >= 2 and coverage_values:
        if len(set(round(v, 2) for v in coverage_values)) == 1 and max(iteration_markers) > min(iteration_markers):
            coverage_stagnation = True
    return (
        dict(agent_counts),
        total_rounds,
        passed,
        failed,
        coverage_values,
        decisions[-5:],
        hints,
        first_run_claim_count,
        rerun_claim_count,
        iteration_inconsistency,
        iteration_markers,
        coverage_stagnation,
    )


def collect_error_types(log_text: str) -> dict[str, int]:
    signatures = [
        "IndentationError",
        "ModuleNotFoundError",
        "KeyError",
        "AssertionError",
        "AttributeError",
        "SyntaxError",
        "TypeError",
        "ValueError",
        "ImportError",
    ]
    counts = {s: len(re.findall(re.escape(s), log_text)) for s in signatures}
    return {k: v for k, v in counts.items() if v > 0}


def build_fallback_findings(
    row: ResultRow,
    error_types: dict[str, int],
    agent_counts: dict[str, int],
    total_rounds: int,
    iteration_inconsistency: bool,
    first_run_claim_count: int,
    rerun_claim_count: int,
    coverage_stagnation: bool,
    iteration_markers: list[int],
    coverage_values: list[float],
) -> tuple[list[str], list[str]]:
    findings: list[str] = []
    improvements: list[str] = []
    if row.status_category == "达到最大迭代次数":
        findings.append("流程在最大迭代次数处提前终止，覆盖率提升机制未形成闭环。")
        improvements.append("增加早停判定：连续两轮覆盖率提升小于2%时切换到定向补测策略。")
    if row.status_category == "语法或导入错误":
        findings.append("测试收集阶段出现语法或导入错误，导致后续覆盖率阶段失真。")
        improvements.append("在生成后强制执行 python -m py_compile 与最小化 pytest --collect-only。")
    if row.line_coverage is None or row.line_coverage <= 60:
        findings.append("行覆盖率未达到合格线（>60%），当前测试对关键路径覆盖不足。")
        improvements.append("对未覆盖函数生成按函数粒度的测试计划，并要求每条路径至少一个断言。")
    if "python-agent-validate" in agent_counts and "python-agent-coverage" in agent_counts:
        findings.append("验证与覆盖分析均执行，但失败修复主要集中在 mock 断言层，未触达核心业务路径。")
        improvements.append("减少过度 Mock，优先使用真实对象和最小集成上下文。")
    if total_rounds >= 6:
        findings.append("多轮重复执行但关键失败类型未收敛，存在提示词驱动的重复修补。")
        improvements.append("引入失败聚类摘要，禁止同类失败连续两轮重复修复策略。")
    if iteration_inconsistency:
        findings.append(
            f"检测到迭代状态叙述冲突：first run 声明 {first_run_claim_count} 次，但日志同时出现 re-run 证据 {rerun_claim_count} 次或多次 generate。"
        )
        improvements.append("在 generate 阶段强制先读取 context.iteration，并把迭代号写入每轮计划首行，禁止固定模板 first-run 话术。")
    if coverage_stagnation:
        markers_text = "、".join(str(x) for x in iteration_markers) if iteration_markers else "未知"
        curve_text = "、".join(f"{x:.2f}%" for x in coverage_values[:8]) if coverage_values else "未知"
        findings.append(f"检测到覆盖率停滞：迭代标记 {markers_text} 期间覆盖率曲线基本不变（{curve_text}）。")
        improvements.append("将覆盖率增益作为硬约束：若两轮内无增益，必须切换策略到未覆盖函数最小可执行路径测试。")
    if error_types:
        findings.append("日志中的主要异常类型包括：" + "、".join(f"{k}×{v}" for k, v in error_types.items()))
    if not improvements:
        improvements.append("补充失败用例到回归清单并做失败原因分类，形成可追踪优化闭环。")
    return findings, improvements


def render_per_file_report(
    row: ResultRow,
    insight: LogInsight,
    output_path: Path,
) -> None:
    coverage_text = "N/A" if row.line_coverage is None else f"{row.line_coverage:.1f}%"
    function_cov_text = "N/A" if row.function_coverage is None else f"{row.function_coverage:.1f}%"
    pytest_text = "N/A"
    if insight.pytest_passed is not None:
        pytest_text = f"{insight.pytest_passed} passed / {insight.pytest_failed or 0} failed"
    coverage_curve = "、".join(f"{v:.2f}%" for v in insight.coverage_values) if insight.coverage_values else "未提取到"
    errors = "、".join(f"{k}×{v}" for k, v in insight.error_types.items()) if insight.error_types else "未发现显式异常关键词"
    decisions = "\n".join(f"- {d}" for d in insight.decisions) if insight.decisions else "- 未提取到明确决策语句"
    findings = "\n".join(f"- {f}" for f in insight.key_findings)
    improvements = "\n".join(f"- {h}" for h in insight.improvement_hints)
    llm_text = insight.llm_analysis if insight.llm_analysis else "（未调用或调用大模型失败，以下结论由规则引擎生成）"
    content = f"""# 单文件日志分析：{row.source_file}

## 基本信息

| 项目 | 值 |
|---|---|
| 源文件 | {row.source_file} |
| 结果状态 | {row.status} |
| 状态类别 | {row.status_category} |
| 迭代次数 | {row.iterations if row.iterations is not None else "N/A"} |
| 耗时 | {row.duration_seconds if row.duration_seconds is not None else "N/A"} s |
| 行覆盖率 | {coverage_text} |
| 函数覆盖率 | {function_cov_text} |
| 覆盖率判定（>60%合格） | {"合格" if row.coverage_pass else "不合格"} |
| 风险等级 | {row.risk_level} |
| 日志文件 | {insight.log_path or "未找到对应日志"} |

## 日志提取摘要

- Agent 轮次总数：{insight.total_rounds}
- Agent 执行分布：{json.dumps(insight.agent_counts, ensure_ascii=False)}
- 最近测试结果：{pytest_text}
- 覆盖率轨迹：{coverage_curve}
- 主要异常：{errors}
- 停止原因：{row.stop_reason}
- 迭代标记：{"、".join(str(x) for x in insight.iteration_markers) if insight.iteration_markers else "未提取到"}
- 迭代叙述冲突：{"是" if insight.iteration_inconsistency else "否"}（first run={insight.first_run_claim_count}, re-run={insight.rerun_claim_count}）
- 覆盖率停滞：{"是" if insight.coverage_stagnation else "否"}

## 关键决策片段

{decisions}

## 规则引擎分析结论

{findings}

## 建议改进方向

{improvements}

## 大模型深度分析（Qwen）

{llm_text}
"""
    output_path.write_text(content, encoding="utf-8")


def write_overall_summary(rows: list[ResultRow], insights: dict[str, LogInsight], output_path: Path) -> None:
    category_counter = Counter(r.status_category for r in rows)
    pass_rows = [r for r in rows if r.coverage_pass]
    fail_rows = [r for r in rows if not r.coverage_pass]
    avg_duration = statistics.mean([r.duration_seconds for r in rows if r.duration_seconds is not None]) if rows else 0.0
    error_counter = Counter()
    for r in rows:
        ins = insights.get(r.source_file)
        if ins:
            error_counter.update(ins.error_types)
    inconsistent_count = sum(1 for ins in insights.values() if ins.iteration_inconsistency)
    stagnation_count = sum(1 for ins in insights.values() if ins.coverage_stagnation)
    top_errors = "、".join(f"{k}×{v}" for k, v in error_counter.most_common(8)) if error_counter else "无"
    group_by_risk = defaultdict(list)
    for r in rows:
        group_by_risk[r.risk_level].append(r.source_file)
    fail_list = "\n".join(f"- {r.source_file}（{r.line_coverage if r.line_coverage is not None else 'N/A'}%）" for r in fail_rows)
    pass_list = "\n".join(f"- {r.source_file}（{r.line_coverage:.1f}%）" for r in pass_rows if r.line_coverage is not None)
    content = f"""# 智能日志分析总结

生成时间：{dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 结果分类统计

- 总文件数：{len(rows)}
- 覆盖率合格（>60%）：{len(pass_rows)}
- 覆盖率不合格（<=60%或N/A）：{len(fail_rows)}
- 平均耗时：{avg_duration:.1f} 秒
- 状态分类：{json.dumps(category_counter, ensure_ascii=False)}
- 高频异常：{top_errors}
- 迭代叙述冲突文件数：{inconsistent_count}
- 覆盖率停滞文件数：{stagnation_count}

## 覆盖率不合格清单（重点关注）

{fail_list if fail_list else "- 无"}

## 覆盖率合格清单

{pass_list if pass_list else "- 无"}

## 风险分层

- 高风险：{len(group_by_risk["高"])} 个
- 中风险：{len(group_by_risk["中"])} 个
- 低风险：{len(group_by_risk["低"])} 个

## 全局改进建议

- 在生成后增加静态语法检查与最小收集检查，先保证可执行再进入覆盖率阶段。
- 为 validate 阶段增加失败聚类，把同类失败一次性修复，避免多轮重复“修补-重跑”。
- 在 coverage 阶段引入“未覆盖函数->测试任务”映射模板，要求每个函数最少一条真实断言。
- 对关键模块采用分层测试策略：纯函数单测 + 轻量集成测试，减少 mock 误导。
- 增加迭代终止策略：覆盖率低于阈值且连续两轮提升不足时，切换策略而非继续原路径。
"""
    output_path.write_text(content, encoding="utf-8")


def run_analysis(
    result_file: Path,
    log_dir: Path,
    output_dir: Path,
    api_key: str | None,
    model: str,
    base_url: str,
) -> None:
    result_text = result_file.read_text(encoding="utf-8")
    rows = parse_result_rows(result_text)
    if not rows:
        raise RuntimeError("未从结果文件中解析到任何有效数据行，请检查 result 文件格式。")
    rows_to_analyze = [r for r in rows if not r.coverage_pass]
    per_file_dir = output_dir / "per_file"
    per_file_dir.mkdir(parents=True, exist_ok=True)
    for old_report in per_file_dir.glob("*_analysis.md"):
        old_report.unlink(missing_ok=True)
    insights: dict[str, LogInsight] = {}
    for row in rows_to_analyze:
        log_path = find_log_for_source(log_dir, row.source_file)
        agent_counts: dict[str, int] = {}
        total_rounds = 0
        pytest_passed = pytest_failed = None
        coverage_values: list[float] = []
        decisions: list[str] = []
        hints: list[str] = []
        error_types: dict[str, int] = {}
        llm_analysis = ""
        first_run_claim_count = 0
        rerun_claim_count = 0
        iteration_inconsistency = False
        iteration_markers: list[int] = []
        coverage_stagnation = False
        if log_path and log_path.exists():
            log_text = log_path.read_text(encoding="utf-8", errors="ignore")
            (
                agent_counts,
                total_rounds,
                pytest_passed,
                pytest_failed,
                coverage_values,
                decisions,
                hints,
                first_run_claim_count,
                rerun_claim_count,
                iteration_inconsistency,
                iteration_markers,
                coverage_stagnation,
            ) = analyze_log_text(log_text)
            error_types = collect_error_types(log_text)
            compact = compact_log_for_llm(log_text)
            extra_signals = (
                f"iteration_inconsistency={iteration_inconsistency}; "
                f"first_run_claim_count={first_run_claim_count}; "
                f"rerun_claim_count={rerun_claim_count}; "
                f"coverage_stagnation={coverage_stagnation}; "
                f"iteration_markers={iteration_markers}; "
                f"coverage_points={coverage_values[:10]}"
            )
            if api_key:
                llm_analysis = call_qwen_analysis(
                    api_key=api_key,
                    model=model,
                    source_file=row.source_file,
                    row=row,
                    compact_log=compact,
                    base_url=base_url,
                    extra_signals=extra_signals,
                )
        findings, improvements = build_fallback_findings(
            row=row,
            error_types=error_types,
            agent_counts=agent_counts,
            total_rounds=total_rounds,
            iteration_inconsistency=iteration_inconsistency,
            first_run_claim_count=first_run_claim_count,
            rerun_claim_count=rerun_claim_count,
            coverage_stagnation=coverage_stagnation,
            iteration_markers=iteration_markers,
            coverage_values=coverage_values,
        )
        if hints:
            improvements.append("日志中已有改进提示涉及：" + "、".join(sorted(set(hints))[:10]))
        insight = LogInsight(
            log_path=str(log_path) if log_path else None,
            total_rounds=total_rounds,
            agent_counts=agent_counts,
            pytest_passed=pytest_passed,
            pytest_failed=pytest_failed,
            coverage_values=coverage_values,
            error_types=error_types,
            decisions=decisions,
            key_findings=findings,
            improvement_hints=improvements,
            llm_analysis=llm_analysis,
            first_run_claim_count=first_run_claim_count,
            rerun_claim_count=rerun_claim_count,
            iteration_inconsistency=iteration_inconsistency,
            iteration_markers=iteration_markers,
            coverage_stagnation=coverage_stagnation,
        )
        insights[row.source_file] = insight
        target_name = source_to_report_name(row.source_file)
        render_per_file_report(row, insight, per_file_dir / target_name)
    write_overall_summary(rows_to_analyze, insights, output_dir / "summary.md")


def main() -> None:
    parser = argparse.ArgumentParser(description="多Agent日志智能分析器")
    parser.add_argument("--result-file", default="logs/result_multiagent.md", help="结果文档路径")
    parser.add_argument("--log-dir", default="logs", help="日志目录")
    parser.add_argument("--output-dir", default="analysis_output_logs", help="输出目录")
    parser.add_argument("--model", default="qwen3.5-flash", help="大模型名称")
    parser.add_argument(
        "--base-url",
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        help="阿里百炼兼容接口基础地址",
    )
    parser.add_argument("--api-key", default=None, help="可选，未传则从 DASHSCOPE_API_KEY 读取")
    args = parser.parse_args()

    api_key = args.api_key or os.getenv("DASHSCOPE_API_KEY")
    run_analysis(
        result_file=Path(args.result_file),
        log_dir=Path(args.log_dir),
        output_dir=Path(args.output_dir),
        api_key=api_key,
        model=args.model,
        base_url=args.base_url,
    )
    print("分析完成。输出目录：", Path(args.output_dir).resolve())


if __name__ == "__main__":
    main()
