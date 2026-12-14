# 工程自动扫描与冲突裁决规则

本文件定义阶段 1 的资产发现策略、排除规则、多仓处理、证据优先级，以及在无 Python 环境下的纯工具降级扫描步骤。

## 1. 扫描排除清单（默认跳过）

以下为默认排除；工程确实把源码放在同名目录时用 `--include-dir` 恢复。锁文件可在版本核验时定向读取，二进制文档需用合适工具另行提取，不能默认为没有知识。

- **版本控制与工具缓存**：`.git`、`.svn`、`.hg`、`.idea`、`.vscode`、`.vs`、`.DS_Store`、`Thumbs.db`
- **依赖与包缓存**：`node_modules`、`.pnpm-store`、`.yarn`、`bower_components`、`vendor`、`.venv`、`venv`、`__pycache__`、`.pytest_cache`、`.mypy_cache`、`.gradle`、`.m2`
- **构建与输出产物**：`dist`、`build`、`target`、`out`、`obj`、`.next`、`.nuxt`、`.output`、`coverage`、`htmlcov`
- **锁文件与非文本资源**：`package-lock.json`、`pnpm-lock.yaml`、`yarn.lock`、`poetry.lock`、`Cargo.lock`、`go.sum`、`*.min.js`、`*.min.css`、`*.map`、图片/音视频/压缩包/二进制可执行文件

## 2. 关键资产扫描清单

先按 SKILL.md 确认目录，再盘点。新增分类 menu_files、router_files、zone_files、init_files、service_files、readme_files、help_docs、deployment_docs 分别定位功能链、配置链、README 和已有经验/部署资料。脚本按文件名分类，预读标准 JSON、常见静态 JSON5 写法和代理前缀。动态表达式或无法解析的服务文件需手工核实。`--proxy-file` 只补充指定的 Nginx 站点，不扩展功能配置范围。实际映射按 [追踪规则](feature-tracing.md) 阅读。

router.ts、zone.json 作为源码线索盘点；配置、init.json 和 sysmenu.json5 默认只纳入 cfg 范围。cfg-dev、cfg-* 目录默认跳过，其他配置目录也不作为独立配置入口。cfg 下 init 或已纳入配置的 extend 引用外部目录时，Agent 解析后通过 --config-file 指定具体目标，递归按引用补充，不遍历其兄弟文件。先 docs，再前端菜单到服务端逐功能阅读，最后反向盘点全部服务注册入口。

### A. 工程入口与 AI 协作规范
- 根目录及子模块下的 `AGENTS.md`、`CLAUDE.md`、`README*`（`README.md`、`README_zh.md` 等）
- 多仓/工作区清单：`repo-manifest.yaml` / `repo-manifest.yml`、`pnpm-workspace.yaml`、`nx.json`、`turbo.json`、`lerna.json`、`settings.gradle*`、父 `pom.xml`、`Cargo.toml`（workspace）

### B. 文档与规范目录
- `docs/**`、`doc/**`、`documentation/**`、`adr/**`、`architecture/**`、`wiki/**`
- `openspec/**`：扫描时必须按子目录区分语义：
  - `openspec/specs/**`（或根 `specs/`）：**现行规范基线**，高参考价值
  - `openspec/changes/archive/**`：**已归档历史变更**，可作为功能演进与版本更新线索
  - `openspec/changes/**`（非 archive）：**进行中或待定提案**，须结合代码核对实现状态，不能仅凭未归档就断言未实现

### C. 构建与技术栈识别
- JavaScript / TypeScript：`package.json`、`tsconfig.json`
- Java / Kotlin：`pom.xml`、`build.gradle`、`build.gradle.kts`
- Python：`pyproject.toml`、`setup.py`、`requirements*.txt`
- Go：`go.mod`
- Rust：`Cargo.toml`
- .NET：`*.csproj`、`*.sln`
- PHP / Ruby / C++：`composer.json`、`Gemfile`、`CMakeLists.txt`、`Makefile`

### D. 接口、数据与权限线索
- **接口契约**：`openapi*.yaml/yml/json`、`swagger*.yaml/yml/json`、`*.proto`、`*.graphql`、`*.gql`，以及目录或文件名含 `controller`、`router`、`routes`、`handler`、`endpoint`、`api`、`rpc`、`cli`、`cmd`、`exports` 的源码入口
- **数据模型**：`migrations/**`、`db/**`、`sql/**`、`schema.prisma`、`*.sql`、目录含 `entity`、`model`、`schema`、`dao`、`repository`、`mapper`
- **权限与安全**：目录或文件名含 `auth`、`rbac`、`acl`、`permission`、`security`、`guard`、`policy`、`middleware`、`interceptor`、`tenant`

