# 提交12 课程最终成果包

日期：2026-12-15  
软件版本：V1.0  
课程验收状态：待真实教师确认和终期现场答辩后归档

## 一、软件版本

```text
最终软件标签：v1.0
```

该标签表示代码、数据生成、正式实验、页面和文档已达到软件发布状态，不等同于
老师已经完成课程终期验收。

## 二、最终源码和复现材料

- `configs/`：固定配置；
- `data_generator/`：固定种子数据生成；
- `workloads/`：五类查询、冷查询、热点负载和预热；
- `engine/`：基线、索引、LRU和验证器；
- `benchmark/`：独立进程测试、正式多规模实验和统计；
- `app/`：Streamlit只读结果页面；
- `tests/`：40项自动化测试；
- `scripts/`：6项总体验收；
- `requirements.txt`：pandas和Streamlit固定版本；
- `README.md`：环境、命令和项目结构。

## 三、最终结果

- 正式数据规模：10,000、50,000、100,000条；
- 正式负载：冷查询、混合热点；
- 策略：基线、索引、索引加缓存；
- 重复：每项3轮；
- 正式运行：54轮，全部成功；
- 原始逐条查询：54份，每份100条；
- 自动测试：40项通过；
- 总体验收：6/6通过；
- 页面：可启动，健康检查200；
- 正式结果：`results/formal-20261215/`；
- 验收报告：`results/acceptance-report.json`。

## 四、最终文档

- 提交01：`docs/submission01.md`
- 调研包：`docs/submission02.md`
- 需求和问题：`docs/submission03.md`
- 设计V1：`docs/design-v1.md`
- 提交04：`docs/submission04.md`
- 提交08中期包：`docs/submission08.md`
- AI外部测试：`docs/submission10-ai-external.md`
- AI测试整改：`docs/ai-test-defect-rectification.md`
- 实现与测试报告：`docs/implementation-and-test-report.md`
- 总结报告：`docs/summary-report.md`
- 最终答辩提纲：`docs/final-defense-outline.md`
- 互测方案和检查单：`docs/mutual-test-plan.md`、`docs/cross-test-checklist.md`
- AI测试来源证据：`evidence/ai-external-test/`
- 发布说明：`docs/release-notes.md`

## 五、问题和整改

AI辅助测试发现的4项问题均已整改：

- 非字符串查询类型统一抛出项目异常；
- 页面不再使用可能过期的结果缓存；
- 轮次根据清单动态生成；
- 轮数口径统一为至少3轮，允许时扩展5轮。

完整回归记录见`docs/ai-test-defect-rectification.md`。

## 六、未虚构的课程状态

以下事项没有在新文件中伪造：

1. 教师对B级范围的确认——记录见`docs/teacher-confirmation.md`，当前待回复；
2. 真实三组学生交叉互测——当前仅有AI辅助独立测试来源，不冒充真实三组；
3. 终期答辩意见——现场答辩后填写；
4. 答辩后24小时修订——完成真实答辩后再归档。

## 七、最终归档前操作

1. 马子昆记录教师真实回复；
2. 若老师接受AI辅助测试作为替代材料，在教师确认中明确写明；
3. 否则完成真实三组外出和来组测试并更新台账；
4. 按答辩提纲完成现场逐项演示；
5. 记录现场问题和修改；
6. 24小时内把修订内容提交到同一提交节点。

提交12软件成果已经齐备，课程验收闭环仍以上述真实外部活动完成为准。
