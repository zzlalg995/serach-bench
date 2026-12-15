# 数据目录

`records.csv`由`data_generator/generate.py`生成，不提交到Git。

默认配置生成100条记录，字段顺序固定为：

```text
id,category,region,status,score,tag
```

重复运行相同配置应得到相同SHA-256。需要其他规模时使用命令行参数
`--record-count`，不要把调试数据和正式实验结果混在一起。
