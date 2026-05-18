<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Cross_Platform-Windows%20%7C%20macOS%20%7C%20Linux-informational.svg" alt="Cross Platform">
</p>

<h1 align="center">🧠 NexusMind</h1>

<p align="center">
  <b>Lightweight Personal AI Intelligence Workstation</b><br>
  轻量级个人AI智能工作台
</p>

<p align="center">
  <a href="#-简体中文">简体中文</a> ·
  <a href="#-繁體中文">繁體中文</a> ·
  <a href="#-english">English</a>
</p>

---

<a id="-简体中文"></a>

## 🎉 项目介绍

**NexusMind** 是一款轻量级终端个人AI智能工作台，将 **AI对话、代码分析、文档处理、知识管理** 四大核心能力整合于一个优雅的终端界面中。

### 💡 灵感来源

在AI工具日益碎片化的今天，开发者往往需要在十几个不同的工具之间频繁切换——一个用于AI对话、一个用于代码审查、一个用于文档处理、一个用于知识管理。NexusMind 的诞生正是为了解决这一痛点：**用一个工具，覆盖所有AI辅助工作场景**。

### 🌟 自研差异化亮点

- **🫧 零外部依赖** — 纯Python标准库实现，`pip install` 即可运行，无需安装任何第三方包
- **🔗 多LLM后端** — 统一接口支持 OpenAI / Anthropic / DeepSeek / Ollama，一键切换
- **📦 本地优先** — 所有数据存储在本地 `~/.nexusmind/`，隐私零泄露
- **🎨 精美TUI** — 内置终端仪表板，支持4种主题，键盘快捷键操作
- **🧩 模块化架构** — 四大核心模块可独立使用，也可在仪表板中无缝切换
- **🚀 极速启动** — 冷启动 < 100ms，无冗余加载

---

## ✨ 核心特性

### 💬 AI对话模块
- **多轮对话管理** — 创建、切换、删除多个对话会话
- **上下文窗口** — 智能管理上下文长度，自动截断超长历史
- **系统提示词** — 自定义系统提示词模板
- **对话导出** — 一键导出对话为 Markdown 格式
- **流式输出** — 实时显示AI回复，体验流畅

### 🔍 代码分析模块
- **代码统计** — 行数、字符数、文件数、注释率等多维度统计
- **语言检测** — 基于30+种文件扩展名的编程语言自动识别
- **复杂度分析** — 简化版圈复杂度估算，快速定位复杂函数
- **目录树生成** — 美观的树形目录结构展示
- **批量分析** — 支持整个项目目录的递归分析

### 📄 文档处理模块
- **智能摘要** — 基于句子重要性的文本摘要提取
- **关键词提取** — TF-IDF 简化版关键词自动识别
- **文本统计** — 字数、段落数、阅读时间估算
- **Markdown验证** — 格式检查与自动修复建议
- **元数据提取** — 标题、链接、代码块等结构化信息提取

### 📚 知识管理模块
- **知识条目CRUD** — 创建、查看、编辑、删除知识条目
- **标签系统** — 多标签分类，标签云展示
- **全文搜索** — 基于TF-IDF的语义搜索
- **知识关联** — 条目间建立引用关系
- **导入导出** — 支持 JSON / Markdown 格式互转

---

## 🚀 快速开始

### 📋 环境要求

- **Python** >= 3.8（推荐 3.10+）
- **操作系统**：Windows / macOS / Linux
- **网络**：使用云端LLM时需要网络连接（Ollama本地模型无需网络）

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind

# 安装（开发模式）
pip install -e .

# 或者直接运行，无需安装
python -m nexusmind --help
```

### 🎮 基本使用

```bash
# 查看版本
nexusmind --version

# 启动交互式TUI仪表板
nexusmind dashboard

# AI对话 - 进入交互式聊天
nexusmind chat

# 代码分析 - 分析指定目录
nexusmind code analyze /path/to/project

# 代码分析 - 生成目录树
nexusmind code tree /path/to/project

# 文档处理 - 提取摘要
nexusmind doc summary document.md

