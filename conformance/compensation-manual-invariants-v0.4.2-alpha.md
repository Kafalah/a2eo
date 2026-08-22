# 补偿与人工处置不变量

## 补偿

1.  真实外部补偿或取消 MUST 使用独立于原 Effect 的持久化 Effect。
2.  补偿 Effect MUST 在远程调用前建立，并且只有确认远程结果后才能完成。
3.  补偿调用后的 transport error、timeout
    或无效响应不能证明补偿没有发生。
4.  原 Effect 只有在补偿 Effect 为 `COMPLETED` 后才能进入
    `COMPENSATED`。
5.  前向写操作的稳定幂等能力 MUST NOT 自动继承给补偿。
6.  补偿 lookup 和 `NOT_FOUND` 证据强度必须独立声明。
7.  弱或最终一致的补偿 `NOT_FOUND` 不能证明补偿没有发生。
8.  Worker 失去 lease 或 fencing 所有权后，MUST NOT 提交补偿 Effect 或原
    Effect 的最终状态。
9.  每个原 Effect 必须使用唯一、确定的补偿 Effect key。更换 key
    再次执行相同补偿 MUST 被拒绝。
10. 已完成补偿的重复请求必须与已记录的补偿 key
    和请求意图一致。reason、payload 或 key 发生冲突时 MUST 拒绝。

## 人工处置

11. 歧义 Effect 的人工处置必须持久化。已有 OPEN 记录时 SHOULD 保持幂等。
12. 人工决议必须验证可信操作人员、租户或信任域、明确权限、认证上下文和证据。
13. `ABORT_UNRESOLVED` 必须保留结果未知这一事实，并产生
    `UNRESOLVED`，不能改成 `FAILED`。
14. `UNRESOLVED` Effect MUST NOT 自动重放。
15. 迟到响应 MUST NOT 静默覆盖已经完成的人工决议。

## 仓库验证

16. 对外发布参考实现时，应明确运行 Core、企业集成和集成测试。
17. 一致性测试数量和清单应与当前 manifest 保持一致。
18. 项目原创代码和文档应保留仓库声明的 Apache-2.0 许可证与版权信息。
