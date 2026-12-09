# 层级流转规则

## 环境层级

| 层级 | 作用 | 数据 |
|------|------|------|
| dev | 本地/联调快速验证 | 假数据/mock |
| test | 自动化+集成测试 | 构造的测试数据 |
| staging | 与生产同配置，验收/上线演练 | 脱敏真实数据 |
| prod | 对外服务，只接受验证过的版本 | 真实数据 |

原则：staging 与 prod 的差异必须只剩数据本身；版本单向向前，禁止跳级。

## 流转门禁（本地命令执行）

```
dev ──①──> test ──②──> staging ──③──> prod
```

- **① dev → test**：`make lint && make test && make build && make migration-check` 全绿，
  方可合并主干（migration-check 保证模型改动已生成迁移，漂移进不了 test 环境）
- **② test → staging**：`make integration && make audit` 通过 + QA 签字
- **③ staging → prod**：`make e2e` + `docs/release-checklist.md` 逐项通过；
  部署顺序固定为 **`make migrate-prod` → 验证 `/{项目名}/readyz` → 失败即
  `make migrate-prod-rollback`**

## 数据库版本线

- **双线维护**：`migrations/dev/`（dev/test 线，开发者高频迭代，历史可重写整理）与
  `migrations/prod/`（staging/prod 发布线，只进验证过的迁移），各自独立演进
- dev/test 改表结构：`make migration m="add remark to orders"` 生成 →
  `make migrate` 应用（保数据 ALTER），测试数据不受影响
- 发布：部署到 staging 后执行 `make migrate-prod`（发布人显式执行），prod 只应用
  staging 验证过的**同一 commit** 的发布线文件
- 两线结构核对：`make db-diff`（A=dev/test 线库，B=staging 库）逐表逐列比对，
  有差异即退出码 1，作为并入发布线的检查项
- 红线：**禁止应用启动时自动迁移**，迁移一律由发布人/流水线显式执行

## 配置读取

- 环境标识 `APP_ENV`（真实环境变量 > `.env` 文件）决定加载 `config/{APP_ENV}.yaml` 的非密配置
- 优先级：真实环境变量 > `.env` > `config/*.yaml` > 代码默认值；生产密钥一律平台注入，`.env` 不进仓库、yaml 只放非密配置
