# 索引版开发校验

日期：2026-12-15  
执行人：张钧豪  
策略：`indexed`

## 实现内容

索引版实现与基线相同的`build`、`search`和`search_timed`接口，建立：

- 编号哈希字典；
- 类别倒排列表；
- 区域和状态组合倒排列表；
- 按分数排序的数组，并使用`bisect_left`、`bisect_right`查询闭区间；
- 按标签排序的数组，并使用二分查找确定前缀范围。

每组倒排编号按升序保存。范围查询和前缀查询在取得候选编号后再次排序，确保
返回结果与基线都采用`id`升序。

## 一致性验证工具

`engine/validator.py`只比较查询结果，不做性能计时。执行：

```powershell
python -m engine.validator
```

结果：

```json
{
  "engines": [
    "baseline",
    "indexed"
  ],
  "query_count": 100,
  "consistent": true,
  "mismatch_count": 0,
  "mismatches": []
}
```

这说明在固定100条冷查询上，索引版与全表扫描返回的编号、顺序和数量完全一致。

## 自动化测试

命令：

```powershell
python -m unittest discover -s tests -v
```

结果：

```text
Ran 19 tests
OK
```

新增索引版测试覆盖：

- 五类查询返回正确且升序的编号；
- 无匹配返回空列表；
- 调用查询前必须构建索引；
- 重复记录编号会被拒绝；
- 全部100条固定冷查询与基线一致。

本记录只确认索引版正确并与基线一致，不代表已经完成正式性能对比、LRU缓存
或正式性能统计。
