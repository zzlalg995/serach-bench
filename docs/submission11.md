# 提交11 最终交付候选包

日期：2026-12-15  
候选版本：V1.0候选  
截至提交节点：第三周第3次课

## 一、候选发布内容

- 固定种子数据生成器；
- 五类查询和两套正式负载；
- 独立预热负载；
- 全表扫描基线；
- 五类索引；
- 固定容量LRU缓存；
- 三种策略结果验证器；
- 独立进程基准运行器；
- QPS、P95、命中率和内存统计；
- 10,000、50,000、100,000条正式实验结果；
- Streamlit只读页面；
- 自动验收脚本；
- 需求、设计、实现测试、AI测试整改、互测方案和本报告。

## 二、版本和提交

```text
AI测试前原型：v0.2
AI测试问题修复：v0.2.1
文档清理版本：v0.2.2
```

最终候选包出包后另打`v1.0-rc.1`候选标签，不在本文件内循环写入自身标签哈希。

## 三、实现和测试结果

- 自动化测试：41项通过；
- 自动验收：6/6通过；
- 正式基准：54/54轮成功；
- 原始查询：54份，每份100条；
- 两套负载三种策略：均为100/100一致；
- 数据、负载哈希：核验一致；
- Streamlit：自动启动和HTTP健康检查通过。

详细材料：

- `docs/implementation-and-test-report.md`
- `docs/formal-experiment-results.md`
- `docs/self-test-report.md`
- `results/acceptance-report.json`

## 四、AI测试缺陷闭环

| 编号 | 问题 | 处理 |
|---|---|---|
| DEF-01 | 不可哈希查询类型异常不统一 | 已修复并回归 |
| DEF-02 | 页面可能显示旧缓存结果 | 已移除结果缓存并增加刷新按钮 |
| DEF-03 | 轮次选择写死 | 已改为清单动态生成 |
| DEF-04 | 早期5轮与当前3轮口径差异 | 已按指导书统一为至少3轮 |

完整记录见`docs/ai-test-defect-rectification.md`。

## 五、未关闭事项

1. 教师对B级范围的确认已完成，见`docs/teacher-confirmation.md`；
2. 真实三组外出和来组互测尚未开展；代理模拟报告已归档但仍非真实小组报告；
3. 最终答辩问题和修改意见尚未产生；
4. 当前只有AI辅助独立测试记录，不能冒充真实三组人工互测。

这些未关闭事项不影响候选包的代码和已测功能，但在最终归档前必须如实保留或补足。

## 六、最终文档

- 设计文档：`docs/design-v1.md`
- 实现与测试报告：`docs/implementation-and-test-report.md`
- 总结报告：`docs/summary-report.md`
- AI外部测试记录：`docs/ai-external-test-record.md`
- AI测试整改记录：`docs/ai-test-defect-rectification.md`
- 互测方案与检查单：`docs/mutual-test-plan.md`、`docs/cross-test-checklist.md`
- 答辩提纲：`docs/final-defense-outline.md`

## 七、最终验收前检查

- [x] 代码有版本标签
- [x] 自动化测试通过
- [x] 数据可复现
- [x] 三种策略一致
- [x] 正式结果保存完整
- [x] 页面可启动
- [x] AI测试问题已整改
- [x] 教师B级范围已确认
- [ ] 真实三组互测已完成
- [ ] 最终答辩修改意见已闭环

未勾选项没有虚填。
