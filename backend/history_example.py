"""Offline compatibility exercise: python -m backend.history_example"""
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.runnables import RunnableLambda
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage

sessions = {}
def history(key):
    return sessions.setdefault(key, InMemoryChatMessageHistory())

if __name__ == "__main__":
    chain = RunnableWithMessageHistory(
        RunnableLambda(lambda messages: AIMessage(content=f"Messages seen: {len(messages)}")), history)
    configs = [{"configurable":{"session_id":key}} for key in ("a","b")]
    print(chain.batch([[HumanMessage("hello")], [HumanMessage("hi")]], config=configs))
    print(chain.invoke([HumanMessage("again")], config=configs[0]))