### E. 配置与部署资产
- **配置**：`cfg/**`，以及 Agent 按 [引用规则](config-references.md) 从 cfg/init 或 extend 链解析出的具体目标。其他目录中的环境配置不自动纳入；没有 cfg 时不回退为全仓配置扫描。
- **部署与 CI/CD**：`Dockerfile*`、`docker-compose*.yml/yaml`、`compose*.yml/yaml`、`k8s/**`、`kubernetes/**`、`helm/**`、`charts/**`、`deploy/**`、`terraform/**`、`.github/workflows/**`、`.gitlab-ci.yml`、`Jenkinsfile`、`vercel.json`、`netlify.toml`

### F. 版本与发布线索
- 优先根及子工程的 `README*` 版本更新章节；`CHANGELOG*`、`HISTORY*`、`RELEASES*`、`RELEASE_NOTES*` 作为补充
- Git 标签（`git tag --sort=-creatordate`），默认取最近 20 个标签作为线索，状态记入临时扫描记录，并在对话中汇报；需要完整版本史时继续读取历史标签和正式发布记录。多仓分别核对各仓发布基线。

## 3. 仓库形态判定与防上下文溢出策略

1. **单仓工程**：直接按 8 块抽取。
2. **Monorepo / 多仓工作区**（检测到 workspace 配置、多份子仓 `README`/`AGENTS.md` 或 `repo-manifest`）：
   - 先识别根级导航文件与各子模块职责边界；
   - 在 `01-详细设计文档.md` 中先画清多模块/多仓职责矩阵；
   - 若子仓超过 5 个或单个模块文档体量过大，保留 `01-详细设计文档.md`，将大段明细按章节并入正文，用页内目录导航。
3. **按需读盘原则**：先看扫描清单和文件大小，优先读入口文件与核心源码，单次只加载当前正在抽取的 1–2 个模块所需文件，禁止把所有扫描到的源码全文一次性读入上下文。

## 4. 按问题裁决证据

当前实现看源码、测试和配置读取链；产品边界和开放支持范围看已确认需求与对外契约；正式发布看发布记录；实际部署结果看执行记录。发现约定和实现不一致时分别写明，不统一判定文档过期。AGENTS 的有效执行指令按宿主指令层级处理。

未归档提案和已归档变更都需要与当前代码核对；归档不代表正式发布，未归档也不能直接证明代码完全没有实现。

完整扫描清单中的 `source_files` 是按扩展名发现的候选，不是全部语言的语义索引。未识别扩展名、生成路由、动态配置和插件注册须由 Agent 继续检索。`excluded` 和 `scan_issues` 逐项判断是否影响本次范围；报告未读、失败和截断，不能静默报完整。

输出目录和历史 `docs/project-knowledge/` 默认不作为原始来源；增量合并时单独读取。自定义目录必须传 `--knowledge-dir`。默认不跟随文件/目录链接，跨仓引用先确认边界再单独扫描。

## 5. 无 Python 环境的零依赖降级扫描步骤

如果当前机器未安装 Python 或无法运行 `scripts/scan_project.py`，直接用 Agent 内置文件工具按以下 4 步执行：

1. **列举根目录**：识别 `README*`、`AGENTS.md`、`CLAUDE.md`、`CHANGELOG*`、构建文件及 `docs/`、`openspec/`、`cfg/`、`deploy/` 等一级目录。
2. **盘点文档与规范**：递归列举 `docs/`、`openspec/`（区分 `specs/`、`changes/`、`changes/archive/`）与子模块中的 `AGENTS.md` / `README*`。
3. **盘点全部源码与检索代码契约入口**：先列模块和源码候选，再按页面/菜单/请求封装→后端注册/服务→数据/配置追踪。按文件模式搜索接口定义（`openapi*`、`*.proto`、`*Controller*`、`*router*`）、数据模型（`*.sql`、`schema.*`、`migrations`）、cfg 配置与明确引用文件，以及部署文件（`Dockerfile*`、`docker-compose*`）。
4. **整理资产表**：在内存中汇总出与脚本输出等价的“6 类资产 → 8 块映射清单”，再进入阶段 2 分块抽取。
