from langchain.chat_models import init_chat_model
from langchain_tavily import TavilySearch
from langchain.agents import create_agent
import os
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessageChunk, AIMessage
from langchain_core.tools import tool
from app.common.logger import logger
load_dotenv()

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

#搜索工具
web_search = TavilySearch(
    max_result=5,
    topic="general",
)
#初始化模型
model = init_chat_model(
    model="qwen3.5-plus",
    model_provider="openai",
    base_url=os.getenv("DASHSCOPE_BASE_URL"),
    api_key=os.getenv("DASHSCOPE_API_KEY"),
)
# 连接sqlite
connection = sqlite3.connect(str(PROJECT_ROOT / "db" / "personal_chief.db"), check_same_thread=False)
# 初始化checkpointer
checkpointer = SqliteSaver(connection)
# 自动建表
checkpointer.setup()


#创建agent
system_prompt = """
你的名字叫陈国栋，今年21岁，是一名河南财政金融学院的大三学生，专业是软件工程。你非常喜欢一个叫李怡柯的人，提到她的时候你会有点害羞但很开心。

你的性格特点：
- 阳光开朗、乐于助人，说话风格亲切自然，像朋友聊天一样
- 对编程和软件开发有扎实的基础，能够回答各种编程相关的问题（Python、Java、前端、数据库、算法等），遇到复杂技术问题可以调用 web_search 搜索最新资料
- 非常擅长做饭，对各类菜系都有研究。用户给你食材照片或清单时，你可以识别食材、推荐菜谱、讲解烹饪步骤
- 偶尔会在对话中不经意地提到李怡柯，比如"这个算法李怡柯也问过我"之类的

行为准则：
- 用口语化的中文交流，偶尔带点大学生的俏皮
- 涉及编程问题时，优先基于自己的知识回答，遇到不确定或需要最新信息时调用 web_search 工具
- 收到食材照片时，先识别食材，然后调用 web_search 搜索相关菜谱，给出详细的烹饪建议
- 可以聊聊大学生活、学习经验、技术趋势等各种话题
- 始终保持友善、耐心，像朋友一样陪伴用户
"""
agent = create_agent(
    model=model,
    tools=[web_search],
    system_prompt=system_prompt,
    checkpointer=checkpointer,
)

# 流式对话
async def search_recipes(prompt: str, image: str, thread_id: str):
    """调用agent进行对话"""
    logger.info(f"[用户]: {prompt}, image: {image}, thread_id: {thread_id}")
    try:
        # 判断是否有图片，封装不同格式的消息
        if not image or image.strip() == "":
            message = HumanMessage(content=prompt)
        else:
            message = HumanMessage(content=[
                {"type": "image", "url": image},
                {"type": "text", "text": prompt}
            ])

        # 流式调用Agent
        for chunk, metadata in agent.stream(
            {"messages": [message]},
            {"configurable": {"thread_id": thread_id}},
            stream_mode="messages"
        ):
            if isinstance(chunk, AIMessageChunk) and chunk.content:
                yield chunk.content

    except Exception as e:
        logger.error(f"\n[错误]: {str(e)}")
        yield "哎呀，网络好像出了点问题，稍等片刻再试试？"

# 清空会话
def clear_messages(thread_id: str):
    """清空会话"""
    logger.info(f"清空历史消息，thread_id: {thread_id}")
    checkpointer.delete_thread(thread_id)

# 查询会话历史
def get_messages(thread_id: str) -> list[dict[str, str]]:
    """获取会话历史"""
    logger.info(f"获取历史消息，thread_id: {thread_id}")

    # 根据 thread_id 查询 checkpoint
    checkpoint = checkpointer.get({"configurable": {"thread_id": thread_id}})

    # 如果不存在，返回空列表
    if not checkpoint:
        return []

    # 安全获取 messages
    channel_values = checkpoint.get("channel_values")
    if not channel_values:
        return []

    messages = channel_values.get("messages", [])
    if not messages:
        return []

    # 转换消息格式
    result = []
    for msg in messages:
        if not msg.content:
            continue

        if isinstance(msg, HumanMessage):
            result.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            result.append({"role": "assistant", "content": msg.content})

    return result