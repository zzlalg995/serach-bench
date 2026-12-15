# 系统设计文档 V1

版本：V1.0  
日期：2026-12-15  
项目：固定数据集上的多策略检索性能比较平台  
题目级别：第六题B级扩展

## 1. 设计目标

本系统的目标是建立一套可以在相同数据、相同查询、相同硬件条件下，对比以下
三种检索策略的本地实验平台：

1. `baseline`：每次查询扫描全部记录；
2. `indexed`：建立并使用索引；
3. `indexed_cache`：在索引版基础上增加固定容量LRU缓存。

设计需要同时满足：

- 三种策略结果完全一致；
- 数据和查询可以重复生成；
- 测量口径透明，不把结果检查或建索引时间混进QPS；
- 原始结果可以追溯；
- 三个没有项目经验的成员能够按模块分工和解释；
- 在指定测试机、三周时间内完成基础功能和两个扩展功能。

## 2. 设计原则

### 2.1 正确性优先

任一策略出现结果不一致时，停止性能结论并保留失败记录。必须先修复正确性，
再重新测试。

### 2.2 控制变量

数据、查询、顺序、Python版本、硬件和缓存容量统一。每个策略运行独立进程，
避免上一轮索引、缓存和内存状态影响下一轮。

### 2.3 模块隔离

数据生成、查询生成、策略实现、结果验证、基准测试和展示互不混杂。页面只
调用测试服务或读取真实结果文件，不直接在页面里写查询算法。

### 2.4 不提前引入无关技术

第一版使用Python标准库完成核心逻辑；需要有交互时采用Streamlit。不引入
MySQL、Redis、Vue、Docker或云服务器。LRU缓存由项目自己设计和解释。

### 2.5 结论可追溯

图表中的每个汇总值来自原始结果文件。原始记录保留运行编号、Git提交、数据
和查询文件哈希、重复轮次、策略及错误信息。

## 3. 功能结构图

```mermaid
flowchart TB
    A[检索性能比较平台]
    A --> B[数据与配置]
    A --> C[查询负载]
    A --> D[检索策略]
    A --> E[验证与实验]
    A --> F[结果展示]

    B --> B1[固定参数配置]
    B --> B2[模拟数据生成]
    B --> B3[数据校验与哈希]

    C --> C1[五类查询定义]
    C --> C2[冷查询负载]
    C --> C3[热点混合负载]

    D --> D1[全表扫描基线]
    D --> D2[索引查询]
    D --> D3[索引加LRU缓存]

    E --> E1[结果一致性验证]
    E --> E2[自动基准测试]
    E --> E3[内存与时间记录]

    F --> F1[策略切换页面]
    F --> F2[对比表格]
    F --> F3[图表与实验报告]
```

## 4. 总体架构图

```mermaid
flowchart LR
    subgraph UI[展示层]
        UI1[Streamlit页面]
        UI2[配置与策略选择]
    end

    subgraph APP[实验控制层]
        APP1[ExperimentRunner实验运行器]
        APP2[Benchmark基准测试]
        APP3[Validator结果验证器]
    end

    subgraph ENGINE[检索层]
        E1[SearchEngine统一接口]
        E2[Baseline全表扫描]
        E3[Indexed索引]
        E4[IndexedCache索引加缓存]
    end

    subgraph DATA[数据层]
        D1[configs配置]
        D2[data_generator数据生成器]
        D3[workloads查询负载生成器]
        D4[本地CSV与JSON数据文件]
    end

    subgraph RESULT[结果与监测]
        R1[原始CSV与JSON记录]
        R2[Stats统计汇总]
        R3[MemoryMonitor内存监测]
    end

    UI1 --> UI2
    UI2 --> APP1
    APP1 --> APP2
    APP1 --> APP3
    APP2 --> E1
    APP3 --> E1
    E1 --> E2
    E1 --> E3
    E1 --> E4
    E2 --> D4
    E3 --> D4
    E4 --> D4
    D1 --> D2
    D1 --> D3
    D2 --> D4
    D3 --> D4
    APP2 --> R1
    APP3 --> R1
    APP2 --> R3
    R1 --> R2
    R2 --> UI1
```

## 5. 查询流程图

```mermaid
flowchart TB
    A[读取查询JSON] --> B[检查查询类型与参数]
    B -->|参数错误| E[返回明确错误]
    B -->|参数有效| C[选择检索策略]
    C --> C1[baseline]
    C --> C2[indexed]
    C --> C3[indexed_cache]
    C1 --> D[执行查询]
    C2 --> D
    C3 --> D1{缓存命中?}
    D1 -->|是| F
    D1 -->|否| D[执行索引查询]
    D --> G[规范化并排序结果]
    F --> G
    G --> H[返回id升序列表或空列表]
    E --> I[记录错误原因]
```

