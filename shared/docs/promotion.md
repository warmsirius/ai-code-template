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

- **① dev → test**：`make lint && make test && make build` 全绿，方可合并主干
- **② test → staging**：`make integration && make audit` 通过 + QA 签字
- **③ staging → prod**：`make e2e` + `docs/release-checklist.md` 逐项通过；
  部署顺序固定为 **`make migrate` → 验证 `/readyz` → 失败即 `make migrate-rollback`**

## 数据库版本线

- 四环境共用同一份迁移脚本（`migrations/`），靠迁移工具的版本表各自记录进度，只向前补齐
- prod 只执行 staging 验证过的**同一 commit** 的迁移
- 红线：**禁止应用启动时自动迁移**，迁移一律由发布人/流水线显式执行

## 配置读取

- 环境标识 `APP_ENV`（真实环境变量 > `.env` 文件）决定加载 `config/{APP_ENV}.yaml` 的非密配置
- 优先级：真实环境变量 > `.env` > `config/*.yaml` > 代码默认值；生产密钥一律平台注入，`.env` 不进仓库、yaml 只放非密配置
