# 配置目录

`project.json`保存数据生成所需的固定参数：

- `seed`：随机种子；
- `record_count`：记录数；
- `category_count`：类别数；
- `region_count`：区域数；
- `status_count`：状态数；
- `score_min`、`score_max`：分数范围；
- `tag_count`：标签种类数；
- `output_path`：CSV输出位置。
- `workload_seed`：查询负载随机种子；
- `queries_per_type`：每类查询数量；
- `hot_pool_size_per_type`：每类热点查询池大小；
- `mixed_hot_ratio`：混合热点负载的热点位置比例；
- `warmup_query_count`：独立预热查询数量；
- `cache_capacity`：索引加缓存策略的固定LRU容量；
- `cold_unique_output`、`mixed_hot_output`：两套查询负载文件；
- `warmup_output`：独立预热查询文件；
- `workload_manifest_output`：查询负载清单文件。

默认保留100条数据，用于人工核对和开发调试。需要使用1,000、10,000、
50,000和100,000条规模时，可以修改配置，也可以使用命令行参数
`--record-count`。正式实验结果必须记录实际使用的规模。

配置提交到Git。修改固定字段、种子或分布算法前，应记录原因并重新检查历史结果
是否仍然可比。
