# 全套文档图示规范（Mermaid）

结构图与说明图是工程知识文档的核心可读性保障。所有图示必须以 **内联 Mermaid 代码块**（或 `02` 允许的内联 `<svg>`）直接嵌入对应 Markdown 正文，严禁生成 `assets/` 目录或外部图片/HTML 文件，保留已有附件。

## 1. 各文档配图矩阵

| 文档 | 推荐/必需图示 | Mermaid 图型 | 适用条件与表达重点 |
| --- | --- | --- | --- |
| `01-详细设计文档.md` | **系统分层与模块依赖图**（核心） | `flowchart TB` / `LR` | 展示前端应用/模块、网关/认证层、后端微服务/模块、核心包与存储层之间的调用关系 |
| `01-详细设计文档.md` | **核心请求/配置加载时序图**（核心） | `sequenceDiagram` | 展示典型业务请求（或前端初始化 → 配置加载 → 鉴权 → 后端服务 → 下游）的完整交互顺序 |
| `01-详细设计文档.md` | **核心数据域 ER 图**（有数据库时） | `erDiagram` | 展示核心表/实体之间的逻辑或物理关联（1:1、1:N、N:M）及关键主键/外键 |
| `01-详细设计文档.md` | **关键业务状态机图**（有状态流转时） | `stateDiagram-v2` | 展示任务、工单、审批或采集流程的状态流转与触发条件 |
| `02-产品边界说明.md` | **产品边界与集成关系图**（有证据时绘制） | `flowchart TB` / `LR` 或内联 `<svg>` | 详见 [边界图规范](boundary-diagram.md)；区分内部进程内调用、跨进程/HTTP 调用、认证边界、外部平台与基础设施 |
| `04-功能清单.md` | **产品能力/业务域全景图**（多域工程推荐） | `mindmap` 或分组 `flowchart LR` | 按业务域俯瞰核心能力树，帮助读者在看明细表前快速建立全局心智模型 |
| `06-部署手册.md` | **部署架构与网络拓扑图**（可部署工程核心） | `flowchart TB` / `LR` | 展示用户/客户端 → 反向代理/网关 → 前端静态资源/应用 → 后端服务节点 → 数据库/中间件/外部服务，标注端口与协议 |
| `07-配置说明.md` | **配置加载与 `extend` 继承关系图**（多级配置时） | `flowchart LR` | 展示 `zone.cfgKey → init.json → 具体配置文件 → extend:key@version` 继承链或服务端多源配置覆盖优先级 |

纯 CLI/单模块库等简单工程，按实际具备的能力绘制对应图示；确实无数据库、无多级配置或无独立部署拓扑时，不强行凑图，也不虚构节点。

## 2. 绘图质量与语法安全准则

1. **证据驱动**：图中每一个节点、协议、端口、数据表名和状态名称均须来自当前工程代码、配置或部署文件，严禁照搬模板占位符或虚构不存在的中间件。
2. **严格脱敏**：图中不得出现真实内网 IP、内部域名、本机绝对路径、真实账号或密钥；主机与端口使用 `<GATEWAY_HOST>`、`<DB_HOST>:5432` 或通用服务名表达。
3. **节点数控制**：单张图建议控制在 **8–25 个节点**。模块过多时按业务域合并为 `subgraph` 分组或拆分为“全局总览图 + 子域图”，避免 60+ 节点堆成无法阅读的网状图。
4. **引号转义安全**：凡节点文本包含括号 `()`、方括号 `[]`、冒号 `:`、斜杠 `/`、引号或 `@` 等特殊字符，必须用双引号包裹，例如 `A["配置服务 (v2)"]`、`B["extend:queryCfg@3.0.0"]`，避免 Mermaid 渲染报错。
5. **线型语义统一**：
   - 实线箭头 `-->`：跨进程 / 网络请求（HTTP、RPC、SQL、MQ）或主流程调用。
   - 虚线箭头 `-.->`：进程内依赖（SDK/核心包调用）、可选/条件依赖或配置继承引用。
   - 双向箭头 `<-->`：双向同步或长连接（WebSocket）。