# 文档处理 - 提取关键词
nexusmind doc keywords document.md

# 知识管理 - 添加知识条目
nexusmind knowledge add --title "Python装饰器" --content "装饰器是..."

# 知识管理 - 搜索知识
nexusmind knowledge search "装饰器"

# 知识管理 - 列出所有条目
nexusmind knowledge list

# 配置管理 - 查看当前配置
nexusmind config show

# 配置管理 - 查看支持的LLM提供商
nexusmind config providers
```

---

## 📖 详细使用指南

### 🔧 配置LLM后端

首次运行时，NexusMind 会自动创建配置文件 `~/.nexusmind/config.json`。你可以通过环境变量或直接编辑配置文件来设置API密钥：

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key-here"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key-here"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key-here"

# Ollama（本地运行，无需API密钥）
# 确保 Ollama 服务已启动：ollama serve
```

配置文件示例：

```json
{
  "version": "1.0.0",
  "llm": {
    "default_provider": "openai",
    "providers": {
      "openai": {
        "api_key": "${OPENAI_API_KEY}",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini"
      },
      "anthropic": {
        "api_key": "${ANTHROPIC_API_KEY}",
        "default_model": "claude-sonnet-4-20250514"
      },
      "deepseek": {
        "api_key": "${DEEPSEEK_API_KEY}",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat"
      },
      "ollama": {
        "base_url": "http://localhost:11434",
        "default_model": "llama3"
      }
    }
  },
  "theme": "auto",
  "storage_path": "~/.nexusmind/data"
}
```

### 💬 AI对话进阶用法

```bash
# 创建新会话并设置系统提示词
nexusmind chat --system "你是一个Python专家"

# 指定使用特定LLM后端
nexusmind chat --provider deepseek

# 导出当前对话为Markdown
nexusmind chat --export conversation.md

# 列出所有历史会话
nexusmind chat --list

# 继续某个历史会话
nexusmind chat --session <session-id>
```

### 🔍 代码分析进阶用法

```bash
# 分析当前目录（递归）
nexusmind code analyze .

# 仅分析特定文件类型
nexusmind code analyze . --ext .py,.js

# 输出JSON格式报告
nexusmind code analyze . --format json

# 显示详细复杂度报告
nexusmind code analyze . --complexity
```

### 📚 知识管理进阶用法

```bash
# 添加带标签的知识条目
nexusmind knowledge add --title "设计模式" --content "..." --tags "设计,模式,面向对象"

# 按标签搜索
nexusmind knowledge search --tag "设计"

# 导出所有知识为Markdown
nexusmind knowledge export --format markdown --output knowledge_base.md

# 从Markdown文件导入
nexusmind knowledge import --file knowledge_base.md

# 删除指定条目
nexusmind knowledge delete <entry-id>
```

---

## 💡 设计思路与迭代规划

### 🏗️ 设计理念

NexusMind 遵循 **"简单即强大"** 的设计哲学：

1. **零依赖原则** — 不引入任何第三方依赖，降低安装门槛，提升可靠性
2. **模块解耦** — 四大模块独立运行，通过统一接口通信，便于扩展
3. **本地优先** — 所有数据默认存储在本地，用户完全掌控自己的数据
4. **渐进增强** — 核心功能无需LLM即可使用（代码分析、文档处理、知识管理），AI能力作为增强层

### 🔧 技术选型原因

| 技术选择 | 原因 |
|---------|------|
| Python 标准库 | 零依赖、跨平台、生态成熟 |
| JSON 存储 | 轻量级、人类可读、无需数据库 |
| argparse | 标准库CLI框架、无额外依赖 |
| TF-IDF | 简洁有效的文本特征提取算法 |

### 🗺️ 后续迭代计划

- [ ] **v1.1** — 增加代码重构建议模块
- [ ] **v1.2** — 增加插件系统，支持第三方模块扩展
- [ ] **v1.3** — 增加Web仪表板界面
- [ ] **v2.0** — 增加向量数据库集成，提升语义搜索能力
- [ ] **v2.1** — 增加多用户支持与数据同步

---

