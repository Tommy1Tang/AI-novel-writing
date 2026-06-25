import json
d = json.load(open(r'D:\迅雷下载\故事\故事\少年阿哲的征服之路\少年阿哲的征服之路_导入.json', 'r', encoding='utf-8'))
rels = d.get('relationships', [])
out_lines = []
for i, r in enumerate(rels):
    out_lines.append(f"idx_{i}: a={r['char_a']} | b={r['char_b']} | type={r['relation_type']} | desc={r.get('description','')}")

with open('rels_full.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out_lines))
print("Done", len(out_lines))
