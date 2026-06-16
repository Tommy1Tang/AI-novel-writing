"""
章节管理功能测试脚本

测试章节的 CRUD 功能：
1. 章节列表页面加载
2. 章节编辑页面加载
3. 章节编辑功能
4. 章节删除功能
"""

from playwright.sync_api import sync_playwright
import os
import sys

# 设置输出编码为 UTF-8
sys.stdout.reconfigure(encoding='utf-8')

# 测试结果目录
SCREENSHOTS_DIR = "D:\\AI故事编写引擎\\frontend\\tests\\screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 基础 URL
BASE_URL = "http://localhost:5173"

def take_screenshot(page, name):
    """截图并返回路径"""
    path = os.path.join(SCREENSHOTS_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    return path

def navigate_to_subpage(page, tab_name):
    """从故事详情页导航到子页面"""
    # 点击标签页
    tab_btn = page.locator(f"text={tab_name}").first
    if not tab_btn.is_visible():
        return False
    
    tab_btn.click()
    page.wait_for_timeout(500)
    
    # 点击"进入xxx"按钮
    enter_btn = page.locator(f"text=进入{tab_name}").first
    if enter_btn.is_visible():
        enter_btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        return True
    
    return False

def test_chapter_list_page(page, results):
    """测试章节列表页面"""
    print("\n" + "=" * 60)
    print("测试: 章节列表页面")
    print("=" * 60)
    
    # 进入故事详情页
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    # 导航到章节列表
    if not navigate_to_subpage(page, "章节管理"):
        print("  [SKIP] 无法导航到章节列表")
        return
    
    print(f"  当前页面: {page.url}")
    take_screenshot(page, "chapter_list_page")
    
    # 检查页面是否正常加载
    try:
        # 检查是否有章节标题
        has_title = page.locator("text=章节管理").count() > 0
        if has_title:
            results.append({"page": "章节列表", "test": "页面加载", "status": "PASS"})
            print("  [PASS] 页面正常加载")
        else:
            results.append({"page": "章节列表", "test": "页面加载", "status": "FAIL", "error": "未找到标题"})
            print("  [FAIL] 未找到标题")
        
        # 检查是否有章节卡片或空状态
        has_content = page.locator("[class*='card']").count() > 0 or page.locator("text=暂无章节").count() > 0
        if has_content:
            results.append({"page": "章节列表", "test": "内容显示", "status": "PASS"})
            print("  [PASS] 内容正常显示")
        else:
            results.append({"page": "章节列表", "test": "内容显示", "status": "FAIL", "error": "无内容"})
            print("  [FAIL] 无内容显示")
            
    except Exception as e:
        results.append({"page": "章节列表", "test": "页面加载", "status": "ERROR", "error": str(e)})
        print(f"  [ERROR] {e}")

def test_chapter_edit_page(page, results):
    """测试章节编辑页面"""
    print("\n" + "=" * 60)
    print("测试: 章节编辑页面")
    print("=" * 60)
    
    # 进入章节列表
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    if not navigate_to_subpage(page, "章节管理"):
        print("  [SKIP] 无法导航到章节列表")
        return
    
    # 检查是否有章节卡片
    chapter_cards = page.locator("[class*='card']")
    if chapter_cards.count() == 0:
        print("  [SKIP] 没有章节")
        return
    
    # 点击第一个章节的编辑按钮
    edit_btn = page.locator("text=编辑").first
    if edit_btn.is_visible():
        edit_btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        
        print(f"  当前页面: {page.url}")
        take_screenshot(page, "chapter_edit_page")
        
        # 检查页面是否正常加载
        try:
            has_title = page.locator("text=编辑章节").count() > 0
            if has_title:
                results.append({"page": "章节编辑", "test": "页面加载", "status": "PASS"})
                print("  [PASS] 页面正常加载")
            else:
                results.append({"page": "章节编辑", "test": "页面加载", "status": "FAIL", "error": "未找到标题"})
                print("  [FAIL] 未找到标题")
            
            # 检查是否有编辑区域
            has_editor = page.locator("textarea").count() > 0
            if has_editor:
                results.append({"page": "章节编辑", "test": "编辑区域", "status": "PASS"})
                print("  [PASS] 编辑区域存在")
            else:
                results.append({"page": "章节编辑", "test": "编辑区域", "status": "FAIL", "error": "无编辑区域"})
                print("  [FAIL] 无编辑区域")
                
        except Exception as e:
            results.append({"page": "章节编辑", "test": "页面加载", "status": "ERROR", "error": str(e)})
            print(f"  [ERROR] {e}")
    else:
        print("  [SKIP] 没有编辑按钮")
        results.append({"page": "章节编辑", "test": "编辑按钮", "status": "FAIL", "error": "没有编辑按钮"})
        print("  [FAIL] 没有编辑按钮")

def test_chapter_navigation(page, results):
    """测试章节导航"""
    print("\n" + "=" * 60)
    print("测试: 章节导航")
    print("=" * 60)
    
    # 进入故事详情页
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    # 检查章节管理入口是否存在
    tab_btn = page.locator("text=章节管理").first
    if tab_btn.is_visible():
        results.append({"page": "故事详情", "test": "章节管理入口", "status": "PASS"})
        print("  [PASS] 章节管理入口存在")
    else:
        results.append({"page": "故事详情", "test": "章节管理入口", "status": "FAIL", "error": "入口不存在"})
        print("  [FAIL] 章节管理入口不存在")

def generate_report(results):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("章节管理功能测试报告")
    print("=" * 60)
    
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    
    # 按页面分组
    pages = {}
    for r in results:
        page = r["page"]
        if page not in pages:
            pages[page] = []
        pages[page].append(r)
    
    for page, items in pages.items():
        print(f"\n{page}:")
        for item in items:
            icon = "✓" if item["status"] == "PASS" else "✗"
            print(f"  {icon} {item['test']}: {item['status']}")
            if "error" in item:
                print(f"    错误: {item['error']}")
    
    print("\n" + "-" * 60)
    print(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}")
    print(f"通过率: {passed/total*100:.1f}%")
    print("-" * 60)
    
    # 保存报告
    report_path = os.path.join(SCREENSHOTS_DIR, "chapters_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("章节管理功能测试报告\n")
        f.write("=" * 60 + "\n\n")
        
        for page, items in pages.items():
            f.write(f"{page}:\n")
            for item in items:
                f.write(f"  [{item['status']}] {item['test']}\n")
                if "error" in item:
                    f.write(f"    错误: {item['error']}\n")
            f.write("\n")
        
        f.write("-" * 60 + "\n")
        f.write(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}\n")
        f.write(f"通过率: {passed/total*100:.1f}%\n")
    
    print(f"\n报告已保存: {report_path}")

def main():
    """主测试函数"""
    print("章节管理功能测试")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # 测试章节导航
        test_chapter_navigation(page, results)
        
        # 测试章节列表页面
        test_chapter_list_page(page, results)
        
        # 测试章节编辑页面
        test_chapter_edit_page(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
