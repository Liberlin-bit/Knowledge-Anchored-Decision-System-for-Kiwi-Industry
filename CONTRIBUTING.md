# 贡献指南

感谢您对 KADS-Kiwi 项目的兴趣！我们欢迎任何形式的贡献，包括但不限于：

- 🐛 报告 Bug
- 💡 提出新功能建议
- 📝 完善文档
- 🔧 提交代码改进
- 🎨 优化用户界面

## 开发环境设置

```bash
# 1. 克隆仓库
git clone https://github.com/Liberlin-bit/Knowledge-Anchored-Decision-System-for-Kiwi-Industry.git

# 2. 创建开发分支
git checkout -b feature/your-feature-name

# 3. 安装开发依赖
pip install -r requirements.txt

# 4. 安装预提交钩子（可选）
pip install pre-commit
pre-commit install
```

## 提交规范

### 提交信息格式

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### 类型说明

- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建过程或辅助工具变动

### 示例

```
feat(satellite): 添加 Landsat 8 云掩膜过滤

- 添加 QA_PIXEL 位运算过滤逻辑
- 支持 dilated_cloud, cloud, cloud_shadow 检测

Closes #123
```

## 代码规范

### Python 代码风格

- 遵循 PEP 8
- 使用 4 空格缩进
- 最大行长度 100 字符
- 使用类型注解（推荐）

### 命名规范

- 函数/方法：`snake_case`
- 类名：`PascalCase`
- 常量：`UPPER_SNAKE_CASE`
- 私有变量： `_leading_underscore`

## 测试要求

- 新功能必须包含单元测试
- 修复 Bug 时添加回归测试
- 运行测试：

```bash
pytest tests/
```

## Pull Request 流程

1. **Fork** 仓库
2. 创建功能分支：`git checkout -b feature/amazing-feature`
3. 编写代码并添加测试
4. 提交更改：`git commit -m 'feat: add amazing feature'`
5. 推送分支：`git push origin feature/amazing-feature`
6. 在 GitHub 上创建 Pull Request
7. 等待代码审查
8. 根据反馈进行修改
9. 合并后删除分支

## 问题反馈

请使用 GitHub Issues 进行：

- Bug 报告（包含复现步骤）
- 功能请求（说明使用场景）
- 文档问题

---

💬 如有疑问，欢迎在 Discussion 中提问！