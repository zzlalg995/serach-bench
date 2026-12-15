# 全表扫描基线开发校验

日期：2026-12-15  
执行人：张钧豪  
策略：`baseline`

## 实现内容

- 统一`SearchEngine`接口：`name()`、`build(records)`、`search(query)`；
- `search_timed(query)`使用`time.perf_counter()`返回结果和毫秒耗时；
- 全表扫描逐条检查五类查询条件；
- 返回匹配`id`的升序列表；
- 校验未知类型、负数编号、空字符串和非法范围；
- 从数据CSV读取记录并从查询JSONL读取负载。

## 演示命令

```powershell
python -m engine.baseline --limit 5
```

本次开发演示输出：

```text
strategy=baseline
records=100
query_id=1 type=region_status result_count=2 elapsed_ms=0.019800
query_id=2 type=category_eq result_count=3 elapsed_ms=0.012600
query_id=3 type=tag_prefix result_count=0 elapsed_ms=0.019500
query_id=4 type=score_range result_count=19 elapsed_ms=0.020200
query_id=5 type=tag_prefix result_count=0 elapsed_ms=0.019100
```

这些时间只用于确认程序可以测量单条查询，不能作为正式性能结果。正式实验必须
统一预热、固定查询顺序、重复至少3轮并保存原始记录。

## 自动化测试

命令：

```powershell
python -m unittest discover -s tests -v
```

结果：

```text
Ran 14 tests
OK
```

新增5项基线测试，覆盖：

- 五类查询和升序返回；
- 无匹配返回空列表；
- 非法查询类型和参数；
- 计时结果与普通查询一致；
- 未调用`build`时拒绝查询。

## 发现并修复的问题

直接运行模块时，包入口提前导入基线模块产生`RuntimeWarning`。将包入口改为
只导出统一接口后，`python -m engine.baseline --limit 5`无警告运行，14项
测试全部通过。

本记录只确认基线正确并能简单计时，不代表索引、LRU缓存和正式基准测试已经完成。
