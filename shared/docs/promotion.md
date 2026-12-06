# 层级流转规则

## 环境层级

| 层级 | 作用 | 数据 |
|------|------|------|
| dev | 本地/联调快速验证 | 假数据/mock |
| test | CI 自动部署，自动化+集成测试 | 构造的测试数据 |
| staging | 与生产同配置，验收/压测/上线演练 | 脱敏真实数据 |
| prod | 对外服务，只接受验证过的版本 | 真实数据 |

原则：staging 与 prod 的差异必须只剩数据本身；版本单向向前，禁止跳级。

## 流转门禁

```
dev ──①──> test ──②──> staging ──③──> prod
```

- **① dev → test**：合并主干，CI 全绿（`ci.yml`：lint + 类型检查 + `tests/unit/` + 构建）
- **② test → staging**：`tests/integration/` 通过 + 依赖漏洞扫描 + QA 签字（`promote-staging.yml`）
- **③ staging → prod**：`tests/e2e/` 通过 + `docs/release-checklist.md` 逐项通过 + 回滚方案确认 + 发布窗口（`promote-prod.yml`）

门禁是流水线硬性检查，不过推不下去；生产只部署 staging 验证过的同一 commit。