## 6. 实验流程图

```mermaid
flowchart TB
    A[读取固定配置] --> B[生成指定规模数据]
    B --> C[计算数据SHA-256]
    C --> D[读取或生成固定查询负载]
    D --> E[计算查询文件SHA-256]
    E --> F[检查三种策略结果一致]
    F -->|不一致| G[停止正式性能实验并记录缺陷]
    F -->|一致| H[启动每种策略的独立测试进程]
    H --> I[建立所需索引并记录构建时间]
    I --> J[预热100条非正式查询]
    J --> K[按固定顺序执行正式查询]
    K --> L[保存逐条延迟、命中、淘汰与汇总]
    L --> M[重复至少3轮]
    M --> N[生成汇总表和图表]
    N --> O[根据原始记录解释结论与适用边界]
    G --> P[修复后重新执行]
    P --> F
```

## 7. 模块划分与职责

| 模块 | 主要文件 | 职责 | 负责人 |
|---|---|---|---|
| 配置管理 | `configs/project.json`、`configs/README.md` | 保存种子、规模、字段范围、缓存容量、正式轮数等 | 马子昆 |
| 数据生成 | `data_generator/generate.py` | 读取配置、生成记录、固定输出格式、返回校验信息 | 马子昆 |
| 查询负载 | `workloads/generate_queries.py` | 生成五类查询、两套负载、保存查询文件及哈希 | 马子昆 |
| 统一接口 | `engine/base.py` | 定义策略名称、结果格式和统一调用方式 | 张钧豪 |
| 全表扫描 | `engine/baseline.py` | 直接扫描全部记录并返回排序编号 | 张钧豪 |
| 索引策略 | `engine/indexed.py` | 建立五类索引并按类型查询 | 张钧豪 |
| LRU缓存 | `engine/cache.py`、`engine/indexed_cache.py` | 固定容量缓存、命中统计、LRU淘汰 | 张钧豪 |
| 结果验证 | `engine/validator.py` | 比较三种策略返回值、收集差异证据 | 曾子良 |
| 基准测试 | `benchmark/runner.py` | 控制预热、重复轮次、进程隔离和原始数据保存 | 曾子良 |
| 内存监测 | `benchmark/monitor.py` | 使用`tracemalloc`记录当前值和峰值 | 曾子良 |
| 统计汇总 | `benchmark/statistics.py` | 计算QPS、平均延迟、P95、命中率与加速比 | 曾子良 |
| 可视化 | `app/streamlit_app.py` | 选择条件、运行实验、显示真实汇总与图表 | 曾子良 |
| 测试 | `tests/` | 检查数据、查询、策略一致性和异常 | 曾子良与三人交叉检查 |
| 文档 | `docs/` | 需求、设计、测试、提交说明和贡献记录 | 马子昆统稿、三人维护 |

## 8. 数据模型设计

### 8.1 单条记录

```json
{
  "id": 0,
  "category": "c03",
  "region": "r2",
  "status": "s1",
  "score": 512,
  "tag": "tag_0147"
}
```

数据保存为CSV，列顺序固定为：

```text
id,category,region,status,score,tag
```

### 8.2 查询对象

统一使用JSON对象。字段随查询类型变化：

```json
{"query_id": 1, "type": "id_eq", "value": 125}
```

```json
{"query_id": 101, "type": "category_eq", "value": "c03"}
```

```json
{"query_id": 201, "type": "region_status", "region": "r2", "status": "s1"}
```

```json
{"query_id": 301, "type": "score_range", "min": 200, "max": 500}
```

```json
{"query_id": 401, "type": "tag_prefix", "prefix": "tag_01"}
```

### 8.3 统一查询结果

```text
list[int]，按id升序，不重复
```

无匹配返回`[]`。参数或类型错误抛出明确异常并记录原因。

## 9. 核心接口设计

### 9.1 SearchEngine接口

三种策略实现相同接口：

```python
class SearchEngine:
    def build(self, records: list[dict]) -> None:
        ...

    def search(self, query: dict) -> list[int]:
        ...

    def name(self) -> str:
        ...
```

约定：

- `build`只负责建立运行所需结构，不计入正式QPS；
- 索引版的`build`时间单独测量；
- `search`返回相同的`list[int]`；
- `search`内部不进行结果一致性验证；
- 实现不得在内部改写传入查询或数据。

### 9.2 LRU缓存接口

```python
class LRUCache:
    def get(self, key: str): ...
    def put(self, key: str, value: list[int]) -> None: ...
    def clear(self) -> None: ...
    def stats(self) -> dict: ...
```