6. **图文一致**：图下须配简洁说明或职责/关系表，确保图中节点名与正文表格完全一致。

## 3. 常用图示模板（须替换为当前工程真实证据）

### 3.1 系统分层与模块依赖图（`01`）

```mermaid
flowchart TB
  subgraph Client["前端应用层"]
    UI["页面与功能模块"]
    Router["路由与菜单注册"]
    Svc["前端 Service 层"]
    UI --> Router --> Svc
  end
  subgraph Gateway["接入与鉴权层"]
    Proxy["反向代理 / 网关"]
    Auth["认证过滤器 / 权限拦截"]
    Proxy --> Auth
  end
  subgraph Backend["服务端业务层"]
    Ctrl["Controller / 接口入口"]
    Biz["业务 Service 层"]
    Core["进程内核心包 / SDK"]
    Ctrl --> Biz
    Biz -.->|进程内调用| Core
  end
  subgraph Storage["数据与外部服务"]
    DB[("关系型数据库")]
    Cache[("缓存")]
    Ext["外部业务平台"]
  end
  Svc -->|HTTP/JSON| Proxy
  Auth --> Ctrl
  Biz -->|SQL| DB
  Biz -->|读写| Cache
  Biz -->|HTTP/RPC| Ext
```

### 3.2 核心请求/加载时序图（`01`）

```mermaid
sequenceDiagram
  autonumber
  actor User as 用户
  participant FE as 前端应用
  participant Auth as 网关/鉴权层
  participant API as 业务服务
  participant DB as 数据库/下游
  User->>FE: 触发菜单或查询操作
  FE->>Auth: 携带凭证发起请求
  Auth->>Auth: 校验 Token 与权限
  Auth->>API: 转发请求
  API->>DB: 查询或持久化数据
  DB-->>API: 返回结果
  API-->>FE: 返回统一响应结构
  FE-->>User: 渲染视图或提示结果
```

### 3.3 核心数据域 ER 图（`01`）

```mermaid
erDiagram
  PROJECT ||--o{ TASK : "包含"
  TASK ||--o{ TASK_ITEM : "拆分"
  TASK }o--|| USER : "负责人"
  PROJECT {
    string id PK
    string name
    string status
  }
  TASK {
    string id PK
    string project_id FK
    string owner_id FK
    string state
  }
```

### 3.4 部署架构与网络拓扑图（`06`）

```mermaid
flowchart LR
  Browser["浏览器 / 客户端"] -->|HTTPS 443| Nginx["反向代理 / Nginx"]
  Nginx -->|/ 静态资源| Static["前端构建产物"]
  Nginx -->|/api/* 转发| App["后端应用服务 :8080"]
  App -->|JDBC / TCP| DB[("数据库 :5432")]
  App -->|TCP| Redis[("Redis :6379")]
  App -.->|HTTPS 按需| Ext["外部平台接口"]
```

### 3.5 配置加载与继承关系图（`07`）

```mermaid
flowchart LR
  Menu["sysmenu.json5 菜单项"] -->|toolKey| Zone["zone.json (cfgKey)"]
  Zone -->|cfgKey 匹配| Init["cfg/init.json 注册表"]
  Init -->|url 定位| CfgA["业务配置文件 A"]
  CfgA -.->|"extend:baseCfg@1.0.0"| CfgBase["共用基础配置 B"]
```

## 4. 润色与审计保护

- 执行内置 `stop-slop-zh` 润色时，**严禁删除或破坏任何 Mermaid 代码块**，不得把结构图简化成纯文字列表。
- `scripts/audit_knowledge.py` 会检查所有 Mermaid 代码块的基本语法（非空、有效图型声明、围栏闭合），并在具备实质内容的 `01-详细设计文档.md` 和 `06-部署手册.md` 缺失 Mermaid 图示时发出告警。

复杂功能的时序图标出初始化依赖、并行请求、条件分支和最终更新对象。涉及播放、模式互斥或资源复用时，按实际事件绘制状态转换，区分暂停、结束和卸载。关键条件和数值同步写入功能正文，供检索与复核。
