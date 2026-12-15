# 查询负载目录

运行：

```powershell
python workloads\generate_queries.py
```

生成文件：

- `cold_unique.jsonl`：100条冷查询，每类20条，全部不重复；
- `mixed_hot.jsonl`：100条混合负载，每类20条，含固定热点重复查询；
- `manifest.json`：记录固定种子、类型数量、唯一查询数、重复次数和SHA-256。

五类查询为`id_eq`、`category_eq`、`region_status`、`score_range`和
`tag_prefix`。三类负载文件用于固定实验输入，不保存任何实验结果。

冷查询每类20条是为了在上限为20的类别取值空间内保持全部不重复。正式实验时
三种策略`baseline`、`indexed`和`indexed_cache`必须使用完全相同的负载文件和
顺序。
