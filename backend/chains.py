import json

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, FewShotPromptTemplate, MessagesPlaceholder, PromptTemplate
from langchain_core.output_parsers import JsonOutputParser, PydanticOutputParser, StrOutputParser
from langchain_core.runnables import RunnableSequence, RunnableLambda, RunnableParallel, RunnableBranch, RunnablePassthrough
from .schemas import ChatResponse

styles = {
    "Chat": "Answer clearly. Ask for clarification when needed.",
    "Summary": "Summarize the supplied text faithfully using concise bullets.",
    "Code": "Provide working code in language-labelled Markdown fences. Explain tradeoffs.",
    "Interview": "Coach the candidate. Ask one question at a time and give specific feedback.",
}

def memory(turns):
    history = []
    budget = 14000
    for end in range(len(turns), 1, -2):
        question, reply = turns[end-2:end]
        budget -= len(question["text"]) + len(reply["text"])
        if budget < 0:
            break
        history[:0] = [HumanMessage(content=question["text"]), AIMessage(content=reply["text"])]
    return history

def prompt(style):
    return ChatPromptTemplate.from_messages([
        SystemMessage(content="You are ConversaAI. Match the user's language including English, Hindi or Hinglish. " + style),
        ("system", "User preferences: {instructions}"),
        MessagesPlaceholder("history"),
        ("human", "{message}")
    ])

def conversation(model):
    chains = {name: prompt(style) | model | StrOutputParser() for name, style in styles.items()}
    routing = RunnableBranch(*[
        (RunnableLambda(lambda x, name=name: x["mode"] == name), chains[name])
        for name in ("Code", "Summary", "Interview")
    ], chains["Chat"])
    prepare = RunnableParallel(data=RunnablePassthrough(), history=RunnableLambda(lambda x: memory(x["turns"])))
    return RunnableSequence(prepare, RunnableLambda(lambda x: dict(x["data"], history=x["history"])), routing)

examples = FewShotPromptTemplate(
    examples=[{"question":"Debug Python","category":"Coding"}, {"question":"What is gravity?","category":"Science"}],
    example_prompt=PromptTemplate.from_template("{question} -> {category}"),
    suffix="Choose a suitable category for the current question.", input_variables=[]
)

async def structured(model, data):
    parser = PydanticOutputParser(pydantic_object=ChatResponse)
    schema = ChatResponse.model_json_schema()
    schema["required"] = list(schema["properties"])
    native = model.bind(response_format={"type":"json_schema","json_schema":{
        "name":"ChatResponse","strict":True,"schema":schema}})
    values = dict(data, history=memory(data["turns"]))
    style = "Return one JSON object. " + examples.format() + "\n" + parser.get_format_instructions()
    for index, candidate in enumerate((native, model, model)):
        try:
            raw = await (prompt(style) | candidate | StrOutputParser()).ainvoke(values)
            json.loads(raw)
            obj = JsonOutputParser().invoke(raw)
            ChatResponse.model_validate(obj)
            return parser.invoke(raw).model_dump_json(indent=2)
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if index == 2 or status in (401,402,403,429) or (status and status >= 500):
                raise
            style += "\nRetry with valid raw JSON, no Markdown or surrounding prose."

