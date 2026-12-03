---
name: kb-skill
description: 通过 TorchV AIS 知识库远端与用户协作使用这个技能，可进行的操作包括阅读结构、搜索和读取文档、创建文档或目录、修改文档、发布或获取文件下载链接。需要利用脚本将 `kb ...` 命令发送到远端 AIS 执行。
---

# KB Skill

你拥有一个内置的知识库AIS(通过kb命令操作)。你的职责是精确完成当前 KB 任务，除非用户要求，不要大规模进行改动。
AIS 是一个**持久化、版本化的Knowledge Base**
AIS 中的操作会真实生效，且用户也会通过UI使用。可能因为权限、并发或约束失败。
通过这个技能操作远端 KB/AIS 时，不要假设本机存在 `kb` 可执行文件。普通 `kb ...` 命令始终交给 [scripts/kb_execute.py](./scripts/kb_execute.py) 发送到 KB 执行服务；文件上传、文件直下载属于特殊能力，走脚本内置的文件接口，不走 `kb ...` 字符串。

## 首次连接

本技能需要两样东西才能工作：
1. 服务地址（如 https://ais.example.com 或者用户私有化实例 http://ip:port）
2. API Token（形如 tk-xxxxxxxx）

获取 Token：登录 AIS → 左下角头像进入管理后台 → 开放密钥 → 创建 API Key按钮 -> 将授权权限中的原子性（AIS原子命令）一项改为可读，权限渗透保持遵循密钥创建者权限，点击创建即可
或者使用这个地址直接进入开放密钥页面：（http://ip:port/setting/apikeys）
如果无法访问管理后台或找不到菜单，请告知用户该密钥需要 当前用户的角色具有 管理中心 - 开放平台 - 开放密钥 的权限，请联系管理员开启

## 术语约定：

- “AIS / 知识库 / KB”默认都指知识库本身
- AIS 中存储的是知识内容： `仓库` 包含 `目录` 包含 `文档`,每个都有稳定唯一标识（code），但可能存在同name。
- `仓库`：别名空间、space、container、知识库,工作区也是一种仓库，一般用户在工作区工作。
- `目录`：别名文件夹、folder，视为一种特殊的文档，没有内容。
- `文档`：别名页面、Page、Wiki，有多种格式如pdf、md、excel。但无论哪种，你阅读到的都是AIS解析后的干净文本。


## 配置执行环境

收到用户提供的服务地址和 API Token 后，使用当前 Agent 平台自己的私有配置或凭据存储机制，按用户和 AIS 实例保存这组连接信息，供后续会话复用。用户更新连接信息时，同步更新对应记录。密钥只保存在私有凭据存储中，避免写入技能文档、对话回复或执行日志。

每次启动 `scripts/kb_execute.py`（包括上传和下载）时，从当前连接取出这两个值，通过执行工具的子进程环境传入 `KB_EXECUTE_URL`（服务地址）和 `KB_TOKEN`（API Token）。如需限定访问作用域，可额外设置 `KB_ATOMIX_SCOPE_ID` 环境变量，脚本会自动注入 `X-Atomix-Scope-Id` 请求头（显式 `--header` 参数的优先级高于环境变量）。例如，在子进程环境中设置好变量后，运行：

```bash
python3 ./scripts/kb_execute.py "kb ls"
```

如果命令较长、包含多行正文，优先把完整命令写入本地 UTF-8 文本文件，再用 `--command-file` 发送：

```bash
./scripts/kb_execute.py --command-file /tmp/kb-command.txt
```

默认请求体为：

```json
{
  "command": "kb <command> [args]"
}
```

并自动带上请求头：

```text
Content-Type: application/json
token: <KB_TOKEN>
```

用户直接调用时使用自己的凭据。应用内调用时，通过已有的 `--header` 参数透传当前请求的上下文，例如：

```bash
./scripts/kb_execute.py --header "appId=$APP_ID" --header "threadId=$THREAD_ID" "kb ls"
```

有任务上下文时一并传入 `taskId`。服务端按应用能力和可访问仓库执行命令。遇到 `APP_TOOL_DISABLED` 时向用户说明应用能力受限，保留原调用上下文。部署支持的命令可用 `kb help` 查看。

## 运行命令

把真实 KB 命令整体作为一个字符串传给脚本：

```bash
./scripts/kb_execute.py "kb ls"
./scripts/kb_execute.py "kb search --query \"发布流程\" --repo-code TEAM_DOCS --mode hybrid --topk 10"
./scripts/kb_execute.py "kb cat --code 2031630406710923264"
```

遇到需要理解业务对象、关系或规则的问题，优先用题目中的业务术语检索本体。例如，题目问“谁可以调整交易限额”时，先执行：

```bash
./scripts/kb_execute.py 'kb search --ontology "交易限额"'
```

