import React, { useState } from "react";
import Markdown from "react-markdown";
import gfm from "remark-gfm";
import highlight from "rehype-highlight";
import { Copy, Check, RefreshCw } from "lucide-react";

import { Mark } from "./Mark";
function Clipboard({ value }) {
  const [ok, set] = useState(false);
  return (
    <button
      title="Copy"
      onClick={async (e) => {
        const text =
          value ??
          e.currentTarget.parentElement.querySelector("code").textContent;
        try {
          await navigator.clipboard.writeText(text);
          set(true);
          setTimeout(() => set(false), 1600);
        } catch {
          alert("Clipboard unavailable. Select the text to copy.");
        }
      }}
    >
      {ok ? <Check /> : <Copy />}
      {!value && "Copy code"}
    </button>
  );
}
const components = {
  pre: ({ children }) => (
    <div className="snippet">
      <Clipboard />
      <pre>{children}</pre>
    </div>
  ),
  img: ({ alt }) => <span>{alt}</span>,
};
export default function Message({ item, last, send, busy }) {
  if (item.role === "user") return <div className="user">{item.text}</div>;
  let data;
  if (item.mode === "JSON" && item.text) {
    try {
      data = JSON.parse(item.text);
    } catch {}
  }
  return (
    <article>
      <div className="flex gap-2 items-center font-semibold">
        <Mark size={22} />
        ConversaAI {item.provider && <span className="text-xs font-normal opacity-70">{item.provider}</span>}
      </div>
      {!item.text ? (
        <div className="animate-pulse py-3" role="status">
          Thinking •••
        </div>
      ) : data ? (
        <div className="snippet">
          <Clipboard value={item.text} />
          <pre>{item.text}</pre>
        </div>
      ) : (
        <Markdown
          remarkPlugins={[gfm]}
          rehypePlugins={[highlight]}
          components={components}
        >
          {item.text}
        </Markdown>
      )}
      {!busy && (
        <div className="flex">
          <Clipboard value={item.text} />
          {last && (
            <button title="Regenerate response" onClick={() => send("", true)}>
              <RefreshCw />
              Regenerate
            </button>
          )}
        </div>
      )}
      {last && !busy && (
        <div className="flex gap-2 flex-wrap">
          {(data?.follow_up_questions?.length
            ? data.follow_up_questions
            : ["Give me an example", "Explain in Hinglish"]
          ).map((t, i) => (
            <button className="chip" key={i} onClick={() => send(t)}>
              {t}
            </button>
          ))}
        </div>
      )}
    </article>
  );
}
