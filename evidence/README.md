# 交叉互测证据目录

实际互测开始后按以下结构保存原始证据：

```text
evidence/
├─ outbound/
│  ├─ group-1/
│  ├─ group-2/
│  └─ group-3/
├─ inbound/
│  ├─ group-1/
│  ├─ group-2/
│  └─ group-3/
└─ regression/
```

建议文件名：

```text
TC-01-environment.png
TC-03-workload-hash.txt
defect-001-before.png
defect-001-after.png
```

每份截图要能看出测试版本、命令或页面条件。不得用文字“已经测试”代替证据。
目录中的组名在确认对方小组后填写，不能预先把未实施的测试标记为通过。
