from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from utils.agent_tools import (
    create_task_tool,
    update_task_tool,
    delete_task_tool,
    read_single_task_tool,
    read_all_tasks_tool,
    AgentContext,
)
from langchain_core.messages import AIMessageChunk
from dotenv import load_dotenv

load_dotenv()

checkpointer = InMemorySaver()


agent = create_agent(
    model="openrouter:meta/muse-ember-1.1:free",
    name="Task agent",
    system_prompt=(
        "You are an agent which has access to tools for task creation, updation, deletion and read tasks operations."
        "Your job is to follow the user's instructions and use these tools"
    ),
    tools=[
        create_task_tool,
        update_task_tool,
        read_all_tasks_tool,
        read_single_task_tool,
        delete_task_tool,
    ],
    context_schema=AgentContext,
    checkpointer=checkpointer,
)


async def run_agent(user_id):
    response = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Create a task for walking my dog, due date of december 13th 2026 of 10PM",
                }
            ]
        },
        config={"configurable": {"thread_id": "session-1"}},
        context=AgentContext(user_id=user_id),
    )

    return response["messages"][-1].content


async def stream_agent_response(user_id):
    async for chunk in agent.astream(
        {
            "messages": [
                {"role": "user", "content": "List all tasks and list them by priority"}
            ]
        },
        config={"configurable": {"thread_id": "session-1"}},
        context=AgentContext(user_id=user_id),
        stream_mode="messages",
    ):
        message, metadata = chunk
        if isinstance(message, AIMessageChunk) and message.text:
            yield {"message": message.text}
