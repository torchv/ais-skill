# KB 读取操作手册

从这个技能执行命令时，把下面的 `kb ...` 命令字符串整体传给 `./scripts/kb_execute.py`，例如：`./scripts/kb_execute.py "kb cat --code DOC_12345"`。
  
当你需要定位仓库、查看目录、搜索内容或读取文档时，读这个文件。  
  
## 工作流  
  
1. 不知道仓库或目录时，先用 `kb ls`。  
2. 需要看目录层级时，用 `kb tree`，不要拿它代替内容搜索。  
3. 知道主题但不知道具体文件时，用 `kb search`。  
4. 锁定到具体文档后，用 `kb cat` 读取。  
 
## 共享规则  
  
- 一旦拿到仓库或文档 `code`，优先使用 `code`。  
- 定位路径逐段优先精确匹配 code（不限数字），再匹配名称；同名返回 `DUPLICATE` 和候选 code 时，先消歧，不要选第一个。
- `kb cat` 返回内容就是后续理解和修改的依据，包括其中的 HTML 结构。  
  
## 命令卡片  
  
### `kb ls`  
  
用于列出可访问仓库，或者列出某个路径下的子项。  
  
- 常用写法：  
  - `kb ls`  
  - `kb ls <repo_or_path>`  
- 常用参数：  
  - `--page_no P --page_size N`  
- 示例：  
  
```text  
kb ls team-workspace/docs --page_no 1 --page_size 50  
```  
  
### `kb tree`  
  
用于在读取前快速理解目录结构。  
  
- 常用写法：  
  - `kb tree <repo/path/> [-L N | --depth N] [--limit N] [--max-nodes N]`
- 参数说明：
  - `-L N` / `--depth N`：默认 3，范围 1–10；任选一种写法。
  - `--limit N`：每个父目录最多返回的子项数，默认 20，范围 1–100。
  - `--max-nodes N`：整棵输出树的节点预算，包含根节点，默认及最大 500，范围 1–500。
- `outputContent` 另有 65,536 UTF-8 字节上限，按完整节点行截断。上述限制会同时生效，不代表一定返回指定数量。
- 检查 `truncated`、`reasons`、`returnedNodes` 和 `nextAction`。原因可能为 `depth`、`limit`、`max_nodes`、`output_bytes`；截断不能解释为目录里只有这些内容。
- 不支持 tree 翻页。需要继续查看时缩小到具体子目录，或用 `kb ls` 分页。适合看层级，不适合替代全文搜索。
- 示例：  
  
```text  
kb tree team-workspace/docs/project-a/ -L 2 --limit 20 --max-nodes 100
```  
  
### `kb search`  
  
用于按主题搜索内容，尤其适合“知道要找什么，但不知道文件名”的场景。  
  
- 常用写法：  
  - `kb search --query "<text>" --repo-code <repo_code>`  
- 常用过滤：  
  - `--path <path>`（检索层直接按目录路径子串过滤：搭配 `--repo`/`--repo-code` 时可写库内目录如 `docs/process`，未传仓库参数时需以仓库名或仓库 code 开头如 `team-workspace/docs/process`）  
  - `--file <pattern>`（只按存储的业务文件名下推过滤，不拼接或拆解解析产物的后缀；仅支持 `*.pdf`、`readme.md`、`foo*.pdf`、`*foo.pdf`、`*foo*.pdf`、`foo*`、`*foo`、`*foo*`，**不支持** `?` 或中间多 `*` 如 `??9*.pdf`、`a*b*c.pdf`）
  - `--doc-code <code>` 或 `--codes <a,b,c>`  
  - `--mode lex|sem|hybrid`（默认 `lex` 关键词检索）  
  - `--topk N`（默认 20，最多 50）
- 示例：  
  
```text  
kb search --query "发布流程" --repo-code TEAM_DOCS --path process/ --mode hybrid --topk 10  
```  
  
#### 过滤边界与迁移

