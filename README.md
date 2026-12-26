# 檀檀六爻 Skill

当前版本入口：[SKILL.md](SKILL.md)。完整源码已按原始目录结构存放，可直接查看、克隆与运行。

- `scripts/`：起卦、排盘、公共历法、规则裁决、复核与测试；第三方代码及授权位于 `scripts/vendor/`。
- `references/`：规则来源、专题、历法契约及验收资料。
- `agents/`、`assets/`：Skill 配置与图标。
- `test-results.txt`：本次发布的测试记录。

运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s scripts -p 'test_*.py' -v
```

测试验证计算和规则一致性，不代表现实预测准确率。
