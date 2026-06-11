# AI 故事编写引擎 - 后端

## 项目结构

```
backend/
├── modules/
│   ├── common/         # 公共模块
│   ├── story/          # 故事管理模块
│   ├── feature/        # 特征管理模块
│   └── settings/       # 系统设置模块
├── api/                # API 路由
├── data/               # 数据目录
├── main.py             # FastAPI 入口
├── config.py           # 配置文件
└── requirements.txt    # 依赖
```

## 安装

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

## 运行

```bash
cd backend
uvicorn main:app --reload --port 11259
```

访问 http://localhost:11259/docs 查看 API 文档
