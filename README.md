# AI Duplicate Photo Cleaner 🖼️✨

> 智能检测并清理重复照片，释放磁盘空间，让你的图库保持整洁。

## 功能特性

- 🔍 **精确重复检测** — MD5 哈希，100% 准确识别完全相同的文件
- 🧠 **AI 视觉相似检测** — 感知哈希（pHash）算法，识别不同分辨率/压缩率的相似图片
- 🛡️ **安全删除** — 移入回收站而非直接删除，支持一键恢复
- 📊 **智能保留策略** — 自动保留分辨率最高的版本
- 🚀 **批量处理** — 递归扫描整个目录树
- 👁️ **预览模式** — `--dry-run` 先看结果再决定是否清理

## 支持格式

`.jpg` `.jpeg` `.png` `.bmp` `.gif` `.webp` `.tiff`

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 使用方法

```bash
# 清理指定目录
python cleaner.py ~/Pictures

# 预览模式（不实际移动文件）
python cleaner.py ~/Pictures --dry-run

# 只检测完全相同的文件（跳过相似度分析，速度更快）
python cleaner.py ~/Pictures --no-similar
```

### 示例输出

```
==================================================
📂 扫描目录: /Users/you/Pictures
==================================================

📸 共找到 1,234 张图片

── 第一步：精确重复检测（MD5）──
✅ 保留: /Users/you/Pictures/vacation/IMG_001.jpg
🗑️  /Users/you/Pictures/backup/IMG_001_copy.jpg  →  .duplicate_trash/

── 第二步：视觉相似检测（pHash AI）──
🔍 计算感知哈希...
🧠 AI 相似度分析中...
✅ 保留: /Users/you/Pictures/IMG_4K.jpg
🗑️  /Users/you/Pictures/IMG_compressed.jpg  →  .duplicate_trash/

==================================================
🎉 清理完成！共移除 47 个重复文件
📁 已移入回收站: /Users/you/Pictures/.duplicate_trash
💡 如需恢复，请从回收站目录手动还原
==================================================
```

## 算法说明

| 算法 | 用途 | 准确率 |
|------|------|--------|
| MD5 哈希 | 完全相同文件 | 100% |
| 感知哈希 pHash | 视觉相似图片 | ~95% |

感知哈希通过将图片缩小到 8×8 灰度图并计算 DCT 变换，生成 64 位指纹。
两张图片的汉明距离 ≤ 8 时判定为相似（可通过 `PHASH_THRESHOLD` 调整）。

## 项目结构

```
ai-duplicate-photo-cleaner/
├── cleaner.py          # 核心清理模块
├── requirements.txt    # Python 依赖
├── tests/
│   └── test_cleaner.py # 单元测试
└── README.md
```

## 贡献

欢迎提交 Issue 和 PR！

## License

MIT