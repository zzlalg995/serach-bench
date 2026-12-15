# 验收脚本

运行：

```powershell
python scripts\run_acceptance_check.py
```

脚本执行六项检查并写入`results/acceptance-report.json`：

1. 39项自动化测试；
2. 固定数据重复生成哈希；
3. 三份查询负载哈希；
4. 三种策略在两套负载上的结果一致性；
5. 54轮正式实验与54份逐条查询文件；
6. Streamlit页面的18个聚合组和3种策略可读取。

任何检查失败时，脚本返回非零状态，不能把失败报告当作通过。
