"""代码分析模块测试"""

import os
import shutil
import tempfile
import unittest

from nexusmind.core.config import Config
from nexusmind.modules.code import CodeModule, LANGUAGE_MAP, EXTENSION_MAP


class TestCodeModule(unittest.TestCase):
    """CodeModule类的测试用例。"""

    def setUp(self):
        """测试前准备。"""
        self.test_dir = tempfile.mkdtemp()
        self.config = Config(config_dir=os.path.join(self.test_dir, "config"))
        self.code = CodeModule(self.config)

    def tearDown(self):
        """测试后清理。"""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_detect_language_python(self):
        """测试检测Python语言。"""
        self.assertEqual(self.code.detect_language("test.py"), "Python")
        self.assertEqual(self.code.detect_language("test.pyw"), "Python")

    def test_detect_language_javascript(self):
        """测试检测JavaScript语言。"""
        self.assertEqual(self.code.detect_language("app.js"), "JavaScript")
        self.assertEqual(self.code.detect_language("app.jsx"), "JavaScript")

    def test_detect_language_unknown(self):
        """测试检测未知语言。"""
        self.assertEqual(self.code.detect_language("data.xyz"), "Unknown")
        self.assertEqual(self.code.detect_language("readme"), "Unknown")

    def test_analyze_file_python(self):
        """测试分析Python文件。"""
        filepath = os.path.join(self.test_dir, "sample.py")
        with open(filepath, "w") as f:
            f.write("# 这是一个示例文件\n")
            f.write("\n")
            f.write("def hello():\n")
            f.write('    """打招呼函数"""\n')
            f.write("    print('Hello, World!')\n")
            f.write("\n")
            f.write("# 主程序\n")
            f.write("if __name__ == '__main__':\n")
            f.write("    hello()\n")

        result = self.code.analyze_file(filepath)
        self.assertEqual(result["language"], "Python")
        self.assertEqual(result["lines"], 10)
        self.assertGreater(result["code_lines"], 0)
        self.assertGreater(result["comment_lines"], 0)
        self.assertGreater(result["complexity"], 0)
        self.assertIsNone(result["error"])

    def test_analyze_file_nonexistent(self):
        """测试分析不存在的文件。"""
        result = self.code.analyze_file("/nonexistent/file.py")
        self.assertIsNotNone(result.get("error"))

    def test_analyze_directory(self):
        """测试分析目录。"""
        project_dir = os.path.join(self.test_dir, "project")
        os.makedirs(project_dir)

        with open(os.path.join(project_dir, "main.py"), "w") as f:
            f.write("print('hello')\n")
        with open(os.path.join(project_dir, "utils.js"), "w") as f:
            f.write("console.log('hi');\n")

        result = self.code.analyze_directory(project_dir)
        self.assertEqual(result["total_files"], 2)
        self.assertGreater(result["total_lines"], 0)
        self.assertIn("Python", result["language_stats"])
        self.assertIn("JavaScript", result["language_stats"])

    def test_analyze_directory_nonexistent(self):
        """测试分析不存在的目录。"""
        result = self.code.analyze_directory("/nonexistent/dir")
        self.assertIsNotNone(result.get("error"))

    def test_analyze_directory_excludes(self):
        """测试分析目录时排除指定目录。"""
        project_dir = os.path.join(self.test_dir, "project2")
        os.makedirs(os.path.join(project_dir, "__pycache__"))
        os.makedirs(os.path.join(project_dir, "src"))

        with open(os.path.join(project_dir, "src", "app.py"), "w") as f:
            f.write("pass\n")
        with open(os.path.join(project_dir, "__pycache__", "cache.pyc"), "w") as f:
            f.write("binary\n")

        result = self.code.analyze_directory(project_dir)
        self.assertEqual(result["total_files"], 1)

    def test_generate_tree(self):
        """测试生成目录树。"""
        project_dir = os.path.join(self.test_dir, "tree_test")
        os.makedirs(os.path.join(project_dir, "src"))
        with open(os.path.join(project_dir, "README.md"), "w") as f:
            f.write("# Test\n")
        with open(os.path.join(project_dir, "src", "main.py"), "w") as f:
            f.write("pass\n")

        tree = self.code.generate_tree(project_dir)
        self.assertIn("tree_test/", tree)
        self.assertIn("README.md", tree)
        self.assertIn("src/", tree)
        self.assertIn("main.py", tree)

    def test_generate_tree_nonexistent(self):
        """测试生成不存在目录的树。"""
        tree = self.code.generate_tree("/nonexistent/dir")
        self.assertIn("不存在", tree)

    def test_complexity_estimation(self):
        """测试复杂度估算。"""
        code = """
def func1():
    if x:
        for i in range(10):
            if y:
                pass
    elif z:
        while True:
            try:
                pass
            except:
                pass
"""
        filepath = os.path.join(self.test_dir, "complex.py")
        with open(filepath, "w") as f:
            f.write(code)

        result = self.code.analyze_file(filepath)
        self.assertGreater(result["complexity"], 1)

    def test_format_report(self):
        """测试格式化报告。"""
        result = {
            "path": "/test",
            "total_files": 2,
            "total_lines": 100,
            "total_size_formatted": "1.5 KB",
            "language_stats": {"Python": {"files": 1, "lines": 50, "code_lines": 40, "comment_lines": 5, "blank_lines": 5}},
            "errors": [],
        }

        report = self.code.format_report(result)
        self.assertIn("代码分析报告", report)
        self.assertIn("Python", report)
        self.assertIn("100", report)

    def test_format_report_with_error(self):
        """测试格式化错误报告。"""
        result = {"error": "目录不存在: /test"}
        report = self.code.format_report(result)
        self.assertIn("错误", report)

    def test_language_map_completeness(self):
        """测试语言映射完整性。"""
        self.assertIn("Python", LANGUAGE_MAP)
        self.assertIn("JavaScript", LANGUAGE_MAP)
        self.assertIn("TypeScript", LANGUAGE_MAP)
        self.assertIn("Java", LANGUAGE_MAP)

    def test_extension_map_reverse(self):
        """测试扩展名反向映射。"""
        self.assertEqual(EXTENSION_MAP[".py"], "Python")
        self.assertEqual(EXTENSION_MAP[".js"], "JavaScript")
        self.assertEqual(EXTENSION_MAP[".ts"], "TypeScript")


if __name__ == "__main__":
    unittest.main()
