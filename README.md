# mem-agent

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-1.0%2B-orange)](https://modelcontextprotocol.io)

**Memory MCP Server** — 标准化 Agent 记忆服务，让 AI Agent 拥有持久化、可演化的记忆能力。

> 🎓 同时也是本人的本科毕设项目，研究方向为 *"工具增强型 LLM Agent 的自适应记忆巩固策略"*。

## 核心特性

- **7 种 MCP 工具** — `memory_add` / `search` / `update` / `forget` / `consolidate` / `stats` / `summarize`
- **8 种记忆类型** — episodic, semantic, procedural, tool_output, tool_error, tool_chain, user_preference, environment_state
- **多信号检索** — 语义相似度 + 关键词匹配 + 实体链接，三路融合排序
- **6 种巩固策略** — recency, frequency, importance, surprise, utility, hybrid-adaptive（逐步实现中）
- **即插即用** — 标准 MCP 协议，任何 MCP Agent 都可直接接入

## 快速开始

### 安装

```bash
git clone https://github.com/MichaelWolf-Baige/mem-agent.git
cd mem-agent
pip install -e .
```

### 配置到 Claude Code

在 `~/.claude/.mcp.json` 中添加：

```json
{
  "mcpServers": {
    "mem-agent": {
      "command": "python",
      "args": ["-m", "mem_agent.server"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

### 使用示例

Agent 可以这样使用记忆工具：

```
# 存储一段工具调用结果
memory_add("search_web('GPT-5 release') returned 10 results...",
           memory_type="tool_output",
           tool_name="search_web")

# 存储一个错误模式（下次可以避免）
memory_add("search_arxiv() failed with rate limit when > 5 concurrent requests",
           memory_type="tool_error",
           tool_name="search_arxiv")

# 搜索相关记忆
memory_search("arxiv API rate limits", limit=5, memory_types=["tool_error"])

# 运行记忆巩固（会话结束时）
memory_consolidate(strategy="frequency")
```

## 架构

```
Agent → MCP Protocol → Memory MCP Server
                          ├── Episodic Buffer (short-term, in-memory)
                          ├── Consolidation Engine (6 strategies)
                          └── Long-Term Store (ChromaDB + entity index)
```

## 记忆类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `episodic` | 原始交互记录 | "用户问了我关于气候变化的问题" |
| `semantic` | 抽象化的事实知识 | "用户关注环境议题" |
| `procedural` | 操作技能/流程 | "处理 PDF 的标准流程是..." |
| `tool_output` | 工具返回结果 | "search_arxiv 返回了 15 篇论文" |
| `tool_error` | 工具调用失败 | "GitHub API 401 → token 过期" |
| `tool_chain` | 成功工具序列 | "search → fetch → summarize 流程有效" |
| `user_preference` | 用户偏好 | "用户偏好中文回答" |
| `environment_state` | 环境状态 | "当前工作目录是 /project/src" |

## 巩固策略（逐步实现）

| 策略 | 状态 | 原理 |
|------|------|------|
| Recency | ✅ 已实现 | 最近使用的记忆权重最高 |
| Frequency | ✅ 已实现 | 检索频次越高越重要 |
| Importance | 🔜 计划中 | LLM 评估记忆内容重要性 |
| Surprise | 🔜 计划中 | 与预期偏离越大越值得保留 |
| Utility | 🔜 计划中 | 对任务成功有正向贡献的记忆 |
| Hybrid-Adaptive | 🔜 计划中 | 根据任务类型自动组合策略 |

## 项目结构

```
mem-agent/
├── src/mem_agent/
│   ├── server.py              # MCP Server 入口
│   ├── tools.py               # MCP Tool 定义
│   ├── memory/                # 记忆系统核心
│   │   ├── types.py           # 数据类型定义
│   │   ├── buffer.py          # 短期缓冲区
│   │   ├── store.py           # 长期存储 (ChromaDB)
│   │   └── retriever.py       # 多信号检索
│   ├── consolidation/         # 巩固策略
│   │   ├── engine.py          # 巩固引擎 + 策略实现
│   │   └── (strategies...)    # 更多策略
│   └── utils/                 # 工具模块
│       └── config.py          # 全局配置
├── tests/
├── data/                      # 评估数据集
├── demo/                      # Streamlit 可视化
└── paper/                     # 毕设论文
```

## 依赖

- Python >= 3.10
- mcp >= 1.0.0
- chromadb >= 0.5.0
- numpy >= 1.24
- pydantic >= 2.0

## License

MIT — 详见 [LICENSE](LICENSE)
