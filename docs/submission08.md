# 提交08 周报2与中期成果包

提交阶段：第二周第4次课  
日期：2026-12-15  
原型版本：V0.2  
题目：固定数据集上的多策略检索性能比较平台  
级别：第六题B级扩展

## 一、本周完成情况

### 1. 已完成的功能

- 固定种子数据生成；
- 10,000、50,000、100,000条数据生成；
- 五类查询与两套正式负载；
- 100条独立预热负载；
- 全表扫描基线；
- 五类索引；
- 固定容量LRU缓存；
- 三种策略结果一致性检查；
- 独立进程的计时与Python内存测量；
- QPS、平均延迟、最近秩P95和缓存统计；
- 10万条规模的正式实验与原始结果；
- Streamlit策略、规模、负载和轮次切换；
- 自动验收脚本。

### 2. 代码与运行证据

- 数据生成器：`data_generator/generate.py`
- 查询负载：`workloads/generate_queries.py`
- 基线：`engine/baseline.py`
- 索引：`engine/indexed.py`
- 缓存：`engine/cache.py`、`engine/indexed_cache.py`
- 验证器：`engine/validator.py`
- 基准运行器：`benchmark/runner.py`、`benchmark/formal_runner.py`
- 统计和监测：`benchmark/statistics.py`、`benchmark/monitor.py`
- 页面：`app/streamlit_app.py`
- 自动验收：`scripts/run_acceptance_check.py`

## 二、中期自测结果

完整自测见`docs/self-test-report.md`。

```text
自动化测试：40项通过
总体验收：6/6通过
正式实验：54/54轮成功
查询文件：54份，每份100条
三种策略：两套负载均为100/100一致
```

自动验收报告：`results/acceptance-report.json`。

功能完成矩阵见`docs/functional-completion-matrix.md`。

## 三、中期演示步骤

### 第1步 数据可复现

```powershell
python data_generator\generate.py
Get-FileHash .\data\records.csv -Algorithm SHA256
```

展示仍为100条数据且哈希与记录一致，再说明正式数据使用同一种子和生成器。

### 第2步 查询负载

```powershell
Get-Content .\workloads\manifest.json
```

说明冷查询100条全部唯一，混合热点负载75条唯一、25次重复，预热100条与正式
查询不重合。

### 第3步 三种策略结果一致

```powershell
python -m engine.validator --workload workloads\cold_unique.jsonl --include-cache --cache-capacity 32
python -m engine.validator --workload workloads\mixed_hot.jsonl --include-cache --cache-capacity 32
```

展示两套负载都是100条一致、0条不一致。

### 第4步 自动化自测

```powershell
python scripts\run_acceptance_check.py
```

展示6项检查全部通过以及`acceptance-report.json`。

### 第5步 Streamlit页面

```powershell
python -m streamlit run app\streamlit_app.py
```

现场操作：

1. 选择100,000条；
2. 选择混合热点负载；
3. 选择三种策略；
4. 展示QPS、P95、构建时间和内存；
5. 切换冷查询，展示缓存命中率变为0；
6. 切换规模，展示趋势；
7. 选择`indexed_cache`、第1轮，查看100条原始查询中20条命中。

### 第6步 结论

说明10万条数据下索引QPS约为全表扫描的32—35倍；混合热点负载中缓存相对
单纯索引提高约31.2%；冷查询没有缓存收益；索引需要约177—196ms构建时间和
约21.87MB Python追踪峰值内存。

## 四、中期答辩PPT提纲

### 第1页 团队与题目

- 马子昆负责数据与分析；
- 张钧豪负责核心算法；
- 曾子良负责测试与页面；
- 第六题B级。

### 第2页 研究问题

- 固定条件下比较三种策略；
- 先100%结果一致，再比较QPS、P95、构建时间和内存。

### 第3页 数据与负载

- 固定种子；
- 五类查询；
- 冷查询、混合热点、独立预热。

### 第4页 三种策略

- 全表扫描；
- 哈希、组合、排序与二分索引；
- 固定容量32的LRU。

### 第5页 工程架构

- 数据与负载；
- 统一接口；
- 验证器；
- 独立进程基准运行器；
- Streamlit只读页面。

### 第6页 正确性证据

- 两套100条负载三种策略一致；
- 40项自动化测试；
- 数据、负载哈希和缓存规则。

### 第7页 正式实验结果

- 3规模×2负载×3策略×3轮；
- 54轮成功；
- 展示10万条QPS、P95、构建时间和内存。

### 第8页 页面演示

- 策略切换；
- 规模切换；
- 原始逐条结果追溯。

### 第9页 已知问题与边界

- 模拟数据；
- 单机单进程；
- Python追踪内存不等于RSS；
- 缓存只在重复查询时有明显收益。

### 第10页 最后一周计划

- 三组外出互测；
- 接受三组来组测试；
- 确认和修复缺陷；
- 连续3次回归；
- 最终报告、标签和答辩。

## 五、答辩问题及整改清单

本文件形成于第二周答辩前，不能预先写虚构的教师意见。

答辩后填写：

| 编号 | 教师问题或意见 | 确认结果 | 责任人 | 修改计划 | 完成情况 |
|---:|---|---|---|---|---|
|  | 待现场记录 |  |  |  |  |

## 六、已知问题与风险

1. 正式实验目前仅3轮，结果受机器运行负载影响；
2. 还没有完成实际三组交叉互测；
3. 教师对B级范围的确认仍需真实回复记录；
4. 页面已自动启动和无界面检查，仍需现场检查投影布局；
5. 数据为合成数据，不能直接宣称企业真实性能。

这些问题不会通过修改文档措辞消失，应在互测和最终报告中保留限制说明。

## 七、最后一周计划

1. 将本原型冻结为V0.2并用于互测；
2. 测试另外3组并接受3组测试；
3. 每个缺陷记录复现步骤、证据和严重度；
4. 被测组逐项确认接受、部分接受或不接受及理由；
5. 优先修复P0和P1问题；
6. 同一功能连续执行3次回归；
7. 完成实现测试报告、互测报告和总结报告；
8. 形成V1.0标签并完成最终答辩和归档。

## 八、个人贡献记录

| 成员 | 本阶段任务 | 对应文件或提交 |
|---|---|---|
| 马子昆 | 数据与负载、配置、验收脚本、报告和功能矩阵 | `data_generator/`、`workloads/`、`scripts/`、`docs/self-test-report.md` |
| 张钧豪 | 基线、五类索引、LRU、验证器及核心算法测试 | `engine/`、`tests/test_baseline.py`、`tests/test_indexed.py`、`tests/test_cache.py` |
| 曾子良 | 基准运行器、内存监测、正式结果、Streamlit页面和互测工具 | `benchmark/`、`results/`、`app/`、`docs/mutual-test-plan.md` |

提交前由三人分别确认本人负责内容。实际答辩和互测结束后，再根据现场结果更新。
