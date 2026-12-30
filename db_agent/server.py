"""The database expert's phone line: an A2A agent with its own Agent Card."""
import uvicorn
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (AgentCapabilities, AgentCard, AgentInterface, AgentSkill,
                       Part, Task, TaskState, TaskStatus)
from starlette.applications import Starlette

from db_agent.investigate import investigate

URL = "http://127.0.0.1:8003/"

# 1. The Agent Card: who I am and what I can do
card = AgentCard(
    name="Database specialist",
    description="Investigates slow database queries for a service and returns findings.",
    version="1.0.0",
    supported_interfaces=[
        AgentInterface(protocol_binding="JSONRPC", protocol_version="1.0", url=URL)],
    capabilities=AgentCapabilities(streaming=False),
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    skills=[AgentSkill(
        id="investigate_slow_queries",
        name="Investigate slow queries",
        description="Finds missing indexes, lock contention and N+1 queries.",
        tags=["database"],
        examples=["orders-db-api: Investigate slow queries"])],
)

# 2. What to do when a task arrives
class DatabaseExpert(AgentExecutor):
    async def execute(self, context, event_queue):
        await event_queue.enqueue_event(Task(
            id=context.task_id, context_id=context.context_id,
            status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
            history=[context.message]))
        task = TaskUpdater(event_queue, context.task_id, context.context_id)
        await task.start_work()
        service = context.get_user_input().split(":")[0].strip()
        await task.add_artifact([Part(text=investigate(service))], name="findings")
        await task.complete()

    async def cancel(self, context, event_queue):
        await TaskUpdater(event_queue, context.task_id, context.context_id).cancel()

# 3. Open the phone line
handler = DefaultRequestHandler(
    agent_executor=DatabaseExpert(), task_store=InMemoryTaskStore(), agent_card=card)
app = Starlette(routes=[*create_agent_card_routes(card),
                        *create_jsonrpc_routes(handler, rpc_url="/")])

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8003)