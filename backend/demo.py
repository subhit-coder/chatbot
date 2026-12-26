import argparse

from langchain_core.messages import HumanMessage

from .model import SetupError, build_chat


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stream", action="store_true")
    args = parser.parse_args()
    chat = build_chat()
    messages = [HumanMessage(content="Explain Python in one short Hinglish sentence. /no_think")]
    options = {"temperature": 0.3, "max_tokens": 256}
    if args.stream:
        for chunk in chat.stream(messages, **options):
            print(chunk.text, end="", flush=True)
        print()
    else:
        print(chat.invoke(messages, **options).text)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        detail = str(error) if isinstance(error, SetupError) else type(error).__name__
        raise SystemExit(f"{detail} (HTTP {status or 'N/A'})") from None