## 📦 打包与部署指南

### 📥 从源码安装

```bash
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind
pip install -e .
```

### 🐍 使用pip直接安装

```bash
pip install nexusmind
```

### 🐳 Docker部署（可选）

```bash
docker build -t nexusmind .
docker run -it -v ~/.nexusmind:/root/.nexusmind nexusmind
```

### ⚙️ 兼容环境

| 环境 | 最低版本 | 推荐版本 |
|------|---------|---------|
| Python | 3.8 | 3.10+ |
| Windows | Windows 10 | Windows 11 |
| macOS | 10.15 Catalina | 12+ Monterey |
| Linux | Ubuntu 20.04 | Ubuntu 22.04+ |

---

## 🤝 贡献指南

我们欢迎任何形式的贡献！请遵循以下流程：

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'feat: 添加某功能'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 📝 提交规范

遵循 Angular Commit Convention：

- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具链相关

### 🐛 Issue反馈

请使用 [GitHub Issues](https://github.com/gitstq/NexusMind/issues) 提交Bug报告或功能建议，提交时请包含：

- 问题描述
- 复现步骤
- 期望行为
- 实际行为
- 运行环境信息

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License

Copyright (c) 2026 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

<a id="-繁體中文"></a>

## 🎉 專案介紹

**NexusMind** 是一款輕量級終端個人AI智慧工作台，將 **AI對話、程式碼分析、文件處理、知識管理** 四大核心能力整合於一個優雅的終端介面中。

### 💡 靈感來源

在AI工具日益碎片化的今天，開發者往往需要在十幾個不同的工具之間頻繁切換——一個用於AI對話、一個用於程式碼審查、一個用於文件處理、一個用於知識管理。NexusMind 的誕生正是為了解決這一痛點：**用一個工具，覆蓋所有AI輔助工作場景**。

### 🌟 自研差異化亮點

- **🫧 零外部依賴** — 純Python標準庫實現，`pip install` 即可運行，無需安裝任何第三方套件
- **🔗 多LLM後端** — 統一介面支援 OpenAI / Anthropic / DeepSeek / Ollama，一鍵切換
- **📦 本地優先** — 所有資料儲存在本地 `~/.nexusmind/`，隱私零洩露
- **🎨 精美TUI** — 內建終端儀表板，支援4種主題，鍵盤快捷鍵操作
- **🧩 模組化架構** — 四大核心模組可獨立使用，也可在儀表板中無縫切換
- **🚀 極速啟動** — 冷啟動 < 100ms，無冗餘載入

---

## ✨ 核心特性

### 💬 AI對話模組
- **多輪對話管理** — 建立、切換、刪除多個對話會話
- **上下文視窗** — 智慧管理上下文長度，自動截斷超長歷史
- **系統提示詞** — 自訂系統提示詞範本
- **對話匯出** — 一鍵匯出對話為 Markdown 格式
- **串流輸出** — 即時顯示AI回覆，體驗流暢

### 🔍 程式碼分析模組
- **程式碼統計** — 行數、字元數、檔案數、註解率等多維度統計
- **語言偵測** — 基於30+種檔案副檔名的程式語言自動識別
- **複雜度分析** — 簡化版圈複雜度估算，快速定位複雜函式
- **目錄樹生成** — 美觀的樹形目錄結構展示
- **批次分析** — 支援整個專案目錄的遞迴分析

### 📄 文件處理模組
- **智慧摘要** — 基於句子重要性的文本摘要提取
- **關鍵詞提取** — TF-IDF 簡化版關鍵詞自動識別
- **文本統計** — 字數、段落數、閱讀時間估算
- **Markdown驗證** — 格式檢查與自動修復建議
- **元資料提取** — 標題、連結、程式碼區塊等結構化資訊提取

### 📚 知識管理模組
- **知識條目CRUD** — 建立、檢視、編輯、刪除知識條目
- **標籤系統** — 多標籤分類，標籤雲展示
- **全文搜尋** — 基於TF-IDF的語意搜尋
- **知識關聯** — 條目間建立引用關係
- **匯入匯出** — 支援 JSON / Markdown 格式互轉

---

## 🚀 快速開始

### 📋 環境要求

- **Python** >= 3.8（推薦 3.10+）
- **作業系統**：Windows / macOS / Linux
- **網路**：使用雲端LLM時需要網路連線（Ollama本地模型無需網路）

### 📦 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind

# 安裝（開發模式）
pip install -e .

# 或者直接運行，無需安裝
python -m nexusmind --help
```

### 🎮 基本使用

```bash
# 查看版本
nexusmind --version

# 啟動互動式TUI儀表板
nexusmind dashboard

# AI對話 - 進入互動式聊天
nexusmind chat

# 程式碼分析 - 分析指定目錄
nexusmind code analyze /path/to/project

# 程式碼分析 - 生成目錄樹
nexusmind code tree /path/to/project

# 文件處理 - 提取摘要
nexusmind doc summary document.md

# 文件處理 - 提取關鍵詞
nexusmind doc keywords document.md

# 知識管理 - 新增知識條目
nexusmind knowledge add --title "Python裝飾器" --content "裝飾器是..."

# 知識管理 - 搜尋知識
nexusmind knowledge search "裝飾器"

# 知識管理 - 列出所有條目
nexusmind knowledge list

# 設定管理 - 查看當前設定
nexusmind config show

# 設定管理 - 查看支援的LLM提供商
nexusmind config providers
```

---

## 📖 詳細使用指南

### 🔧 設定LLM後端

首次運行時，NexusMind 會自動建立設定檔 `~/.nexusmind/config.json`。你可以透過環境變數或直接編輯設定檔來設定API金鑰：

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key-here"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key-here"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key-here"

# Ollama（本地運行，無需API金鑰）
# 確保 Ollama 服務已啟動：ollama serve
```

### 💬 AI對話進階用法

```bash
# 建立新會話並設定系統提示詞
nexusmind chat --system "你是一個Python專家"

# 指定使用特定LLM後端
nexusmind chat --provider deepseek

# 匯出當前對話為Markdown
nexusmind chat --export conversation.md

# 列出所有歷史會話
nexusmind chat --list

# 繼續某個歷史會話
nexusmind chat --session <session-id>
```

### 🔍 程式碼分析進階用法

```bash
# 分析當前目錄（遞迴）
nexusmind code analyze .

# 僅分析特定檔案類型
nexusmind code analyze . --ext .py,.js

# 輸出JSON格式報告
nexusmind code analyze . --format json

# 顯示詳細複雜度報告
nexusmind code analyze . --complexity
```

### 📚 知識管理進階用法

```bash
# 新增帶標籤的知識條目
nexusmind knowledge add --title "設計模式" --content "..." --tags "設計,模式,面向物件"

# 按標籤搜尋
nexusmind knowledge search --tag "設計"

# 匯出所有知識為Markdown
nexusmind knowledge export --format markdown --output knowledge_base.md

# 從Markdown檔案匯入
nexusmind knowledge import --file knowledge_base.md

# 刪除指定條目
nexusmind knowledge delete <entry-id>
```

---

## 💡 設計思路與迭代規劃

### 🏗️ 設計理念

NexusMind 遵循 **"簡單即強大"** 的設計哲學：

1. **零依賴原則** — 不引入任何第三方依賴，降低安裝門檻，提升可靠性
2. **模組解耦** — 四大模組獨立運行，透過統一介面通信，便於擴展
3. **本地優先** — 所有資料預設儲存在本地，使用者完全掌控自己的資料
4. **漸進增強** — 核心功能無需LLM即可使用（程式碼分析、文件處理、知識管理），AI能力作為增強層

### 🗺️ 後續迭代計畫

- [ ] **v1.1** — 增加程式碼重構建議模組
- [ ] **v1.2** — 增加外掛系統，支援第三方模組擴展
- [ ] **v1.3** — 增加Web儀表板介面
- [ ] **v2.0** — 增加向量資料庫整合，提升語意搜尋能力
- [ ] **v2.1** — 增加多用戶支援與資料同步

---

## 📦 打包與部署指南

### 📥 從原始碼安裝

```bash
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind
pip install -e .
```

### ⚙️ 相容環境

| 環境 | 最低版本 | 推薦版本 |
|------|---------|---------|
| Python | 3.8 | 3.10+ |
| Windows | Windows 10 | Windows 11 |
| macOS | 10.15 Catalina | 12+ Monterey |
| Linux | Ubuntu 20.04 | Ubuntu 22.04+ |

---

## 🤝 貢獻指南

我們歡迎任何形式的貢獻！請遵循以下流程：

1. **Fork** 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'feat: 新增某功能'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 📝 提交規範

遵循 Angular Commit Convention：

- `feat:` 新增功能
- `fix:` 修復問題
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具鏈相關

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="-english"></a>

## 🎉 Introduction

**NexusMind** is a lightweight terminal-based personal AI intelligence workstation that integrates four core capabilities — **AI Chat, Code Analysis, Document Processing, and Knowledge Management** — into one elegant terminal interface.

### 💡 Inspiration

In an era of increasingly fragmented AI tools, developers constantly switch between a dozen different applications — one for AI chat, another for code review, another for document processing, and yet another for knowledge management. NexusMind was born to solve this pain point: **one tool to cover all AI-assisted work scenarios**.

### 🌟 Differentiation Highlights

- **🫧 Zero Dependencies** — Built entirely with Python standard library, `pip install` and go
- **🔗 Multi-LLM Backend** — Unified interface for OpenAI / Anthropic / DeepSeek / Ollama
- **📦 Local-First** — All data stored locally at `~/.nexusmind/`, zero privacy leaks
- **🎨 Beautiful TUI** — Built-in terminal dashboard with 4 themes and keyboard shortcuts
- **🧩 Modular Architecture** — Four core modules work independently or seamlessly together
- **🚀 Lightning Fast** — Cold start < 100ms with no unnecessary loading

---

## ✨ Core Features

### 💬 AI Chat Module
- **Multi-turn Conversations** — Create, switch, and delete multiple chat sessions
- **Context Window Management** — Intelligent context length management with auto-truncation
- **System Prompts** — Customizable system prompt templates
- **Conversation Export** — One-click export to Markdown format
- **Streaming Output** — Real-time AI response display

### 🔍 Code Analysis Module
- **Code Statistics** — Lines, characters, files, comment ratio and more
- **Language Detection** — Auto-detect 30+ programming languages by file extension
- **Complexity Analysis** — Simplified cyclomatic complexity estimation
- **Directory Tree** — Beautiful tree-structured directory visualization
- **Batch Analysis** — Recursive analysis of entire project directories

### 📄 Document Processing Module
- **Smart Summarization** — Sentence importance-based text extraction
- **Keyword Extraction** — Simplified TF-IDF keyword identification
- **Text Statistics** — Word count, paragraph count, reading time estimation
- **Markdown Validation** — Format checking and auto-fix suggestions
- **Metadata Extraction** — Titles, links, code blocks and more

### 📚 Knowledge Management Module
- **Knowledge Entry CRUD** — Create, view, edit, and delete entries
- **Tag System** — Multi-tag categorization with tag cloud display
- **Full-Text Search** — TF-IDF-based semantic search
- **Knowledge Linking** — Build references between entries
- **Import/Export** — JSON / Markdown format conversion

---

## 🚀 Quick Start

### 📋 Requirements

- **Python** >= 3.8 (recommended: 3.10+)
- **OS**: Windows / macOS / Linux
- **Network**: Required for cloud LLMs (Ollama local models work offline)

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind

# Install (development mode)
pip install -e .

# Or run directly without installation
python -m nexusmind --help
```

### 🎮 Basic Usage

```bash
# Check version
nexusmind --version

# Launch interactive TUI dashboard
nexusmind dashboard

# AI Chat - Start interactive conversation
nexusmind chat

# Code Analysis - Analyze a directory
nexusmind code analyze /path/to/project

# Code Analysis - Generate directory tree
nexusmind code tree /path/to/project

# Document Processing - Extract summary
nexusmind doc summary document.md

# Document Processing - Extract keywords
nexusmind doc keywords document.md

# Knowledge Management - Add entry
nexusmind knowledge add --title "Python Decorators" --content "Decorators are..."

# Knowledge Management - Search
nexusmind knowledge search "decorator"

# Knowledge Management - List all entries
nexusmind knowledge list

# Config - Show current configuration
nexusmind config show

# Config - List supported LLM providers
nexusmind config providers
```

---

## 📖 Detailed Usage Guide

### 🔧 Configuring LLM Backends

On first run, NexusMind automatically creates a config file at `~/.nexusmind/config.json`. Set API keys via environment variables or edit the config directly:

```bash
# OpenAI
export OPENAI_API_KEY="sk-your-key-here"

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-your-key-here"

# DeepSeek
export DEEPSEEK_API_KEY="sk-your-key-here"

# Ollama (local, no API key needed)
# Make sure Ollama is running: ollama serve
```

### 💬 Advanced Chat Usage

```bash
# Create session with custom system prompt
nexusmind chat --system "You are a Python expert"

# Use a specific LLM backend
nexusmind chat --provider deepseek

# Export conversation to Markdown
nexusmind chat --export conversation.md

# List all sessions
nexusmind chat --list

# Resume a specific session
nexusmind chat --session <session-id>
```

### 🔍 Advanced Code Analysis

```bash
# Analyze current directory (recursive)
nexusmind code analyze .

# Analyze specific file types only
nexusmind code analyze . --ext .py,.js

# Output JSON format report
nexusmind code analyze . --format json

# Show detailed complexity report
nexusmind code analyze . --complexity
```

### 📚 Advanced Knowledge Management

```bash
# Add entry with tags
nexusmind knowledge add --title "Design Patterns" --content "..." --tags "design,patterns,oop"

# Search by tag
nexusmind knowledge search --tag "design"

# Export all knowledge to Markdown
nexusmind knowledge export --format markdown --output knowledge_base.md

# Import from Markdown file
nexusmind knowledge import --file knowledge_base.md

# Delete specific entry
nexusmind knowledge delete <entry-id>
```

---

## 💡 Design Philosophy & Roadmap

### 🏗️ Design Principles

NexusMind follows the philosophy of **"Simplicity is Power"**:

1. **Zero Dependencies** — No third-party packages, lower installation barrier, higher reliability
2. **Module Decoupling** — Four modules run independently, communicate via unified interfaces
3. **Local-First** — All data stored locally by default, users have full control
4. **Progressive Enhancement** — Core features work without LLM (code analysis, docs, knowledge), AI as enhancement layer

### 🗺️ Roadmap

- [ ] **v1.1** — Code refactoring suggestions module
- [ ] **v1.2** — Plugin system for third-party module extensions
- [ ] **v1.3** — Web dashboard interface
- [ ] **v2.0** — Vector database integration for enhanced semantic search
- [ ] **v2.1** — Multi-user support with data synchronization

---

## 📦 Packaging & Deployment

### 📥 Install from Source

```bash
git clone https://github.com/gitstq/NexusMind.git
cd NexusMind
pip install -e .
```

### ⚙️ Compatible Environments

| Environment | Minimum | Recommended |
|------------|---------|-------------|
| Python | 3.8 | 3.10+ |
| Windows | Windows 10 | Windows 11 |
| macOS | 10.15 Catalina | 12+ Monterey |
| Linux | Ubuntu 20.04 | Ubuntu 22.04+ |

---

## 🤝 Contributing

Contributions of all forms are welcome! Please follow this workflow:

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -m 'feat: add some feature'`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a **Pull Request**

### 📝 Commit Convention

Following Angular Commit Convention:

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `refactor:` Code refactoring
- `test:` Test related
- `chore:` Build/toolchain related

### 🐛 Issue Reporting

Please use [GitHub Issues](https://github.com/gitstq/NexusMind/issues) to submit bug reports or feature requests. Include:

- Problem description
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment information

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

```
MIT License

Copyright (c) 2026 gitstq

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
