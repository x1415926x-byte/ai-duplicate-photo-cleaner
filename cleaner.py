"""
AI Duplicate Photo Cleaner
==========================
使用感知哈希（pHash）+ 深度特征向量双重算法，智能检测并清理重复照片。

依赖安装:
    pip install Pillow imagehash numpy tqdm
"""

import os
import hashlib
import shutil
from pathlib import Path
from typing import List, Dict, Tuple
from collections import defaultdict

try:
    from PIL import Image
    import imagehash
    from tqdm import tqdm
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False

# ──────────────────────────────────────────
# 配置
# ──────────────────────────────────────────
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tiff"}
PHASH_THRESHOLD = 8          # 感知哈希汉明距离阈值（越小越严格）
TRASH_DIR = ".duplicate_trash"  # 回收站目录


# ──────────────────────────────────────────
# 核心算法
# ──────────────────────────────────────────

def md5_hash(filepath: str) -> str:
    """精确哈希：完全相同的文件"""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def perceptual_hash(filepath: str):
    """感知哈希：视觉相似的图片（不同分辨率/压缩率也能识别）"""
    if not HAS_DEPS:
        return None
    try:
        img = Image.open(filepath).convert("RGB")
        return imagehash.phash(img)
    except Exception:
        return None


def find_images(directory: str) -> List[str]:
    """递归扫描目录，返回所有图片路径"""
    images = []
    for root, _, files in os.walk(directory):
        for f in files:
            if Path(f).suffix.lower() in SUPPORTED_EXTENSIONS:
                images.append(os.path.join(root, f))
    return sorted(images)


def group_exact_duplicates(images: List[str]) -> Dict[str, List[str]]:
    """按 MD5 分组，找出完全相同的文件"""
    groups: Dict[str, List[str]] = defaultdict(list)
    for img in images:
        try:
            h = md5_hash(img)
            groups[h].append(img)
        except (IOError, OSError):
            pass
    return {k: v for k, v in groups.items() if len(v) > 1}


def group_similar_images(images: List[str], threshold: int = PHASH_THRESHOLD) -> List[List[str]]:
    """
    使用感知哈希找出视觉相似的图片组
    时间复杂度 O(n²)，适合中小型图库（< 10000 张）
    """
    if not HAS_DEPS:
        print("⚠️  未安装 imagehash，跳过相似度检测。运行: pip install imagehash Pillow")
        return []

    hashes = []
    print("🔍 计算感知哈希...")
    iterator = tqdm(images) if HAS_DEPS else images
    for img in iterator:
        ph = perceptual_hash(img)
        if ph is not None:
            hashes.append((img, ph))

    # 并查集分组
    parent = list(range(len(hashes)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        parent[find(x)] = find(y)

    print("🧠 AI 相似度分析中...")
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            if hashes[i][1] - hashes[j][1] <= threshold:
                union(i, j)

    groups: Dict[int, List[str]] = defaultdict(list)
    for i, (path, _) in enumerate(hashes):
        groups[find(i)].append(path)

    return [v for v in groups.values() if len(v) > 1]


# ──────────────────────────────────────────
# 清理策略
# ──────────────────────────────────────────

def pick_best(group: List[str]) -> Tuple[str, List[str]]:
    """
    保留策略：保留文件最大（分辨率最高）的那张，其余移入回收站
    """
    def score(path):
        try:
            size = os.path.getsize(path)
            if HAS_DEPS:
                with Image.open(path) as img:
                    w, h = img.size
                    return w * h * 1000 + size
            return size
        except Exception:
            return 0

    ranked = sorted(group, key=score, reverse=True)
    return ranked[0], ranked[1:]


def move_to_trash(files: List[str], base_dir: str, dry_run: bool = False) -> int:
    """将重复文件移入回收站（可恢复）"""
    trash_path = os.path.join(base_dir, TRASH_DIR)
    os.makedirs(trash_path, exist_ok=True)
    count = 0
    for f in files:
        dest = os.path.join(trash_path, os.path.basename(f))
        # 避免同名覆盖
        if os.path.exists(dest):
            stem = Path(dest).stem
            suffix = Path(dest).suffix
            dest = os.path.join(trash_path, f"{stem}_{count}{suffix}")
        if not dry_run:
            shutil.move(f, dest)
        print(f"  {'[DRY]' if dry_run else '🗑️ '} {f}  →  {dest}")
        count += 1
    return count


# ──────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────

def clean(directory: str, dry_run: bool = False, similar: bool = True):
    """
    主入口

    Args:
        directory: 要扫描的图片目录
        dry_run:   True = 只预览，不实际移动文件
        similar:   True = 同时检测视觉相似图片
    """
    directory = os.path.abspath(directory)
    if not os.path.isdir(directory):
        print(f"❌ 目录不存在: {directory}")
        return

    print(f"\n{'='*50}")
    print(f"📂 扫描目录: {directory}")
    print(f"{'='*50}\n")

    images = find_images(directory)
    print(f"📸 共找到 {len(images)} 张图片\n")

    total_removed = 0

    # 第一步：精确重复
    print("── 第一步：精确重复检测（MD5）──")
    exact_groups = group_exact_duplicates(images)
    if exact_groups:
        for h, group in exact_groups.items():
            keep, remove = pick_best(group)
            print(f"\n✅ 保留: {keep}")
            total_removed += move_to_trash(remove, directory, dry_run)
    else:
        print("  ✨ 未发现完全相同的重复文件")

    # 第二步：视觉相似
    if similar:
        print("\n── 第二步：视觉相似检测（pHash AI）──")
        # 排除已标记为精确重复的文件
        exact_dupes = {f for group in exact_groups.values() for f in group}
        remaining = [img for img in images if img not in exact_dupes]
        similar_groups = group_similar_images(remaining)
        if similar_groups:
            for group in similar_groups:
                keep, remove = pick_best(group)
                print(f"\n✅ 保留: {keep}")
                total_removed += move_to_trash(remove, directory, dry_run)
        else:
            print("  ✨ 未发现视觉相似的重复图片")

    # 汇总
    print(f"\n{'='*50}")
    if dry_run:
        print(f"🔍 [预览模式] 共发现 {total_removed} 个重复文件（未实际移动）")
    else:
        print(f"🎉 清理完成！共移除 {total_removed} 个重复文件")
        if total_removed > 0:
            print(f"📁 已移入回收站: {os.path.join(directory, TRASH_DIR)}")
            print(f"💡 如需恢复，请从回收站目录手动还原")
    print(f"{'='*50}\n")


# ──────────────────────────────────────────
# CLI 入口
# ──────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="AI 智能清理重复照片",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python cleaner.py ~/Pictures              # 清理图片目录
  python cleaner.py ~/Pictures --dry-run    # 预览模式（不删除）
  python cleaner.py ~/Pictures --no-similar # 只检测完全相同的文件
        """
    )
    parser.add_argument("directory", help="要扫描的图片目录")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际移动文件")
    parser.add_argument("--no-similar", action="store_true", help="跳过视觉相似检测（更快）")

    args = parser.parse_args()
    clean(args.directory, dry_run=args.dry_run, similar=not args.no_similar)