- `--file "*.md"` 匹配存储名 `base.md`，不匹配 `base.md.txt`；`--file "*.txt"` 则相反。解析时可能生成 txt 产物，其格式不等于业务文件名，所以不再参与文件名过滤。搜索返回的 `name/fullPath` 使用业务名称，`type` 仍可能是加工格式，不能据此重写路径。`*.*` 只匹配含点的名称。
- 文件名精确匹配区分大小写，受支持的通配模式走忽略大小写的前缀/后缀/包含匹配，不是完整 glob 引擎；不要假定混合大小写的精确文件名也能命中。
- `--path` 保持路径子串过滤，不按目录边界匹配。例如 `kb search --query "唯一关键词" --repo-code TEAM_DOCS --path review-154` 允许命中 `review-1547`；需要精确文档范围时使用 `--doc-code` / `--codes`。
- `--title`、`--title-only`、`--heading`、`--heading-only`、`--must`、`--must-not` 已移除，传入会返回参数错误。不要依赖召回后的正文/标题过滤；改用查询文本以及仓库、路径、文件名、文档 code 范围。权限与应用可见范围检查仍然生效。
- `--repo` 与 `--repo-code` 互斥。列表使用 `--page_no/--page_size`，不要使用旧 `--limit` 代替分页。

#### 检索业务本体

`kb search --ontology "业务术语"` 在当前 Agent 可访问、名称为 `AIS-Ontology` 的知识库中搜索，库名匹配忽略大小写；多个可访问同名库都会纳入。`--ontology` 的范围优先级最高，会覆盖 `--repo`、`--repo-code`、位置 scope、`--path`、`--file`、`--doc-code`、`--codes`，不会与它们求交或因这些条件相互冲突而失败。权限和应用可见范围仍然生效；查询词、mode、topk 和分页仍有效。无需指定 `--repo-code`。例如：

```text
kb search --ontology "交易限额"
```

关键词可替换为题目中的业务对象、指标或规则名称。需要核对命中内容时，用 `kb cat --code <doc_code>` 读取原文。如果没有可访问的同名库，服务会返回空结果，绝不自动回退到其他库。需要查业务文档时，另行调用不带 `--ontology` 的普通 `kb search`。

```text
kb search --ontology --query "交易限额" --repo-code OTHER_REPO --path other/docs --file "*.pdf" --doc-code OTHER_DOC
```

上例中的其他范围条件全部被忽略，只搜索可访问的 `AIS-Ontology` 同名库。

### `kb cat`  
  
用于读取你准备摘要、引用或修改的具体文档。  
  
- 常用写法：  
  - `kb cat --code <doc_code>`  
  - `kb cat --name <repo/path.md>`  
- 常用参数：  
  - `--range A:B`  
  - `--head N`  
  - `--tail N`  
  - `-n`  
  - `--for-edit`（用于修改前确认：与 `kb edit` 一致优先取编辑态和原始 HTML，也可能返回已发布版本/Markdown，逻辑上始终为最新可编辑原文）
- 使用要求：  
  - 默认读取最多返回前 500 行；仅当返回 `has_more: true` 且存在 `next_range` 时，再传 `--range <next_range>` 向后续读（`--tail` 可能返回 `truncated: true, has_more: false` 且无 `next_range`，此时无需向后续读）。
  - 普通阅读先生成统一阅读视图，再编号和切片；`-n`、`--range`、`read_range`、`next_range` 使用同一套从 1 开始的行号。`--range A:B` 包含两端；`range/head/tail` 互斥。
  - `--for-edit` 使用编辑原文的行坐标，与普通阅读不同；续读时保持相同模式。单行 HTML 在原文中可能只有一行，不能拿普通阅读行号定位编辑原文。
  - 修改前必须先用 `--for-edit` 读取，再从返回原文中选取唯一的连续文本；精确替换时不要把 `-n` 的展示行号复制进去。
  - 若响应 `msg` 提示文件过大、需要下载，不要将预览片段当成完整原文，按提示下载处理。
- 示例：  
  
```text  
kb cat --code DOC_12345 -n  
```  
  
## 不在本文件覆盖的内容

- 新建文档
- 新建目录、移动、删除、发布
- 精确文本替换

需要写入或修改时，直接按需阅读本 skill 自带的参考资料：

- 新建与结构操作看 [write.md](./write.md)
- 精确文本替换看 [update.md](./update.md)
