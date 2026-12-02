# KB 读取操作手册

从这个技能执行命令时，把下面的 `kb ...` 命令字符串整体传给 `./scripts/kb_execute.py`，例如：`./scripts/kb_execute.py "kb cat --code DOC_12345"`。
  
当你需要定位仓库、查看目录、搜索内容、读取文档或返回文档链接时，读这个文件。  
  
## 工作流  
  
1. 不知道仓库或目录时，先用 `kb ls`。  
2. 需要看目录层级时，用 `kb tree`，不要拿它代替内容搜索。  
3. 知道主题但不知道具体文件时，用 `kb search`。  
4. 锁定到具体文档后，用 `kb cat` 读取。  
5. 只有在最终答复需要可点击链接时，才用 `kb render`。  
 
## 共享规则  
  
- 一旦拿到仓库或文档 `code`，优先使用 `code`。  
- 路径命中不唯一时，先消歧，再进入修改流程。  
- `kb cat` 返回内容就是后续理解和修改的依据，包括其中的 HTML 结构。  
  
## 命令卡片  
  
### `kb ls`  
  
用于列出可访问仓库，或者列出某个路径下的子项。  
  
- 常用写法：  
  - `kb ls`  
  - `kb ls <repo_or_path>`  
- 常用参数：  
  - `--sort name|updated|size`  
  - `--limit N`  
- 示例：  
  
```text  
kb ls team-workspace/docs --sort updated --limit 50  
```  
  
### `kb tree`  
  
用于在读取前快速理解目录结构。  
  
- 常用写法：  
  - `kb tree <repo/path/> [--depth N] [--limit N]`  
- 适合看层级，不适合替代全文搜索。  
- 示例：  
  
```text  
kb tree team-workspace/docs/project-a/ --depth 2  
```  
  
### `kb search`  
  
用于按主题搜索内容，尤其适合“知道要找什么，但不知道文件名”的场景。  
  
- 常用写法：  
  - `kb search --query "<text>" --repo-code <repo_code>`  
- 常用过滤：  
  - `--path <path>`（检索层直接按目录路径子串过滤：搭配 `--repo`/`--repo-code` 时可写库内目录如 `docs/process`，未传仓库参数时需以仓库名或仓库 code 开头如 `team-workspace/docs/process`）  
  - `--file <glob>`（检索层直接按后缀与标题下推过滤，支持 `*.pdf`、`readme.md`、`*合同*.pdf` 等 glob 模式）  
  - `--doc-code <code>` 或 `--codes <a,b,c>`  
  - `--mode lex|sem|hybrid`（默认 `lex` 关键词检索）  
  - `--topk N`  
- 示例：  
  
```text  
kb search --query "发布流程" --repo-code TEAM_DOCS --path process/ --mode hybrid --topk 10  
```  
  
#### 检索业务本体

`kb search --ontology "业务术语"` 在当前 Agent 可访问、名称为 `AIS-Ontology` 的知识库中搜索，库名匹配忽略大小写。无需指定 `--repo-code`。例如：

```text
kb search --ontology "交易限额"
```

关键词可替换为题目中的业务对象、指标或规则名称。需要核对命中内容时，用 `kb cat --code <doc_code>` 读取原文。如果没有可访问的同名库，服务会返回空结果；也可以用普通 `kb search` 继续查找业务文档。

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
  - 默认读取最多返回前 500 行；若返回 `truncated: true` 或 `has_more: true`，按 `next_range` 传 `--range` 续读。
  - 修改前必须先用 `--for-edit` 读取，再从返回原文中选取唯一的连续文本。
- 示例：  
  
```text  
kb cat --code DOC_12345 -n  
```  
  
### `kb render`  
  
用于在最后把文档 `code` 转成可点击链接。  
  
- 常用写法：  
  - `kb render <doc_code,doc_code,...>`  
- 只渲染最终答复里确实需要引用的文档。  
- 示例：  
  
```text  
kb render DOC_12345,DOC_67890  
```  
  
## 不在本文件覆盖的内容

- 新建文档
- 新建目录、移动、删除、发布
- 精确文本替换

需要写入或修改时，直接按需阅读本 skill 自带的参考资料：

- 新建与结构操作看 [write.md](./write.md)
- 精确文本替换看 [update.md](./update.md)
