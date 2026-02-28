# 贡献指南

欢迎为NanoClaw项目贡献代码！以下是一些贡献的指导原则。

## 开发环境设置

1. 克隆仓库：
   ```bash
   git clone https://github.com/yourusername/nanoclaw.git
   cd nanoclaw
   ```

2. 安装开发依赖：
   ```bash
   pip install -e .[dev]
   ```

3. 运行测试：
   ```bash
   pytest
   ```

## 提交代码

1. 创建分支：
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. 提交更改：
   ```bash
   git add .
   git commit -m "Add your commit message"
   ```

3. 推送到远程仓库：
   ```bash
   git push origin feature/your-feature-name
   ```

4. 创建Pull Request。

## 代码风格

- 遵循PEP 8代码风格
- 使用黑色代码格式化器：
  ```bash
  black .
  ```
- 使用isort排序导入：
  ```bash
  isort .
  ```

## 测试

- 为新功能添加测试
- 确保所有测试通过

## 文档

- 更新README.md和文档
- 添加代码注释

## 问题报告

如果发现问题，请在GitHub上创建Issue。