根据命中的关系和规则决定下一步；需要核对规则原文时，用命中文档的 code 执行 `kb cat --code <doc_code>`。

脚本会向执行服务发起 POST 请求并输出响应；如果服务返回 JSON，脚本会格式化打印。脚本退出或 HTTP 请求成功不等于业务成功：检查外层 `Result.code/message` 和内层 `data.success`；失败时保留内层 `errorCode`、`errorMessage`、`errorDetails` 和 `msg`。成功时也要读取 `msg`，它可能说明工作区重定向、纠偏或部分完成；不能只取正文或统一改写为“执行失败”。移动失败或部分完成后，结合返回的实际状态重新查询，不能假定全部回滚或直接重试。

本技能使用 Atomix REST 的 `Result` 包装，不应按 MCP 的扁平 `code/msg/details` 或 `structuredContent` 结构解析。遇到文档处理中/尚未就绪的提示，等待约 10 秒后重试读取；不要重复提交写入。持续未就绪时报告当前状态，不无限轮询。

上传和直接下载使用脚本内置参数。Atomix 中生成临时下载链接可执行 `kb download_link --code <DOC_CODE> --extract-is false`。省略该命令的 `--extract-is` 时返回提取内容链接。对 `kb write` 创建的在线页面优先使用默认值；请求原文件可能返回业务错误。

```bash
./scripts/kb_execute.py --upload-file ./demo.pdf --path-name "/团队空间/附件"
./scripts/kb_execute.py --download-code 2031630406710923264 --save-to /tmp/
./scripts/kb_execute.py --download-code 2031630406710923264 --extract-is true --save-to /tmp/result.md
./scripts/kb_execute.py --download-link-code 2031630406710923264 --extract-is false
```

如果 `--download-code` 返回的是 JSON 错误而不是文件内容，脚本会直接失败退出。此时优先改用 `--download-link-code` 生成票据，再用 `wget` 或 `curl` 验证下载链路。

## 执行前检查

- 先检查本次脚本进程能否取得两个环境变量。缺少时，从当前用户和实例已保存的连接中加载；仅在没有可用配置时向用户询问缺少的值。
- 多行命令、复杂 HTML 优先走 `--command-file`，避免 shell 转义破坏命令正文。

## 默认工作流

0. 先打开[references/read.md](./references/read.md)了解阅读、搜索相关能力。
1. 先定位范围：用 `kb ls`、`kb tree` 或 `kb search`。
2. 锁定唯一对象后，优先使用稳定 `code`。
3. 调用 `kb edit` 修改已有 PAGE 正文前，先执行 `kb cat --code <doc_code> --for-edit` 读取最新可编辑原文（优先返回编辑态和原始 HTML，也可能返回已发布版本/Markdown，逻辑上始终为最新）；附件类文件无法直接编辑，如需修改请普通读取后新建文档。
4. 选择满足需求的最小操作，不要默认整篇重写。

## 全局规则


- 仓库、目录、文档都可能同名。定位路径逐段先在可访问范围内精确匹配 code（包括 UUID 等外部编码，不限于数字 ID），未匹配才按名称解析；出现 `DUPLICATE` 时根据 `candidateCodes` 选择，不能取第一个。搜索的 `--path` 是过滤条件，语义见读取手册。
- 参数值以 `-` 开头时，用 `--参数=值` 绑定，例如 `kb search --query="--help"`、`kb edit --code DOC_12345 --old-string=0 --new-string=-1`；位置参数可放在 `--` 之后。仅加引号不能保证它不被解释为选项。
- 数量、页码参数使用符合边界的整数；例如 `--topk 1.0` 会按数学整数归一化为 `1`，不能用非整数或溢出值。范围读取保持 `A:B` 的整数行号写法。
- 后续分析和修改以 `kb cat` 返回内容为准。
- `kb write` 或 `kb edit` 写入的正文优先是 HTML，不是 Markdown 正文。
- 只有在明确不存在目标文档时才新建。
- 修改已有文档时优先局部变更。
- 删除、移动、显式发布只有用户明确要求时才执行。`kb write` 和 `kb edit` 自带提交发布的副作用，执行前应说明；当前不支持只保存草稿，正文与搜索索引可能异步就绪。
- 处理 `.pdf`、`.xlsx`、`.docx` 等不可直接编辑格式时，默认先读取内容再创建语义等价的 `.md` 文档，除非工具明确支持原格式编辑。


## 按需加载的参考资料

- 读取、搜索、定位和渲染链接：看 [references/read.md](./references/read.md)
- 新建文档、目录、移动、删除、发布：看 [references/write.md](./references/write.md)
- 对已有文档做精确文本替换：看 [references/update.md](./references/update.md)
- 文件上传、下载：看 [references/file-transfer.md](./references/file-transfer.md)
