# 数据生成校验记录

日期：2026-12-15  
执行人：马子昆  
配置：`configs/project.json`  
命令：`python data_generator\generate.py`

## 首次运行

```text
records=100
path=C:\1234\search-bench\data\records.csv
sha256=14db91c9d7dc26b84276fffccb3a6fca66dd8fe2210b62b3082a2985938ae1a5
```

## 重复运行

再次执行相同命令，得到相同结果：

```text
records=100
sha256=14db91c9d7dc26b84276fffccb3a6fca66dd8fe2210b62b3082a2985938ae1a5
```

PowerShell `Get-FileHash` 返回：

```text
14DB91C9D7DC26B84276FFFCCB3A6FCA66DD8FE2210B62B3082A2985938AE1A5
```

两次哈希相同，说明相同配置和随机种子生成了一致的数据。

## 前五条记录抽查

```text
id,category,region,status,score,tag
0,c02,r4,s2,74,tag_1805
1,c01,r3,s1,982,tag_1859
2,c02,r4,s0,667,tag_1123
3,c00,r1,s0,628,tag_1262
4,c18,r0,s3,188,tag_1594
```

## 自动化测试

命令：

```powershell
python -m unittest discover -s tests -v
```

结果：

```text
Ran 4 tests
OK
```

测试检查了固定种子复现、字段与取值范围、记录数参数和非法输入。

## 调试记录

首次运行出现`NameError: name 'random' is not defined`。原因是生成器漏写
`import random`。补充导入后重新执行全部测试，4项测试全部通过，脚本两次运行
得到相同SHA-256。

本记录仅确认数据和生成器可以复现，不代表查询、索引或性能测试已经完成。
