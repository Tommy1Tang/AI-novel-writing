import sqlite3

db_path = r'D:\AI故事编写引擎\backend\data\stories\d4ac5a24-1ada-48c1-91df-85e5333d96ee\story.db'
conn = sqlite3.connect(db_path)
c = conn.cursor()

# 删除测试角色
c.execute("DELETE FROM characters WHERE name='测试多对多角色'")
print(f"Deleted test characters: {c.rowcount}")

# 清理孤立的 entity_features
c.execute('DELETE FROM entity_features WHERE entity_id NOT IN (SELECT id FROM characters)')
print(f"Deleted orphan features: {c.rowcount}")

# 删除 feature_group_features（全部重建）
c.execute('DELETE FROM feature_group_features')
print(f"Deleted feature_group_features: {c.rowcount}")

# 找出重复的特征定义，只保留每个名称最早创建的那个
c.execute('''
    DELETE FROM feature_definitions 
    WHERE definition_type = 'feature' 
    AND id NOT IN (
        SELECT MIN(id) FROM feature_definitions 
        WHERE definition_type = 'feature' 
        GROUP BY name
    )
''')
print(f"Deleted duplicate features: {c.rowcount}")

conn.commit()

# 验证结果
c.execute('SELECT COUNT(*) FROM feature_definitions WHERE definition_type="feature"')
print(f"\nRemaining features: {c.fetchone()[0]}")
c.execute('SELECT COUNT(*) FROM feature_definitions WHERE name="姓名"')
print(f"姓名 count: {c.fetchone()[0]}")
c.execute('SELECT COUNT(*) FROM feature_group_features')
print(f"feature_group_features: {c.fetchone()[0]}")

conn.close()
print("\nDone!")
