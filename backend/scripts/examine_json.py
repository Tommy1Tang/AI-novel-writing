"""Examine the import JSON structure"""
import json
import sys

# Set output encoding
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

with open(r'D:\迅雷下载\故事\故事\少年阿哲的征服之路\少年阿哲的征服之路_导入.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

print("=== TOP LEVEL KEYS ===")
for k in d.keys():
    v = d[k]
    if isinstance(v, list):
        print(f"  {k}: list[{len(v)}]")
        if v:
            if isinstance(v[0], dict):
                print(f"    first item keys: {list(v[0].keys())}")
            else:
                print(f"    first item: {v[0]}")
    elif isinstance(v, dict):
        print(f"  {k}: dict with keys {list(v.keys())}")
    else:
        print(f"  {k}: {v}")

print("\n=== WRITING RULES ===")
wr = d.get('writing_rules', {})
if isinstance(wr, dict):
    for k, v in wr.items():
        print(f"  {k}: {str(v)[:200]}")
elif isinstance(wr, list):
    for item in wr[:3]:
        print(f"  {json.dumps(item, ensure_ascii=False)[:200]}")

print("\n=== FIRST CHARACTER ===")
chars = d.get('characters', [])
if chars:
    c = chars[0]
    print(f"  keys: {list(c.keys())}")
    for k, v in c.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST SCENE ===")
scenes = d.get('scenes', [])
if scenes:
    s = scenes[0]
    print(f"  keys: {list(s.keys())}")
    for k, v in s.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST EVENT ===")
events = d.get('events', [])
if events:
    e = events[0]
    print(f"  keys: {list(e.keys())}")
    for k, v in e.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST TASK ===")
tasks = d.get('tasks', [])
if tasks:
    t = tasks[0]
    print(f"  keys: {list(t.keys())}")
    for k, v in t.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST PLOT_HOOK ===")
hooks = d.get('plot_hooks', [])
if hooks:
    h = hooks[0]
    print(f"  keys: {list(h.keys())}")
    for k, v in h.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST INVENTORY ITEM ===")
inv = d.get('inventory', [])
if inv:
    it = inv[0]
    print(f"  keys: {list(it.keys())}")
    for k, v in it.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")

print("\n=== FIRST RELATIONSHIP ===")
rels = d.get('relationships', [])
if rels:
    r = rels[0]
    print(f"  keys: {list(r.keys())}")
    for k, v in r.items():
        if isinstance(v, str) and len(v) > 100:
            print(f"  {k}: {v[:100]}...")
        else:
            print(f"  {k}: {v}")
