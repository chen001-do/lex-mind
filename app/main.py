import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import chat, oss, knowledge, document
from app.common.logger import setup_logging

# 初始化日志配置
setup_logging()

app = FastAPI(
    title="法智 LexMind - 法律AI助手",
    description="专业的中国法律AI助手，集成RAG知识库和文档分析",
    version="0.2.0"
)

# 1. 配置跨域资源共享 (CORS)
# 插件开发中，由于请求来自浏览器扩展环境，必须正确配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境建议指定插件的 ID 或具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2.挂载路由
app.include_router(chat.router, prefix="/api/v1", tags=["法律问答"])
app.include_router(oss.router, prefix="/api/v1", tags=["文件上传"])
app.include_router(knowledge.router, prefix="/api/v1", tags=["知识库"])
app.include_router(document.router, prefix="/api/v1", tags=["文档分析"])

# 3.挂载前端静态资源（首页、聊天页、图片等）
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # 启动命令：python -m app.main
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)
