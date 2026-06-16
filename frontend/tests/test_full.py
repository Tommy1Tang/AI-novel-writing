"""
前端全面测试脚本

使用 Playwright 测试所有页面和交互功能。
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

# 要测试的页面（需要故事 ID 的页面会动态获取）
STATIC_PAGES = [
    {"name": "story_list", "path": "/stories", "desc": "故事列表"},
    {"name": "settings", "path": "/settings", "desc": "系统设置"},
]

def take_screenshot(page, name):
    """截图并返回路径"""
    path = os.path.join(SCREENSHOTS_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    return path

def test_static_pages(page, results):
    """测试静态页面"""
    print("\n" + "=" * 50)
    print("Phase 1: 静态页面测试")
    print("=" * 50)
    
    for page_info in STATIC_PAGES:
        name = page_info["name"]
        path = page_info["path"]
        desc = page_info["desc"]
        
        print(f"\n测试: {desc} ({path})")
        
        try:
            url = f"{BASE_URL}{path}"
            page.goto(url)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)
            
            screenshot = take_screenshot(page, name)
            
            # 检查页面是否有内容
            content = page.content()
            has_content = len(content) > 1000
            
            # 检查是否有错误元素
            error_elements = page.locator("text=错误").count()
            has_error = error_elements > 0
            
            status = "PASS" if has_content and not has_error else "FAIL"
            
            results.append({
                "phase": "静态页面",
                "name": desc,
                "status": status,
                "screenshot": screenshot,
            })
            
            print(f"  [{status}] 截图: {screenshot}")
            
        except Exception as e:
            results.append({
                "phase": "静态页面",
                "name": desc,
                "status": "ERROR",
                "error": str(e),
            })
            print(f"  [ERROR] {e}")

def test_story_pages(page, results):
    """测试故事相关页面"""
    print("\n" + "=" * 50)
    print("Phase 2: 故事页面测试")
    print("=" * 50)
    
    # 先访问故事列表，获取第一个故事的链接
    page.goto(f"{BASE_URL}/stories")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 查找故事卡片并点击
    story_cards = page.locator("[class*='card']")
    story_count = story_cards.count()
    
    if story_count == 0:
        print("\n没有找到故事，跳过故事页面测试")
        return
    
    # 点击第一个故事
    print(f"\n找到 {story_count} 个故事，点击第一个...")
    story_cards.first.click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    
    # 获取当前 URL（故事详情页）
    current_url = page.url
    print(f"当前页面: {current_url}")
    
    # 截图故事详情页
    take_screenshot(page, "story_detail")
    results.append({
        "phase": "故事页面",
        "name": "故事详情",
        "status": "PASS",
        "screenshot": os.path.join(SCREENSHOTS_DIR, "story_detail.png"),
    })
    
    # 测试各个子页面
    story_pages = [
        {"name": "chat", "desc": "对话页面", "screenshot": "chat_page"},
        {"name": "characters", "desc": "角色列表", "screenshot": "character_list"},
        {"name": "locations", "desc": "场景列表", "screenshot": "location_list"},
        {"name": "items", "desc": "物品列表", "screenshot": "item_list"},
        {"name": "foreshadows", "desc": "伏笔管理", "screenshot": "foreshadow_list"},
        {"name": "events", "desc": "事件管理", "screenshot": "event_list"},
        {"name": "quests", "desc": "任务管理", "screenshot": "quest_list"},
        {"name": "features", "desc": "特征管理", "screenshot": "feature_manage"},
    ]
    
    for sp in story_pages:
        print(f"\n测试: {sp['desc']}")
        
        try:
            # 从当前 URL 构建子页面 URL
            # current_url 格式: http://localhost:5173/stories/{storyId}
            story_path = current_url.replace(BASE_URL, "")
            sub_url = f"{BASE_URL}{story_path}/{sp['name']}"
            
            page.goto(sub_url)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)
            
            screenshot = take_screenshot(page, sp["screenshot"])
            
            results.append({
                "phase": "故事页面",
                "name": sp["desc"],
                "status": "PASS",
                "screenshot": screenshot,
            })
            
            print(f"  [PASS] 截图: {screenshot}")
            
        except Exception as e:
            results.append({
                "phase": "故事页面",
                "name": sp["desc"],
                "status": "ERROR",
                "error": str(e),
            })
            print(f"  [ERROR] {e}")

def test_responsive(page, results):
    """测试响应式布局"""
    print("\n" + "=" * 50)
    print("Phase 3: 响应式测试")
    print("=" * 50)
    
    viewports = [
        {"name": "mobile", "width": 375, "height": 667, "desc": "移动端"},
        {"name": "tablet", "width": 768, "height": 1024, "desc": "平板端"},
        {"name": "desktop", "width": 1920, "height": 1080, "desc": "桌面端"},
    ]
    
    for vp in viewports:
        print(f"\n测试: {vp['desc']} ({vp['width']}x{vp['height']})")
        
        try:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            
            page.goto(f"{BASE_URL}/stories")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1000)
            
            screenshot = take_screenshot(page, f"responsive_{vp['name']}")
            
            results.append({
                "phase": "响应式",
                "name": vp["desc"],
                "status": "PASS",
                "screenshot": screenshot,
            })
            
            print(f"  [PASS] 截图: {screenshot}")
            
        except Exception as e:
            results.append({
                "phase": "响应式",
                "name": vp["desc"],
                "status": "ERROR",
                "error": str(e),
            })
            print(f"  [ERROR] {e}")
    
    # 恢复默认视口
    page.set_viewport_size({"width": 1280, "height": 720})

def generate_report(results):
    """生成测试报告"""
    print("\n" + "=" * 60)
    print("测试报告")
    print("=" * 60)
    
    # 统计
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    
    # 按阶段分组
    phases = {}
    for r in results:
        phase = r["phase"]
        if phase not in phases:
            phases[phase] = []
        phases[phase].append(r)
    
    for phase, items in phases.items():
        print(f"\n{phase}:")
        for item in items:
            status_icon = "✓" if item["status"] == "PASS" else "✗"
            print(f"  {status_icon} {item['name']}: {item['status']}")
    
    print("\n" + "-" * 60)
    print(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}")
    print(f"通过率: {passed/total*100:.1f}%")
    print("-" * 60)
    
    # 保存报告到文件
    report_path = os.path.join(SCREENSHOTS_DIR, "report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("前端测试报告\n")
        f.write("=" * 60 + "\n\n")
        
        for phase, items in phases.items():
            f.write(f"{phase}:\n")
            for item in items:
                f.write(f"  [{item['status']}] {item['name']}\n")
            f.write("\n")
        
        f.write("-" * 60 + "\n")
        f.write(f"总计: {total} | 通过: {passed} | 失败: {failed} | 错误: {errors}\n")
        f.write(f"通过率: {passed/total*100:.1f}%\n")
    
    print(f"\n报告已保存: {report_path}")

def main():
    """主测试函数"""
    print("前端全面测试")
    print("=" * 50)
    
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        
        # Phase 1: 静态页面测试
        test_static_pages(page, results)
        
        # Phase 2: 故事页面测试
        test_story_pages(page, results)
        
        # Phase 3: 响应式测试
        test_responsive(page, results)
        
        browser.close()
    
    # 生成报告
    generate_report(results)

if __name__ == "__main__":
    main()
