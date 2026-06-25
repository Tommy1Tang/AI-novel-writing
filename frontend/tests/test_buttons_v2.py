"""
前端按钮功能测试脚本 v2

测试每个页面上的主要按钮是否能正常工作。
修复：正确处理故事详情页的标签页 -> 进入按钮 -> 子页面的导航流程。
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
    """从故事详情页导航到子页面
    
    流程：点击标签页 -> 点击"进入xxx"按钮 -> 等待导航完成
    """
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

def test_story_list_buttons(page, results):
    """测试故事列表页面的按钮"""
    print("\n" + "=" * 60)
    print("测试: 故事列表页面")
    print("=" * 60)
    
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 测试"创建故事"按钮
    print("\n  测试: 创建故事按钮")
    try:
        create_btn = page.locator("text=创建故事").first
        if create_btn.is_visible():
            create_btn.click()
            page.wait_for_timeout(500)
            
            # 检查是否弹出对话框
            modal = page.locator("[class*='modal']")
            if modal.count() > 0:
                take_screenshot(page, "btn_v2_create_story_modal")
                results.append({"page": "故事列表", "button": "创建故事", "status": "PASS"})
                print("    [PASS] 弹出创建对话框")
                
                # 关闭对话框
                close_btn = page.locator("text=取消").first
                if close_btn.is_visible():
                    close_btn.click()
                    page.wait_for_timeout(300)
            else:
                results.append({"page": "故事列表", "button": "创建故事", "status": "FAIL", "error": "未弹出对话框"})
                print("    [FAIL] 未弹出对话框")
        else:
            results.append({"page": "故事列表", "button": "创建故事", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "故事列表", "button": "创建故事", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试"系统设置"按钮
    print("\n  测试: 系统设置按钮")
    try:
        settings_btn = page.locator("text=系统设置").first
        if settings_btn.is_visible():
            settings_btn.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            
            current_url = page.url
            if "/settings" in current_url:
                take_screenshot(page, "btn_v2_settings_navigate")
                results.append({"page": "故事列表", "button": "系统设置", "status": "PASS"})
                print("    [PASS] 成功导航到设置页面")
                
                # 返回
                page.go_back()
                page.wait_for_load_state("networkidle")
            else:
                results.append({"page": "故事列表", "button": "系统设置", "status": "FAIL", "error": f"URL错误: {current_url}"})
                print(f"    [FAIL] URL错误: {current_url}")
        else:
            results.append({"page": "故事列表", "button": "系统设置", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "故事列表", "button": "系统设置", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_story_detail_buttons(page, results):
    """测试故事详情页面的按钮"""
    print("\n" + "=" * 60)
    print("测试: 故事详情页面")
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
    page.wait_for_timeout(1000)
    
    # 测试各个标签页按钮
    tabs = ["故事编写", "角色管理", "场景管理", "物品管理", "伏笔管理", "事件管理", "任务管理", "特征管理"]
    
    for tab_name in tabs:
        print(f"\n  测试: {tab_name}标签页")
        try:
            tab_btn = page.locator(f"text={tab_name}").first
            if tab_btn.is_visible():
                tab_btn.click()
                page.wait_for_timeout(500)
                
                # 检查是否显示了"进入xxx"按钮
                enter_btn = page.locator(f"text=进入{tab_name}").first
                if enter_btn.is_visible():
                    take_screenshot(page, f"btn_v2_tab_{tab_name}")
                    results.append({"page": "故事详情", "button": f"{tab_name}标签", "status": "PASS"})
                    print(f"    [PASS] 标签页可点击，显示进入按钮")
                else:
                    results.append({"page": "故事详情", "button": f"{tab_name}标签", "status": "FAIL", "error": "未显示进入按钮"})
                    print(f"    [FAIL] 未显示进入按钮")
            else:
                results.append({"page": "故事详情", "button": f"{tab_name}标签", "status": "FAIL", "error": "按钮不可见"})
                print(f"    [FAIL] 按钮不可见")
        except Exception as e:
            results.append({"page": "故事详情", "button": f"{tab_name}标签", "status": "ERROR", "error": str(e)})
            print(f"    [ERROR] {e}")
    
    # 测试"返回"按钮
    print("\n  测试: 返回按钮")
    try:
        back_btn = page.locator("text=返回").first
        if back_btn.is_visible():
            back_btn.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            
            current_url = page.url
            if "/stories" in current_url and "/stories/" not in current_url:
                results.append({"page": "故事详情", "button": "返回", "status": "PASS"})
                print("    [PASS] 成功返回故事列表")
            else:
                results.append({"page": "故事详情", "button": "返回", "status": "FAIL", "error": f"URL错误: {current_url}"})
                print(f"    [FAIL] URL错误: {current_url}")
        else:
            results.append({"page": "故事详情", "button": "返回", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "故事详情", "button": "返回", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_subpage_buttons(page, results, subpage_name, subpage_tab):
    """测试子页面的按钮"""
    print("\n" + "=" * 60)
    print(f"测试: {subpage_name}页面")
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
    
    # 导航到子页面
    if not navigate_to_subpage(page, subpage_tab):
        print(f"  [SKIP] 无法导航到{subpage_name}")
        return
    
    print(f"  当前页面: {page.url}")
    
    # 测试"创建xxx"按钮
    create_btn_text = f"创建{subpage_name.replace('管理', '').replace('列表', '')}"
    print(f"\n  测试: {create_btn_text}按钮")
    try:
        create_btn = page.locator(f"text={create_btn_text}").first
        if create_btn.is_visible():
            create_btn.click()
            page.wait_for_timeout(500)
            
            modal = page.locator("[class*='modal']")
            if modal.count() > 0:
                take_screenshot(page, f"btn_v2_create_{subpage_name}")
                results.append({"page": subpage_name, "button": create_btn_text, "status": "PASS"})
                print(f"    [PASS] 弹出创建对话框")
                
                # 关闭对话框
                close_btn = page.locator("text=取消").first
                if close_btn.is_visible():
                    close_btn.click()
                    page.wait_for_timeout(300)
            else:
                results.append({"page": subpage_name, "button": create_btn_text, "status": "FAIL", "error": "未弹出对话框"})
                print(f"    [FAIL] 未弹出对话框")
        else:
            results.append({"page": subpage_name, "button": create_btn_text, "status": "FAIL", "error": "按钮不可见"})
            print(f"    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": subpage_name, "button": create_btn_text, "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试"返回"按钮
    print("\n  测试: 返回按钮")
    try:
        back_btn = page.locator("text=返回").first
        if back_btn.is_visible():
            back_btn.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            
            current_url = page.url
            if "/stories/" in current_url:
                results.append({"page": subpage_name, "button": "返回", "status": "PASS"})
                print("    [PASS] 成功返回故事详情")
            else:
                results.append({"page": subpage_name, "button": "返回", "status": "FAIL", "error": f"URL错误: {current_url}"})
                print(f"    [FAIL] URL错误: {current_url}")
        else:
            results.append({"page": subpage_name, "button": "返回", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": subpage_name, "button": "返回", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_settings_buttons(page, results):
    """测试设置页面的按钮"""
    print("\n" + "=" * 60)
    print("测试: 设置页面")
    print("=" * 60)
    
    page.goto(f"{BASE_URL}/settings")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 测试标签页切换
    tabs = ["API 配置", "Prompt 配置", "生成参数"]
    
    for tab_name in tabs:
        print(f"\n  测试: {tab_name}标签页")
        try:
            tab_btn = page.locator(f"text={tab_name}").first
            if tab_btn.is_visible():
                tab_btn.click()
                page.wait_for_timeout(500)
                
                take_screenshot(page, f"btn_v2_settings_{tab_name}")
                results.append({"page": "设置", "button": tab_name, "status": "PASS"})
                print(f"    [PASS] 标签页可点击")
            else:
                results.append({"page": "设置", "button": tab_name, "status": "FAIL", "error": "按钮不可见"})
                print(f"    [FAIL] 按钮不可见")
        except Exception as e:
            results.append({"page": "设置", "button": tab_name, "status": "ERROR", "error": str(e)})
            print(f"    [ERROR] {e}")
    
    # 测试"保存配置"按钮
    print("\n  测试: 保存配置按钮")
    try:
        save_btn = page.locator("text=保存配置").first
        if save_btn.is_visible():
            results.append({"page": "设置", "button": "保存配置", "status": "PASS"})
            print("    [PASS] 按钮可见")
        else:
            results.append({"page": "设置", "button": "保存配置", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "设置", "button": "保存配置", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试"测试连接"按钮
    print("\n  测试: 测试连接按钮")
    try:
        test_btn = page.locator("text=测试连接").first
        if test_btn.is_visible():
            results.append({"page": "设置", "button": "测试连接", "status": "PASS"})
            print("    [PASS] 按钮可见")
        else:
            results.append({"page": "设置", "button": "测试连接", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "设置", "button": "测试连接", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试"返回"按钮
    print("\n  测试: 返回按钮")
    try:
        back_btn = page.locator("text=返回").first
        if back_btn.is_visible():
            back_btn.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            
            current_url = page.url
            if "/stories" in current_url:
                results.append({"page": "设置", "button": "返回", "status": "PASS"})
                print("    [PASS] 成功返回")
            else:
                results.append({"page": "设置", "button": "返回", "status": "FAIL", "error": f"URL错误: {current_url}"})
                print(f"    [FAIL] URL错误: {current_url}")
        else:
            results.append({"page": "设置", "button": "返回", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "设置", "button": "返回", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def generate_report(results):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("按钮功能测试报告 v2")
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
            print(f"  {icon} {item['button']}: {item['status']}")
            if "error" in item:
                print(f"    错误: {item['error']}")
    
    print("\n" + "-" * 60)
    print(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}")
    print(f"通过率: {passed/total*100:.1f}%")
    print("-" * 60)
    
    # 保存报告
    report_path = os.path.join(SCREENSHOTS_DIR, "buttons_report_v2.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("按钮功能测试报告 v2\n")
        f.write("=" * 60 + "\n\n")
        
        for page, items in pages.items():
            f.write(f"{page}:\n")
            for item in items:
                f.write(f"  [{item['status']}] {item['button']}\n")
                if "error" in item:
                    f.write(f"    错误: {item['error']}\n")
            f.write("\n")
        
        f.write("-" * 60 + "\n")
        f.write(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}\n")
        f.write(f"通过率: {passed/total*100:.1f}%\n")
    
    print(f"\n报告已保存: {report_path}")

def main():
    """主测试函数"""
    print("前端按钮功能测试 v2")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # 测试故事列表页面
        test_story_list_buttons(page, results)
        
        # 测试故事详情页面
        test_story_detail_buttons(page, results)
        
        # 测试子页面
        subpages = [
            ("角色", "角色管理"),
            ("场景", "场景管理"),
            ("物品", "物品管理"),
            ("伏笔", "伏笔管理"),
            ("事件", "事件管理"),
            ("任务", "任务管理"),
        ]
        
        for subpage_name, subpage_tab in subpages:
            test_subpage_buttons(page, results, subpage_name, subpage_tab)
        
        # 测试设置页面
        test_settings_buttons(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
