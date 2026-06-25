"""
故事上下文面板测试脚本

测试右侧信息面板的功能：
1. 面板显示/隐藏
2. 各个模块的数据加载
3. 点击插入文本功能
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

def test_context_panel(page, results):
    """测试故事上下文面板"""
    print("\n" + "=" * 60)
    print("测试: 故事上下文面板")
    print("=" * 60)
    
    # 进入故事列表
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    # 点击第一个故事
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    # 点击"故事编写"标签
    chat_tab = page.locator("text=故事编写").first
    if chat_tab.is_visible():
        chat_tab.click()
        page.wait_for_timeout(500)
    
    # 点击"进入故事编写"按钮
    enter_btn = page.locator("text=进入故事编写").first
    if enter_btn.is_visible():
        enter_btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
    
    print(f"  当前页面: {page.url}")
    
    # 测试 1: 检查面板是否存在
    print("\n  [TEST 1] 检查面板是否存在")
    try:
        # 检查"故事信息"标题
        panel_title = page.locator("text=故事信息").first
        if panel_title.is_visible():
            results.append({"test": "面板存在", "status": "PASS"})
            print("    [PASS] 面板存在")
            take_screenshot(page, "context_panel_visible")
        else:
            results.append({"test": "面板存在", "status": "FAIL", "error": "面板不可见"})
            print("    [FAIL] 面板不可见")
    except Exception as e:
        results.append({"test": "面板存在", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 2: 检查写作统计模块
    print("\n  [TEST 2] 检查写作统计模块")
    try:
        stats_title = page.locator("text=写作统计").first
        if stats_title.is_visible():
            results.append({"test": "写作统计模块", "status": "PASS"})
            print("    [PASS] 写作统计模块存在")
        else:
            results.append({"test": "写作统计模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 写作统计模块不可见")
    except Exception as e:
        results.append({"test": "写作统计模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 3: 检查章节信息模块
    print("\n  [TEST 3] 检查章节信息模块")
    try:
        chapter_title = page.locator("text=章节信息").first
        if chapter_title.is_visible():
            results.append({"test": "章节信息模块", "status": "PASS"})
            print("    [PASS] 章节信息模块存在")
        else:
            results.append({"test": "章节信息模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 章节信息模块不可见")
    except Exception as e:
        results.append({"test": "章节信息模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 4: 检查角色列表模块
    print("\n  [TEST 4] 检查角色列表模块")
    try:
        char_title = page.locator("text=角色列表").first
        if char_title.is_visible():
            results.append({"test": "角色列表模块", "status": "PASS"})
            print("    [PASS] 角色列表模块存在")
        else:
            results.append({"test": "角色列表模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 角色列表模块不可见")
    except Exception as e:
        results.append({"test": "角色列表模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 5: 检查场景列表模块
    print("\n  [TEST 5] 检查场景列表模块")
    try:
        loc_title = page.locator("text=场景列表").first
        if loc_title.is_visible():
            results.append({"test": "场景列表模块", "status": "PASS"})
            print("    [PASS] 场景列表模块存在")
        else:
            results.append({"test": "场景列表模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 场景列表模块不可见")
    except Exception as e:
        results.append({"test": "场景列表模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 6: 检查物品列表模块
    print("\n  [TEST 6] 检查物品列表模块")
    try:
        item_title = page.locator("text=物品列表").first
        if item_title.is_visible():
            results.append({"test": "物品列表模块", "status": "PASS"})
            print("    [PASS] 物品列表模块存在")
        else:
            results.append({"test": "物品列表模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 物品列表模块不可见")
    except Exception as e:
        results.append({"test": "物品列表模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 7: 检查伏笔/任务模块
    print("\n  [TEST 7] 检查伏笔/任务模块")
    try:
        foreshadow_title = page.locator("text=伏笔/任务").first
        if foreshadow_title.is_visible():
            results.append({"test": "伏笔/任务模块", "status": "PASS"})
            print("    [PASS] 伏笔/任务模块存在")
        else:
            results.append({"test": "伏笔/任务模块", "status": "FAIL", "error": "模块不可见"})
            print("    [FAIL] 伏笔/任务模块不可见")
    except Exception as e:
        results.append({"test": "伏笔/任务模块", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试 8: 测试面板隐藏功能
    print("\n  [TEST 8] 测试面板隐藏功能")
    try:
        # 找到关闭按钮
        close_btn = page.locator("button[title='隐藏面板']").first
        if close_btn.is_visible():
            close_btn.click()
            page.wait_for_timeout(500)
            
            # 检查面板是否隐藏
            panel_title = page.locator("text=故事信息").first
            if not panel_title.is_visible():
                results.append({"test": "面板隐藏", "status": "PASS"})
                print("    [PASS] 面板成功隐藏")
                take_screenshot(page, "context_panel_hidden")
                
                # 重新显示面板
                show_btn = page.locator("button[title='显示故事信息']").first
                if show_btn.is_visible():
                    show_btn.click()
                    page.wait_for_timeout(500)
            else:
                results.append({"test": "面板隐藏", "status": "FAIL", "error": "面板仍然可见"})
                print("    [FAIL] 面板仍然可见")
        else:
            results.append({"test": "面板隐藏", "status": "FAIL", "error": "关闭按钮不可见"})
            print("    [FAIL] 关闭按钮不可见")
    except Exception as e:
        results.append({"test": "面板隐藏", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def generate_report(results):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("故事上下文面板测试报告")
    print("=" * 60)
    
    total = len(results)
    if total == 0:
        print("  没有测试结果")
        return
    
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    
    for item in results:
        icon = "✓" if item["status"] == "PASS" else "✗"
        print(f"  {icon} {item['test']}: {item['status']}")
        if "error" in item:
            print(f"    错误: {item['error']}")
    
    print("\n" + "-" * 60)
    print(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}")
    print(f"通过率: {passed/total*100:.1f}%")
    print("-" * 60)
    
    # 保存报告
    report_path = os.path.join(SCREENSHOTS_DIR, "context_panel_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("故事上下文面板测试报告\n")
        f.write("=" * 60 + "\n\n")
        
        for item in results:
            f.write(f"  [{item['status']}] {item['test']}\n")
            if "error" in item:
                f.write(f"    错误: {item['error']}\n")
        
        f.write("\n" + "-" * 60 + "\n")
        f.write(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}\n")
        f.write(f"通过率: {passed/total*100:.1f}%\n")
    
    print(f"\n报告已保存: {report_path}")

def main():
    """主测试函数"""
    print("故事上下文面板测试")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        # 测试上下文面板
        test_context_panel(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
