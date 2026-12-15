# 基准测试目录

## 开发验证

默认使用100条数据、两套100条负载、三种策略和3轮重复：

```powershell
python -m benchmark.runner
```

指定输出位置：

```powershell
python -m benchmark.runner --repeats 1 --output-dir C:\temp\search-bench-pilot
```

运行器为每次“负载、策略、轮次”的组合启动独立的计时进程和独立的内存进程。
输出包括：

```text
raw/<workload>/<strategy>/run-01-queries.csv
raw/<workload>/<strategy>/run-01-timing.json
raw/<workload>/<strategy>/run-01-memory.json
raw/runs.csv
summary/aggregate.csv
```

- 计时进程记录索引构建时间、逐条延迟、QPS和P95；
- 内存进程使用`tracemalloc`单独记录当前值和峰值；
- 预热使用独立负载，之后重新创建被测策略，正式缓存从空开始；
- `summary/aggregate.csv`对同一负载和策略的多个轮次取中位数；
- 原始结果不删除失败或较慢轮次。

开发阶段的小数据结果只用于检查工具，不得作为正式性能结论。
