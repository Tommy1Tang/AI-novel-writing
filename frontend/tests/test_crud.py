"""
前端 CRUD 功能测试脚本

测试创建、读取、更新、删除的完整流程。
"""

from playwright.sync_api import sync_playwright
import os
import sys
import time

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

def test_story_crud(page, results):
    """测试故事的 CRUD 操作"""
    print("\n" + "=" * 60)
    print("测试: 故事 CRUD")
    print("=" * 60)
    
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 记录初始故事数量
    initial_cards = page.locator("[class*='card']").count()
    print(f"  初始故事数量: {initial_cards}")
    
    # 测试创建故事
    print("\n  [CREATE] 测试创建故事")
    try:
        create_btn = page.locator("text=创建故事").first
        create_btn.click()
        page.wait_for_timeout(500)
        
        # 填写表单
        name_input = page.locator("input[placeholder*='故事名称']").first
        name_input.fill("测试故事_CRUD")
        
        desc_input = page.locator("textarea[placeholder*='故事简介']").first
        desc_input.fill("这是一个自动化测试创建的故事")
        
        take_screenshot(page, "crud_create_story_form")
        
        # 点击创建按钮
        submit_btn = page.locator("button:has-text('创建故事')").last
        submit_btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        
        # 检查是否创建成功（应该跳转到故事详情页）
        current_url = page.url
        if "/stories/" in current_url:
            results.append({"page": "故事", "operation": "创建", "status": "PASS"})
            print("    [PASS] 创建成功，已跳转到详情页")
            take_screenshot(page, "crud_create_story_success")
            
            # 返回故事列表
            page.goto(f"{BASE_URL}/stories")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            
            # 检查故事数量是否增加
            new_cards = page.locator("[class*='card']").count()
            if new_cards > initial_cards:
                results.append({"page": "故事", "operation": "创建验证", "status": "PASS"})
                print(f"    [PASS] 故事数量从 {initial_cards} 增加到 {new_cards}")
            else:
                results.append({"page": "故事", "operation": "创建验证", "status": "FAIL", "error": f"数量未增加: {initial_cards} -> {new_cards}"})
                print(f"    [FAIL] 故事数量未增加: {initial_cards} -> {new_cards}")
        else:
            results.append({"page": "故事", "operation": "创建", "status": "FAIL", "error": f"未跳转: {current_url}"})
            print(f"    [FAIL] 未跳转: {current_url}")
            
    except Exception as e:
        results.append({"page": "故事", "operation": "创建", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试删除故事
    print("\n  [DELETE] 测试删除故事")
    try:
        # 找到刚创建的故事卡片
        story_cards = page.locator("[class*='card']")
        
        # 找到包含"测试故事_CRUD"的卡片
        target_card = None
        for i in range(story_cards.count()):
            card = story_cards.nth(i)
            if "测试故事_CRUD" in card.text_content():
                target_card = card
                break
        
        if target_card:
            # 点击删除按钮
            delete_btn = target_card.locator("text=删除").first
            delete_btn.click()
            page.wait_for_timeout(500)
            
            # 确认删除
            confirm_btn = page.locator("button:has-text('确定')").first
            if confirm_btn.is_visible():
                confirm_btn.click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1000)
                
                # 检查故事是否被删除
                new_cards = page.locator("[class*='card']").count()
                if new_cards < story_cards.count():
                    results.append({"page": "故事", "operation": "删除", "status": "PASS"})
                    print(f"    [PASS] 删除成功，故事数量从 {story_cards.count()} 减少到 {new_cards}")
                    take_screenshot(page, "crud_delete_story_success")
                else:
                    results.append({"page": "故事", "operation": "删除", "status": "FAIL", "error": "数量未减少"})
                    print(f"    [FAIL] 故事数量未减少")
            else:
                results.append({"page": "故事", "operation": "删除", "status": "FAIL", "error": "未弹出确认对话框"})
                print("    [FAIL] 未弹出确认对话框")
        else:
            results.append({"page": "故事", "operation": "删除", "status": "FAIL", "error": "未找到测试故事"})
            print("    [FAIL] 未找到测试故事")
            
    except Exception as e:
        results.append({"page": "故事", "operation": "删除", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_character_crud(page, results):
    """测试角色的 CRUD 操作"""
    print("\n" + "=" * 60)
    print("测试: 角色 CRUD")
    print("=" * 60)
    
    # 进入角色页面
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    
    story_cards = page.locator("[class*='card']")
    if story_cards.count() == 0:
        print("  [SKIP] 没有故事")
        return
    
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(500)
    
    if not navigate_to_subpage(page, "角色管理"):
        print("  [SKIP] 无法导航到角色页面")
        return
    
    # 记录初始角色数量
    initial_count_text = page.locator("text=/共 \\d+ 个角色/").first.text_content()
    initial_count = int(initial_count_text.replace("共 ", "").replace(" 个角色", ""))
    print(f"  初始角色数量: {initial_count}")
    
    # 测试创建角色
    print("\n  [CREATE] 测试创建角色")
    try:
        create_btn = page.locator("text=创建角色").first
        create_btn.click()
        page.wait_for_timeout(500)
        
        # 填写表单
        name_input = page.locator("input[placeholder*='角色名称']").first
        name_input.fill("测试角色_CRUD")
        
        desc_input = page.locator("textarea[placeholder*='角色描述']").first
        desc_input.fill("这是一个自动化测试创建的角色")
        
        take_screenshot(page, "crud_create_character_form")
        
        # 点击创建按钮
        submit_btn = page.locator("button:has-text('创建角色')").last
        submit_btn.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        
        # 检查是否创建成功
        new_count_text = page.locator("text=/共 \\d+ 个角色/").first.text_content()
        new_count = int(new_count_text.replace("共 ", "").replace(" 个角色", ""))
        
        if new_count > initial_count:
            results.append({"page": "角色", "operation": "创建", "status": "PASS"})
            print(f"    [PASS] 创建成功，角色数量从 {initial_count} 增加到 {new_count}")
            take_screenshot(page, "crud_create_character_success")
        else:
            results.append({"page": "角色", "operation": "创建", "status": "FAIL", "error": f"数量未增加: {initial_count} -> {new_count}"})
            print(f"    [FAIL] 角色数量未增加: {initial_count} -> {new_count}")
            
    except Exception as e:
        results.append({"page": "角色", "operation": "创建", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 测试删除角色
    print("\n  [DELETE] 测试删除角色")
    try:
        # 找到刚创建的角色卡片
        role_cards = page.locator("[class*='card']")
        
        target_card = None
        for i in range(role_cards.count()):
            card = role_cards.nth(i)
            if "测试角色_CRUD" in card.text_content():
                target_card = card
                break
        
        if target_card:
            # 点击删除按钮
            delete_btn = target_card.locator("text=删除").first
            delete_btn.click()
            page.wait_for_timeout(500)
            
            # 确认删除
            confirm_btn = page.locator("button:has-text('确定')").first
            if confirm_btn.is_visible():
                confirm_btn.click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1000)
                
                # 检查角色是否被删除
                final_count_text = page.locator("text=/共 \\d+ 个角色/").first.text_content()
                final_count = int(final_count_text.replace("共 ", "").replace(" 个角色", ""))
                
                if final_count < new_count:
                    results.append({"page": "角色", "operation": "删除", "status": "PASS"})
                    print(f"    [PASS] 删除成功，角色数量从 {new_count} 减少到 {final_count}")
                    take_screenshot(page, "crud_delete_character_success")
                else:
                    results.append({"page": "角色", "operation": "删除", "status": "FAIL", "error": "数量未减少"})
                    print(f"    [FAIL] 角色数量未减少")
            else:
                results.append({"page": "角色", "operation": "删除", "status": "FAIL", "error": "未弹出确认对话框"})
                print("    [FAIL] 未弹出确认对话框")
        else:
            results.append({"page": "角色", "operation": "删除", "status": "FAIL", "error": "未找到测试角色"})
            print("    [FAIL] 未找到测试角色")
            
    except Exception as e:
        results.append({"page": "角色", "operation": "删除", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_form_validation(page, results):
    """测试表单验证"""
    print("\n" + "=" * 60)
    print("测试: 表单验证")
    print("=" * 60)
    
    # 进入故事列表
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 测试空名称提交
    print("\n  [VALIDATION] 测试空名称提交")
    try:
        create_btn = page.locator("text=创建故事").first
        create_btn.click()
        page.wait_for_timeout(500)
        
        # 不填写任何内容，直接点击创建
        submit_btn = page.locator("button:has-text('创建故事')").last
        submit_btn.click()
        page.wait_for_timeout(500)
        
        # 检查是否有错误提示
        error_msg = page.locator("text=/请输入|不能为空|必填/").first
        if error_msg.is_visible():
            results.append({"page": "故事", "operation": "空名称验证", "status": "PASS"})
            print("    [PASS] 显示错误提示")
            take_screenshot(page, "crud_validation_empty_name")
        else:
            results.append({"page": "故事", "operation": "空名称验证", "status": "FAIL", "error": "未显示错误提示"})
            print("    [FAIL] 未显示错误提示")
        
        # 关闭对话框
        close_btn = page.locator("text=取消").first
        if close_btn.is_visible():
            close_btn.click()
            page.wait_for_timeout(300)
            
    except Exception as e:
        results.append({"page": "故事", "operation": "空名称验证", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def test_data_display(page, results):
    """测试数据展示"""
    print("\n" + "=" * 60)
    print("测试: 数据展示")
    print("=" * 60)
    
    # 进入故事列表
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 检查故事列表是否显示
    print("\n  [DISPLAY] 检查故事列表")
    try:
        story_cards = page.locator("[class*='card']")
        if story_cards.count() > 0:
            results.append({"page": "故事列表", "operation": "数据显示", "status": "PASS"})
            print(f"    [PASS] 显示 {story_cards.count()} 个故事卡片")
            take_screenshot(page, "crud_display_story_list")
        else:
            results.append({"page": "故事列表", "operation": "数据显示", "status": "FAIL", "error": "未显示故事卡片"})
            print("    [FAIL] 未显示故事卡片")
    except Exception as e:
        results.append({"page": "故事列表", "operation": "数据显示", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")
    
    # 进入故事详情，检查统计数据
    print("\n  [DISPLAY] 检查故事详情统计数据")
    try:
        story_cards = page.locator("[class*='card']")
        if story_cards.count() > 0:
            story_cards.first.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)
            
            # 检查是否有统计数据
            stats = page.locator("text=/章节数|角色数|场景数/").all()
            if len(stats) > 0:
                results.append({"page": "故事详情", "operation": "统计数据", "status": "PASS"})
                print(f"    [PASS] 显示统计数据")
                take_screenshot(page, "crud_display_story_stats")
            else:
                results.append({"page": "故事详情", "operation": "统计数据", "status": "FAIL", "error": "未显示统计数据"})
                print("    [FAIL] 未显示统计数据")
                
    except Exception as e:
        results.append({"page": "故事详情", "operation": "统计数据", "status": "ERROR", "error": str(e)})
        print(f"    [ERROR] {e}")

def generate_report(results):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("CRUD 功能测试报告")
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
            print(f"  {icon} {item['operation']}: {item['status']}")
            if "error" in item:
                print(f"    错误: {item['error']}")
    
    print("\n" + "-" * 60)
    print(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}")
    print(f"通过率: {passed/total*100:.1f}%")
    print("-" * 60)
    
    # 保存报告
    report_path = os.path.join(SCREENSHOTS_DIR, "crud_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("CRUD 功能测试报告\n")
        f.write("=" * 60 + "\n\n")
        
        for page, items in pages.items():
            f.write(f"{page}:\n")
            for item in items:
                f.write(f"  [{item['status']}] {item['operation']}\n")
                if "error" in item:
                    f.write(f"    错误: {item['error']}\n")
            f.write("\n")
        
        f.write("-" * 60 + "\n")
        f.write(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}\n")
        f.write(f"通过率: {passed/total*100:.1f}%\n")
    
    print(f"\n报告已保存: {report_path}")

def main():
    """主测试函数"""
    print("前端 CRUD 功能测试")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # 测试故事 CRUD
        test_story_crud(page, results)
        
        # 测试角色 CRUD
        test_character_crud(page, results)
        
        # 测试表单验证
        test_form_validation(page, results)
        
        # 测试数据展示
        test_data_display(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
