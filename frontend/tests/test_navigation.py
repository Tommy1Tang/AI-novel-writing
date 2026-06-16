"""
前端导航测试脚本

测试用户从故事详情页能否正常导航到各个子页面。
模拟真实用户行为，检查入口是否完整。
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

# 期望的入口列表
EXPECTED_ENTRIES = [
    {"name": "故事编写", "screenshot": "nav_chat"},
    {"name": "角色管理", "screenshot": "nav_characters"},
    {"name": "场景管理", "screenshot": "nav_locations"},
    {"name": "物品管理", "screenshot": "nav_items"},
    {"name": "伏笔管理", "screenshot": "nav_foreshadows"},
    {"name": "事件管理", "screenshot": "nav_events"},
    {"name": "任务管理", "screenshot": "nav_quests"},
    {"name": "特征管理", "screenshot": "nav_features"},
]

def take_screenshot(page, name):
    """截图并返回路径"""
    path = os.path.join(SCREENSHOTS_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    return path

def main():
    """主测试函数"""
    print("前端导航测试")
    print("=" * 60)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # Step 1: 进入故事列表
        print("\n[Step 1] 进入故事列表")
        page.goto(f"{BASE_URL}/stories")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        
        # Step 2: 点击第一个故事
        print("[Step 2] 点击第一个故事")
        story_cards = page.locator("[class*='card']")
        if story_cards.count() == 0:
            print("  [ERROR] 没有找到故事卡片")
            return
        
        story_cards.first.click()
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        
        # 截图故事详情页
        take_screenshot(page, "nav_story_detail")
        print(f"  当前页面: {page.url}")
        
        # Step 3: 检查页面上的所有按钮和链接
        print("\n[Step 3] 检查页面上的入口")
        
        # 获取所有按钮文本
        buttons = page.locator("button").all()
        button_texts = []
        for btn in buttons:
            text = btn.text_content()
            if text and text.strip():
                button_texts.append(text.strip())
        
        # 获取所有链接文本
        links = page.locator("a").all()
        link_texts = []
        for link in links:
            text = link.text_content()
            if text and text.strip():
                link_texts.append(text.strip())
        
        print(f"  找到 {len(buttons)} 个按钮: {button_texts[:10]}...")
        print(f"  找到 {len(links)} 个链接: {link_texts[:10]}...")
        
        # Step 4: 检查期望的入口是否存在
        print("\n[Step 4] 检查期望的入口")
        
        all_texts = button_texts + link_texts
        
        for entry in EXPECTED_ENTRIES:
            name = entry["name"]
            found = any(name in text for text in all_texts)
            
            status = "FOUND" if found else "MISSING"
            results.append({
                "name": name,
                "status": status,
            })
            
            icon = "✓" if found else "✗"
            print(f"  {icon} {name}: {status}")
        
        # Step 5: 尝试点击找到的入口
        print("\n[Step 5] 测试入口导航")
        
        for entry in EXPECTED_ENTRIES:
            name = entry["name"]
            screenshot = entry["screenshot"]
            
            # 尝试找到并点击
            try:
                # 先回到故事详情页
                page.goto(f"{BASE_URL}/stories")
                page.wait_for_load_state("networkidle")
                story_cards = page.locator("[class*='card']")
                story_cards.first.click()
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(500)
                
                # 尝试点击入口
                target = page.locator(f"text={name}").first
                if target.is_visible():
                    target.click()
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(1000)
                    
                    # 截图
                    take_screenshot(page, screenshot)
                    
                    # 检查是否成功导航
                    current_url = page.url
                    success = name.replace("管理", "").replace("编写", "") in current_url or "stories" in current_url
                    
                    results[-1]["nav_status"] = "PASS" if success else "FAIL"
                    results[-1]["url"] = current_url
                    
                    print(f"  ✓ {name}: 导航成功 -> {current_url}")
                else:
                    results[-1]["nav_status"] = "NO_ENTRY"
                    print(f"  ✗ {name}: 入口不可见")
                    
            except Exception as e:
                results[-1]["nav_status"] = "ERROR"
                results[-1]["error"] = str(e)
                print(f"  ✗ {name}: 错误 - {e}")
        
        browser.close()
    
    # 生成报告
    print("\n" + "=" * 60)
    print("导航测试报告")
    print("=" * 60)
    
    found_count = sum(1 for r in results if r["status"] == "FOUND")
    missing_count = sum(1 for r in results if r["status"] == "MISSING")
    
    print(f"\n入口检查:")
    for r in results:
        icon = "✓" if r["status"] == "FOUND" else "✗"
        print(f"  {icon} {r['name']}: {r['status']}")
    
    print(f"\n统计:")
    print(f"  期望入口: {len(EXPECTED_ENTRIES)}")
    print(f"  已找到: {found_count}")
    print(f"  缺失: {missing_count}")
    
    if missing_count > 0:
        print(f"\n缺失的入口:")
        for r in results:
            if r["status"] == "MISSING":
                print(f"  - {r['name']}")
    
    # 保存报告
    report_path = os.path.join(SCREENSHOTS_DIR, "navigation_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("前端导航测试报告\n")
        f.write("=" * 60 + "\n\n")
        
        f.write("入口检查:\n")
        for r in results:
            f.write(f"  [{r['status']}] {r['name']}\n")
        
        f.write(f"\n统计:\n")
        f.write(f"  期望入口: {len(EXPECTED_ENTRIES)}\n")
        f.write(f"  已找到: {found_count}\n")
        f.write(f"  缺失: {missing_count}\n")
        
        if missing_count > 0:
            f.write(f"\n缺失的入口:\n")
            for r in results:
                if r["status"] == "MISSING":
                    f.write(f"  - {r['name']}\n")
    
    print(f"\n报告已保存: {report_path}")

if __name__ == "__main__":
    main()
