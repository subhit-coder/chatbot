from asyncio import to_thread
from .model import build_chat, build_groq, GROQ, SetupError
from .chains import conversation, structured

async def generate(body, turns, message):
    if body.model != GROQ:
        sent = False
        try:
            chat = await to_thread(build_chat, body.model)
            async for part in run(chat, body, turns, message):
                sent = True
                yield "Hugging Face", part
            return
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if sent or status not in (402, 429):
                raise
    try:
        chat = await to_thread(build_groq)
        async for part in run(chat, body, turns, message):
            yield "Groq / GPT-OSS 20B", part
    except SetupError:
        if body.model != GROQ:
            raise SetupError("Hugging Face billing or rate limit reached. Set GROQ_API_KEY in .env for fallback.") from None
        raise
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        reason = {401: "Check GROQ_API_KEY.", 429: "Rate limit reached. Retry shortly.",
                  413: "Shorten the prompt or start a new chat."}.get(status, "Generation failed. Check model limits and retry.")
        raise SetupError("Groq: " + reason) from None

async def run(chat, body, turns, message):
    model = chat.bind(temperature=body.temperature, max_tokens=body.max_tokens)
    data = dict(message=message, turns=turns, instructions=body.instructions, mode=body.mode)
    if body.mode == "JSON":
        yield await structured(model, data)
        return
    chain = conversation(model)
    if body.stream:
        started = False
        try:
            async for part in chain.astream(data):
                if part:
                    started = True
                    yield part
            if started:
                return
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if started or status not in (400, 422, 501) and not isinstance(exc, NotImplementedError):
                raise
    yield await chain.ainvoke(data)
