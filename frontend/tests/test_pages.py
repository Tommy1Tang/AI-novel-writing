"""
前端页面测试脚本

使用 Playwright 测试所有页面的加载和基本功能。
"""

from playwright.sync_api import sync_playwright
import os
import sys

# 设置输出编码为 UTF-8
sys.stdout.reconfigure(encoding='utf-8')

# 测试结果目录
SCREENSHOTS_DIR = "D:\\AI故事编写引擎\\frontend\\tests\\screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 要测试的页面
PAGES = [
    {"name": "story_list", "path": "/stories", "desc": "故事列表"},
    {"name": "settings", "path": "/settings", "desc": "系统设置"},
]

def test_pages():
    """测试所有页面"""
    results = []
    
    with sync_playwright() as p:
        # 使用 Edge 浏览器
        browser = p.chromium.launch(
            headless=True,
            channel="msedge"
        )
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        for page_info in PAGES:
            name = page_info["name"]
            path = page_info["path"]
            desc = page_info["desc"]
            
            print(f"\n测试: {desc} ({path})")
            
            try:
                # 访问页面
                url = f"http://localhost:5173{path}"
                page.goto(url)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1000)
                
                # 截图
                screenshot_path = os.path.join(SCREENSHOTS_DIR, f"{name}.png")
                page.screenshot(path=screenshot_path, full_page=True)
                
                # 检查是否有错误
                errors = []
                page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
                
                # 检查页面标题
                title = page.title()
                
                # 检查是否有内容
                content = page.content()
                has_content = len(content) > 1000
                
                results.append({
                    "name": name,
                    "desc": desc,
                    "status": "PASS" if has_content else "FAIL",
                    "title": title,
                    "screenshot": screenshot_path,
                })
                
                print(f"  ✓ 截图: {screenshot_path}")
                
            except Exception as e:
                results.append({
                    "name": name,
                    "desc": desc,
                    "status": "ERROR",
                    "error": str(e),
                })
                print(f"  ✗ 错误: {e}")
        
        browser.close()
    
    # 输出测试报告
    print("\n" + "=" * 50)
    print("测试报告")
    print("=" * 50)
    
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] != "PASS")
    
    for r in results:
        status = "✓" if r["status"] == "PASS" else "✗"
        print(f"{status} {r['desc']}: {r['status']}")
    
    print(f"\n总计: {passed} 通过, {failed} 失败")
    
    return results

if __name__ == "__main__":
    test_pages()
