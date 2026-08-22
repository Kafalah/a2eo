# 参与 A2EO / Contributing

感谢你愿意参与 A2EO。当前项目最重视：**安全边界、企业现实、可复现测试、中文新人体验、诚实的兼容性声明。**

## 中国开发者第一次贡献

```bash
python -m pip install -r requirements-dev.txt
a2eo doctor
python scripts/run_release_gate.py
```

然后做一个聚焦的修改，补相应测试/文档，再提交 PR。

## 当前最需要的贡献

- 中文文档中的难懂、断链、命令跑不通问题；
- timeout / response-loss / partial-success 负向测试；
- ERP/MES/WMS/TMS 的真实操作语义反馈；
- Connector 的幂等、查询、取消、人工恢复研究；
- AIP/MCP/A2A Binding 兼容修复；
- 不含客户秘密的企业故障案例。

## PR 请说明

1. 解决什么问题；
2. 是否改变安全不变量；
3. 是否改变协议/厂商兼容声明；
4. 哪些测试验证了它；
5. 如果是 Connector，timeout 和 commit-after-response-loss 怎么处理。

## 安全与隐私

不要提交：真实客户数据、API Token、Secret、Private Key、内部 URL、未获许可代码。

## 项目边界

A2EO 宁可 fail-closed，也不为了 Demo 或测试通过而假设外部操作没有发生。`Capability ≠ Authority`、`RESERVED ≠ no effect` 是贡献时必须保留的核心规则。

English contributors are welcome. English documentation remains supported, while Chinese is the primary onboarding path for the current China-first phase.