缓存键由规范化后的查询类型和参数生成，缓存值为排序后的编号列表。
`stats()`至少包含容量、当前条目、命中、未命中、插入和淘汰次数。

### 9.3 结果验证接口

```python
def validate_engines(
    engines: list[SearchEngine],
    queries: list[dict],
) -> ValidationReport:
    ...
```

报告列出查询编号、查询类型、各策略结果、是否一致和首个差异位置。

### 9.4 实验运行接口

```python
def run_experiment(
    config: dict,
    dataset_size: int,
    workload_name: str,
    strategies: list[str],
    repeats: int,
) -> ExperimentResult:
    ...
```

实验运行器负责读取配置、验证前置条件、安排独立测试进程、保存原始结果和
生成汇总。页面不复制这套逻辑。

### 9.5 统计接口

```python
def calculate_metrics(
    latencies_ms: list[float],
    elapsed_seconds: float,
    cache_stats: dict,
) -> dict:
    ...
```

返回QPS、平均延迟、P95、命中率等；原始延迟仍由结果存储层保存。

## 10. 三种策略的数据结构

### 10.1 Baseline

- 保存原始记录列表；
- 每次查询遍历列表；
- 匹配后收集`id`并排序；
- 不使用提前建立的检索结构。

### 10.2 Indexed

- `id`：哈希字典；
- `category`：类别倒排列表；
- `region_status`：组合键倒排列表；
- `score`：按分数排序的索引和`bisect`；
- `tag`：排序标签索引和前缀二分定位。

### 10.3 IndexedCache

- 使用Indexed执行未命中查询；
- 使用固定容量LRU保存查询结果；
- 每轮开始时清空缓存；
- 预热查询不预先填充正式查询结果；
- 缓存容量由配置规定，不在运行中自动无限增长。

## 11. 基准测试设计

### 11.1 正式实验矩阵

```text
3种策略 × 3种数据规模 × 2套负载 × 至少3轮
```

目标在时间允许时扩展到5轮。开发阶段先使用100条和1000条进行正确性检查，
不使用开发数据代替正式结果。

### 11.2 进程隔离

每个“数据规模＋负载＋策略＋轮次”在独立进程中运行。进程负责：

1. 加载数据；
2. 建立策略结构；
3. 记录构建时间；
4. 预热；
5. 执行正式查询；
6. 保存逐条结果；
7. 输出该轮汇总。

这样上一轮的缓存和内存不会进入下一轮。

### 11.3 QPS与P95

QPS：

```text
正式完成查询数 ÷ 正式查询耗时
```

P95采用最近秩法：

```text
ceil(0.95 × N)位置的排序延迟
```

构建索引、预热、结果验证和写文件所有时间都不进入QPS或单条查询延迟。

### 11.4 内存测量

内核逻辑使用Python标准库，主要口径为`tracemalloc`。在独立进程开始跟踪后
加载数据并建立策略结构，记录当前值和峰值。报告需注明该值是Python追踪的
分配量，不等同于完整Windows进程物理内存。

若未来补充`psutil` RSS，另设字段并单独说明，不与`tracemalloc`混合。

## 12. 结果存储设计

### 12.1 目录约定

```text
results/
├─ raw/
│  └─ size-100000/
│     └─ mixed_hot/
│        ├─ baseline-run-01-queries.csv
│        ├─ indexed-run-01-queries.csv
│        └─ indexed_cache-run-01-queries.csv
└─ summary/
   ├─ experiment_runs.csv
   └─ experiment_summary.csv
```

### 12.2 每轮汇总字段

```text
run_id、git_commit、python_version、dataset_size、dataset_sha256
workload_name、workload_sha256、query_count、warmup_count、strategy
cache_capacity、repeat_number、index_build_time_ms、qps、mean_ms、p95_ms
tracemalloc_current_mb、tracemalloc_peak_mb、cache_hits、cache_misses
cache_evictions、success、error_message
```

### 12.3 逐条查询字段

```text
run_id、query_id、query_type、elapsed_ms、result_count、cache_hit
```

失败轮次也保存，不因结果不理想而删除。

## 13. 可视化页面设计

页面采用Streamlit，第一版只需四个区域：

1. **实验设置**：数据规模、查询负载、策略、缓存容量、重复轮数。
2. **运行状态**：当前任务、已完成轮数、错误信息。
3. **性能结果**：QPS、P95、平均延迟、内存、构建时间和命中率表格。
4. **图表与复现**：柱状图、数据量趋势图、原始结果下载和复现命令。

页面的展示数据必须来自：

