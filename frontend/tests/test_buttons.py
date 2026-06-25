"""
前端按钮功能测试脚本

测试每个页面上的主要按钮是否能正常工作。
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
                take_screenshot(page, "btn_create_story_modal")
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
                take_screenshot(page, "btn_settings_navigate")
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
                
                take_screenshot(page, f"btn_tab_{tab_name}")
                results.append({"page": "故事详情", "button": tab_name, "status": "PASS"})
                print(f"    [PASS] 标签页可点击")
            else:
                results.append({"page": "故事详情", "button": tab_name, "status": "FAIL", "error": "按钮不可见"})
                print(f"    [FAIL] 按钮不可见")
        except Exception as e:
            results.append({"page": "故事详情", "button": tab_name, "status": "ERROR", "error": str(e)})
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

def test_character_list_buttons(page, results):
    """测试角色列表页面的按钮"""
    print("\n" + "=" * 60)
    print("测试: 角色列表页面")
    print("=" * 60)
    
    # 进入角色列表页
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    
    # 点击角色管理标签
    page.locator("text=角色管理").first.click()
    page.wait_for_timeout(500)
    
    # 测试"创建角色"按钮
    print("\n  测试: 创建角色按钮")
    try:
        create_btn = page.locator("text=创建角色").first
        if create_btn.is_visible():
            create_btn.click()
            page.wait_for_timeout(500)
            
            modal = page.locator("[class*='modal']")
            if modal.count() > 0:
                take_screenshot(page, "btn_create_character_modal")
                results.append({"page": "角色列表", "button": "创建角色", "status": "PASS"})
                print("    [PASS] 弹出创建对话框")
                
                # 关闭对话框
                close_btn = page.locator("text=取消").first
                if close_btn.is_visible():
                    close_btn.click()
                    page.wait_for_timeout(300)
            else:
                results.append({"page": "角色列表", "button": "创建角色", "status": "FAIL", "error": "未弹出对话框"})
                print("    [FAIL] 未弹出对话框")
        else:
            results.append({"page": "角色列表", "button": "创建角色", "status": "FAIL", "error": "按钮不可见"})
            print("    [FAIL] 按钮不可见")
    except Exception as e:
        results.append({"page": "角色列表", "button": "创建角色", "status": "ERROR", "error": str(e)})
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
                
                take_screenshot(page, f"btn_settings_{tab_name}")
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
    print("按钮功能测试报告")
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
    report_path = os.path.join(SCREENSHOTS_DIR, "buttons_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("按钮功能测试报告\n")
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
    print("前端按钮功能测试")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # 测试故事列表页面
        test_story_list_buttons(page, results)
        
        # 测试故事详情页面
        test_story_detail_buttons(page, results)
        
        # 测试角色列表页面
        test_character_list_buttons(page, results)
        
        # 测试设置页面
        test_settings_buttons(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
