"""Streamlit page for exploring saved formal benchmark results."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from app.data_view import (
    available_sizes,
    available_strategies,
    available_workloads,
    filter_aggregate,
    load_aggregate,
    load_query_trace,
    repeat_options,
)


ROOT = Path(__file__).resolve().parents[1]
RESULTS_ROOT = ROOT / "results" / "formal-20261215"
AGGREGATE_PATH = RESULTS_ROOT / "summary" / "aggregate.csv"
MANIFEST_PATH = RESULTS_ROOT / "summary" / "experiment_manifest.json"

STRATEGY_LABELS = {
    "baseline": "全表扫描",
    "indexed": "索引检索",
    "indexed_cache": "索引＋缓存",
}
WORKLOAD_LABELS = {
    "cold_unique": "冷查询（无重复）",
    "mixed_hot": "混合热点查询",
}


def load_results() -> tuple[list[dict], dict]:
    rows = load_aggregate(AGGREGATE_PATH)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return rows, manifest


def load_trace(dataset_size: int, workload: str, strategy: str, repeat: int) -> list[dict]:
    return load_query_trace(
        RESULTS_ROOT,
        dataset_size=dataset_size,
        workload_name=workload,
        strategy=strategy,
        repeat=repeat,
    )


st.set_page_config(
    page_title="检索性能对比实验平台",
    page_icon="📊",
    layout="wide",
)

st.title("检索性能对比实验平台")
st.caption("所有结果只读自 results/formal-20261215，不重新估算或编造性能数字。")

try:
    rows, manifest = load_results()
except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
    st.error(f"正式结果读取失败：{error}")
    st.stop()

sizes = available_sizes(rows)
workloads = available_workloads(rows)
strategies = available_strategies(rows)

with st.sidebar:
    st.header("实验条件")
    dataset_size = st.selectbox(
        "数据规模",
        sizes,
        index=len(sizes) - 1,
        format_func=lambda value: f"{value:,} 条",
    )
    workload_name = st.selectbox(
        "查询负载",
        workloads,
        format_func=lambda value: WORKLOAD_LABELS.get(value, value),
    )
    selected_strategies = st.multiselect(
        "检索策略",
        strategies,
        default=strategies,
        format_func=lambda value: STRATEGY_LABELS.get(value, value),
    )
    if st.button("刷新实验结果"):
        st.rerun()
    st.divider()
    st.caption(f"正式运行数：{manifest['completed_run_count']}")
    st.caption(f"重复轮数：{manifest['repeats']}")
    st.caption(f"缓存容量：{manifest['cache_capacity']}")

if not selected_strategies:
    st.warning("请至少选择一种检索策略。")
    st.stop()

selected = filter_aggregate(
    rows,
    dataset_size=dataset_size,
    workload_name=workload_name,
    strategies=selected_strategies,
)

st.subheader(
    f"{dataset_size:,} 条数据｜{WORKLOAD_LABELS.get(workload_name, workload_name)}"
)

metric_columns = st.columns(len(selected))
for column, row in zip(metric_columns, selected):
    column.metric(
        STRATEGY_LABELS.get(row["strategy"], row["strategy"]),
        f"{row['qps']:,.0f} QPS",
        f"P95 {row['p95_ms']:.2f} ms",
    )

display = pd.DataFrame(
    [
        {
            "策略": STRATEGY_LABELS.get(row["strategy"], row["strategy"]),
            "策略代码": row["strategy"],
            "QPS": round(float(row["qps"]), 2),
            "平均延迟(ms)": round(float(row["mean_ms"]), 3),
            "P95(ms)": round(float(row["p95_ms"]), 3),
            "建索引时间(ms)": round(float(row["build_time_ms"]), 3),
            "Python当前内存(MB)": round(float(row["tracemalloc_current_mb"]), 3),
            "Python峰值内存(MB)": round(float(row["tracemalloc_peak_mb"]), 3),
            "缓存命中率": (
                f"{float(row['cache_hit_rate']) * 100:.1f}%"
                if row.get("cache_hit_rate") not in {"", None}
                else "无缓存"
            ),
        }
        for row in selected
    ]
)
st.dataframe(display, hide_index=True)

left, right = st.columns(2)
with left:
    st.markdown("#### 查询吞吐量 QPS")
    qps_chart = pd.DataFrame(
        {
            "策略": [STRATEGY_LABELS.get(row["strategy"], row["strategy"]) for row in selected],
            "QPS": [float(row["qps"]) for row in selected],
        }
    ).set_index("策略")
    st.bar_chart(qps_chart)

with right:
    st.markdown("#### P95延迟")
    p95_chart = pd.DataFrame(
        {
            "策略": [STRATEGY_LABELS.get(row["strategy"], row["strategy"]) for row in selected],
            "P95延迟(ms)": [float(row["p95_ms"]) for row in selected],
        }
    ).set_index("策略")
    st.bar_chart(p95_chart)

left, right = st.columns(2)
with left:
    st.markdown("#### 建索引时间")
    build_chart = pd.DataFrame(
        {
            "策略": [STRATEGY_LABELS.get(row["strategy"], row["strategy"]) for row in selected],
            "构建时间(ms)": [float(row["build_time_ms"]) for row in selected],
        }
    ).set_index("策略")
    st.bar_chart(build_chart)

with right:
    st.markdown("#### Python追踪的内存峰值")
    memory_chart = pd.DataFrame(
        {
            "策略": [STRATEGY_LABELS.get(row["strategy"], row["strategy"]) for row in selected],
            "内存峰值(MB)": [float(row["tracemalloc_peak_mb"]) for row in selected],
        }
    ).set_index("策略")
    st.bar_chart(memory_chart)

st.subheader("不同数据规模的QPS趋势")
trend_rows = [
    row
    for row in rows
    if row["workload_name"] == workload_name
    and row["strategy"] in selected_strategies
]
trend_frame = pd.DataFrame(
    [
        {
            "数据规模": int(row["dataset_size"]),
            "策略": STRATEGY_LABELS.get(row["strategy"], row["strategy"]),
            "QPS": float(row["qps"]),
        }
        for row in trend_rows
    ]
)
trend = trend_frame.pivot_table(
    index="数据规模",
    columns="策略",
    values="QPS",
    aggfunc="first",
).sort_index()
st.line_chart(trend)

cache_rows = [row for row in selected if row["strategy"] == "indexed_cache"]
if cache_rows:
    cache = cache_rows[0]
    st.subheader("当前缓存的命中与淘汰")
    cache_columns = st.columns(4)
    cache_columns[0].metric("命中率", f"{float(cache['cache_hit_rate']) * 100:.1f}%")
    cache_columns[1].metric("命中次数", f"{int(float(cache['cache_hits']))}")
    cache_columns[2].metric("未命中次数", f"{int(float(cache['cache_misses']))}")
    cache_columns[3].metric("淘汰次数", f"{int(float(cache['cache_evictions']))}")

st.subheader("逐条查询结果追溯")
trace_columns = st.columns(2)
with trace_columns[0]:
    trace_strategy = st.selectbox(
        "查看策略",
        selected_strategies,
        format_func=lambda value: STRATEGY_LABELS.get(value, value),
    )
with trace_columns[1]:
    trace_repeat = st.selectbox(
        "查看轮次",
        repeat_options(manifest),
    )

try:
    trace = pd.DataFrame(
        load_trace(dataset_size, workload_name, trace_strategy, trace_repeat)
    )
except FileNotFoundError as error:
    st.error(str(error))
else:
    st.caption(f"共{trace.shape[0]}条正式查询；该表来自对应轮次的原始CSV。")
    st.dataframe(trace, hide_index=True, height=360)

with st.expander("数据来源和适用边界"):
    st.markdown(
        """
- 数据是固定种子生成的模拟数据，不代表某家企业的真实生产环境。
- QPS、P95、建索引时间来自独立计时进程。
- 内存使用`tracemalloc`在独立进程中测量，只代表Python追踪到的分配。
- 缓存命中依赖查询重复比例、访问顺序和固定容量。
- QPS不包含建索引时间；建索引时间单独展示。
- 本页面不实现并发查询、模型压缩或边缘推理。
        """
    )
    st.json(manifest)
