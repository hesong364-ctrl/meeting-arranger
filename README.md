# 会议安排布置器

> 基于 SPEC v1.0 开发 | MVP 版本

## 快速开始

### 1. 安装依赖

```bash
pip install wcferry zhipuai python-docx openpyxl python-pptx pypdf pyyaml
```

### 2. 配置

编辑 `config/settings.yaml` 配置监听的群和领导信息。

编辑 `config/secrets.yaml` 填写 GLM API Key（已配置）。

### 3. 运行

```bash
python main.py
```

首次运行会弹出微信登录二维码，扫码登录即可。

## 使用方法

### 指令

| 指令 | 功能 |
|------|------|
| `今日汇总` | 查看今日完整清单 |
| `简要` | 查看简要列表 |
| `清空` | 清空今日记录 |
| `帮助` | 查看帮助信息 |

### 标注领导

在消息前加 `@领导姓名`，如：

```
@张总 明天下午开会
```

### 支持的文件格式

- Word (.docx)
- Excel (.xlsx/.xls)
- PPT (.pptx)
- PDF

## 项目结构

```
meeting-arranger/
├── bot/                    # 微信机器人模块
├── parser/                 # 消息解析模块
├── storage/                # 数据存储模块
├── output/                 # 输出格式化模块
├── config/                 # 配置文件
│   ├── settings.yaml       # 主配置
│   └── secrets.yaml        # API密钥（不提交git）
├── data/                   # 数据库文件（自动生成）
├── main.py                 # 主入口
├── SPEC.md                 # 需求规格说明书
├── PLAN.md                 # 实现计划
└── README.md               # 本文件
```

## 注意事项

1. **微信版本**：WeChatFerry 需要特定版本的微信，详见 [WeChatFerry 文档](https://github.com/lich0821/WeChatFerry)
2. **封号风险**：使用非官方接口存在一定风险，建议用小号测试
3. **API Key**：`config/secrets.yaml` 已添加到 `.gitignore`，不会被提交

## 下一步

- [ ] 测试微信消息监听
- [ ] 测试 GLM API 解析
- [ ] 添加更多消息类型识别
- [ ] 优化输出格式
