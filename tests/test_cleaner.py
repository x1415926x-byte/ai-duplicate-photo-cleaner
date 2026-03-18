"""
单元测试 - AI Duplicate Photo Cleaner
"""
import os
import hashlib
import tempfile
import unittest
from pathlib import Path


class TestMD5Hash(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_file(self, name: str, content: bytes) -> str:
        path = os.path.join(self.tmpdir, name)
        with open(path, "wb") as f:
            f.write(content)
        return path

    def test_md5_same_content(self):
        """相同内容的文件应有相同 MD5"""
        from cleaner import md5_hash
        f1 = self._write_file("a.jpg", b"fake_image_data")
        f2 = self._write_file("b.jpg", b"fake_image_data")
        self.assertEqual(md5_hash(f1), md5_hash(f2))

    def test_md5_different_content(self):
        """不同内容的文件应有不同 MD5"""
        from cleaner import md5_hash
        f1 = self._write_file("a.jpg", b"image_data_1")
        f2 = self._write_file("b.jpg", b"image_data_2")
        self.assertNotEqual(md5_hash(f1), md5_hash(f2))

    def test_find_images_recursive(self):
        """应递归找到所有支持格式的图片"""
        from cleaner import find_images
        subdir = os.path.join(self.tmpdir, "sub")
        os.makedirs(subdir)
        self._write_file("photo.jpg", b"x")
        self._write_file("photo.png", b"x")
        self._write_file("doc.txt", b"x")          # 不应被找到
        open(os.path.join(subdir, "nested.jpeg"), "wb").close()

        images = find_images(self.tmpdir)
        names = [os.path.basename(p) for p in images]
        self.assertIn("photo.jpg", names)
        self.assertIn("photo.png", names)
        self.assertIn("nested.jpeg", names)
        self.assertNotIn("doc.txt", names)

    def test_group_exact_duplicates(self):
        """应正确分组完全相同的文件"""
        from cleaner import group_exact_duplicates
        f1 = self._write_file("orig.jpg", b"same_data")
        f2 = self._write_file("copy.jpg", b"same_data")
        f3 = self._write_file("diff.jpg", b"different_data")

        groups = group_exact_duplicates([f1, f2, f3])
        self.assertEqual(len(groups), 1)
        group = list(groups.values())[0]
        self.assertEqual(len(group), 2)

    def test_pick_best_keeps_largest(self):
        """保留策略应选择文件最大的"""
        from cleaner import pick_best
        f1 = self._write_file("small.jpg", b"x" * 100)
        f2 = self._write_file("large.jpg", b"x" * 1000)
        keep, remove = pick_best([f1, f2])
        self.assertEqual(keep, f2)
        self.assertEqual(remove, [f1])

    def test_move_to_trash_dry_run(self):
        """dry_run 模式不应实际移动文件"""
        from cleaner import move_to_trash
        f1 = self._write_file("dup.jpg", b"data")
        move_to_trash([f1], self.tmpdir, dry_run=True)
        self.assertTrue(os.path.exists(f1))  # 文件仍存在


if __name__ == "__main__":
    unittest.main(verbosity=2)