- 真实执行程序得到的结果；或
- 已保存且带Git提交与哈希的原始结果。

示意截图中的虚构数字不能进入正式成果。页面不需要登录、数据库或多用户权限。

## 14. 异常处理设计

| 情况 | 处理方式 |
|---|---|
| 配置文件不存在或JSON错误 | 停止运行，提示文件路径和错误位置 |
| 数据为空 | 明确报告空数据，不把失败当作正常零结果 |
| 查询无匹配 | 返回空列表 |
| 未知查询类型 | 返回明确错误并记录 |
| 范围`min > max` | 返回参数错误 |
| 缓存容量为0 | 禁用缓存，不无限增长 |
| 策略结果不一致 | 停止性能结论，保存差异并修复 |
| 重复生成哈希不同 | 检查版本、配置和输出格式，修复后重测 |
| 某一轮超时或异常 | 保留失败记录和错误信息，不能静默删除 |

## 15. 技术选型

| 技术 | 用途 | 选择理由 |
|---|---|---|
| Python 3.12.10 | 数据生成、策略、测试与统计 | 三人已经完成环境核验，标准库足够 |
| CSV/JSON | 数据、配置、查询和结果 | 格式公开，便于检查与复现 |
| `dict` | 哈希索引、组合键索引 | 解释简单，适合等值查询 |
| `bisect` | 分数范围、标签前缀 | Python标准库二分查找 |
| `collections.OrderedDict` | LRU访问顺序 | 标准库、可解释 |
| `time.perf_counter` | 精确计时 | 单调高分辨率时钟 |
| `tracemalloc` | Python内存追踪 | 标准库且三种策略使用同一口径 |
| pytest | 自动化测试 | 适合初学者逐条运行测试 |
| Streamlit | 交互页面和图表 | 减少HTML、JavaScript和前后端分离的学习成本 |
| Git/GitHub | 版本管理和协作 | 保留真实提交、分支和贡献记录 |

暂不引入MySQL、Redis、Vue、Docker和云服务器。

## 16. 测试设计

### 16.1 数据测试

- 条数、字段、范围和唯一编号；
- 同配置重复生成的哈希一致；
- CSV生成文件不进入Git。

### 16.2 查询正确性测试

- 五类查询的已知小数据人工结果；
- 无匹配、端点、空数据和非法参数；
- 三种策略返回的类型、内容和顺序完全一致。

### 16.3 缓存测试

- 容量为零；
- 命中、未命中和插入；
- 容量满后的LRU淘汰顺序；
- 清空缓存；
- 同一查询结果不被缓存改变。

### 16.4 性能测试

- 索引构建时间独立记录；
- 预热不进入正式结果；
- 正式轮次至少3轮；
- QPS、P95和命中率与手工小样本结果一致；
- 图表追溯到原始行；
- 连续3次运行得到相同技术结论。

## 17. 需求对应关系

| 需求 | 设计模块 |
|---|---|
| FR-B-01 | Config、DataGenerator、WorkloadGenerator |
| FR-B-02 | SearchEngine、Baseline |
| FR-B-03 | Indexed、LRUCache、IndexedCache |
| FR-B-04 | Validator、ExperimentRunner、MemoryMonitor、Statistics |
| FR-B-05 | ResultStore、Streamlit页面和报告 |
| FR-E-04 | 多策略和多规模实验矩阵 |
| FR-E-05 | 页面或配置中的策略切换 |

## 18. 风险与应对

| 风险 | 影响 | 应对 |
|---|---|---|
| 教师认为当前范围不足B级 | 编码后返工 | 编码前记录教师回复 |
| 张钧豪一人承担过多算法 | 进度阻塞 | 马子昆承担数据和负载，曾子良承担测试与页面 |
| 先做十万条导致调试慢 | 正确性难核对 | 从100、1000条逐级扩大 |
| 缓存与索引效果混在一起 | 结论解释错误 | 冷查询和热点负载分开 |
| 用虚构数字做页面 | 验收失败 | 页面只绑定真实实验输出 |
| 90轮人工操作太多 | 容易漏记 | 由程序自动执行并保存原始记录 |

## 19. 后续实现顺序

1. 配置文件和数据生成器；
2. 查询负载生成器和统一接口；
3. 全表扫描基线和简单计时；
4. 单元测试与结果验证；
5. 五类索引；
6. LRU缓存；
7. 基准运行器和内存监测；
8. Streamlit页面；
9. 正式实验、互测、回归和交付。

设计以本文V1为基线。实现中发现接口确实不可用时，记录原因、变更内容和影响，
经过三人确认后形成设计文档V2，不直接修改代码约定而不留记录。
