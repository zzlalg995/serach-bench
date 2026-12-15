# LRU缓存与索引加缓存策略校验

日期：2026-12-15  
执行人：张钧豪  
策略：`indexed_cache`  
固定缓存容量：32

## 实现内容

- 使用`OrderedDict`维护最近使用顺序；
- 以规范化查询内容作为缓存键，忽略`query_id`；
- 缓存保存查询结果列表，并以副本返回，避免调用者直接修改内部条目；
- 缓存达到容量后淘汰最久未使用条目；
- 缓存容量为0时禁用存储，不发生无限增长；
- 记录容量、当前条目数、命中、未命中、插入和淘汰次数；
- `indexed_cache`未命中时调用索引版，命中时直接返回缓存结果；
- 每次`build`后清空缓存和统计。

## 三种策略一致性

### 冷查询负载

```powershell
python -m engine.validator --workload workloads\cold_unique.jsonl --include-cache --cache-capacity 32
```

结果：

```json
{
  "engines": ["baseline", "indexed", "indexed_cache"],
  "query_count": 100,
  "consistent": true,
  "mismatch_count": 0,
  "mismatches": []
}
```

### 混合热点负载

```powershell
python -m engine.validator --workload workloads\mixed_hot.jsonl --include-cache --cache-capacity 32
```

结果同样为：

```text
query_count=100，consistent=true，mismatch_count=0
```

## 缓存统计观察

在容量32、每套运行100条查询时：

```text
cold_unique  capacity=32 size=32 hits=0  misses=100 inserts=100 evictions=68
mixed_hot    capacity=32 size=32 hits=20 misses=80  inserts=80  evictions=48
```

冷查询彼此不同，因此命中为0；混合热点负载中出现20次实际命中。由于容量为32，
部分热点查询在被再次访问前已经按LRU规则淘汰，所以命中数不能直接等同于重复
位置数。该结果说明缓存命中与负载重复比例、访问顺序和容量都有关。

这里只验证正确性和缓存行为，不是正式速度比较，不能根据此记录直接报告QPS或
加速比。

## 自动化测试

命令：

```powershell
python -m unittest discover -s tests -v
```

结果：

```text
Ran 28 tests
OK
```

新增测试覆盖：

- LRU最久未使用条目淘汰；
- 容量为0时禁用存储；
- 缓存结果返回副本；
- `query_id`变化不影响相同查询的缓存键；
- 空结果可以被正确缓存并命中；
- 两套100条负载中三种策略结果完全一致；
- 冷查询无命中，混合热点负载出现真实命中。
