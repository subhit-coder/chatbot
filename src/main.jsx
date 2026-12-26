import React, { useState, useRef, useEffect } from "react";
import { createRoot } from "react-dom/client";
import axios from "axios";
import { motion } from "framer-motion";
import {
  SquarePen,
  PanelLeft,
  Search,
  Pencil,
  Trash2,
  Settings2,
  Moon,
  Sun,
  ArrowUp,
  Square,
  Code2,
  BookOpen,
  FileText,
  Mic,
  ChevronDown,
  X,
  ArrowUpRight,
  SlidersHorizontal,
  MessagesSquare,
} from "lucide-react";
import { Mark } from "./Mark";
const LazyMessage = React.lazy(() => import("./Message"));
const Message = (props) => (
  <React.Suspense fallback={<div className="animate-pulse">Loading…</div>}>
    <LazyMessage {...props} />
  </React.Suspense>
);
import "highlight.js/styles/github-dark.css";
import "./style.css";

const workspace = (localStorage.workspace ||= crypto.randomUUID());
const api = axios.create({
  baseURL: "/api",
  headers: { "X-Workspace": workspace },
});
const examples = [
  [
    Code2,
    "Code",
    "Build a Python API",
    "Create a simple Python API with FastAPI and explain each step.",
  ],
  [
    BookOpen,
    "Learn",
    "Explain AI in Hinglish",
    "Explain generative AI in Hinglish with an everyday analogy.",
  ],
  [
    FileText,
    "Summary",
    "Summarize a text",
    "Summarize this text into three key points:\n",
  ],
  [
    Mic,
    "Interview",
    "Practice an interview",
    "Start a mock interview for a junior developer role.",
  ],
];
const empty = { messages: [] };
function App() {
  const [list, setList] = useState([]),
    [chat, setChat] = useState(empty),
    [models, setModels] = useState([]);
  const [query, search] = useState(""),
    [mode, setMode] = useState("Chat"),
    [draft, write] = useState("");
  const [prefs, setPrefs] = useState({
    temperature: 0.4,
    max_tokens: 1024,
    instructions: "",
    stream: true,
    ...JSON.parse(localStorage.prefs || "{}"),
  });
  const [side, toggle] = useState(innerWidth > 760),
    [dark, theme] = useState(localStorage.theme === "dark");
  const [busy, setBusy] = useState(false),
    [loading, load] = useState(true),
    [error, fail] = useState("");
  const dialog = useRef(),
    input = useRef(),
    abort = useRef(),
    bottom = useRef();
  function update(v) {
    setPrefs({ ...prefs, ...v });
  }
  useEffect(() => {
    localStorage.prefs = JSON.stringify(prefs);
  }, [prefs]);
  useEffect(() => {
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    input.current.style.height = "auto";
    input.current.style.height = input.current.scrollHeight + "px";
  }, [draft]);
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest" });
  }, [chat.messages]);
  useEffect(() => {
    Promise.all([api.get("/models"), api.get("/chats")])
      .then(([m, c]) => {
        setModels(m.data);
        setList(c.data);
        if (!m.data.includes(prefs.model)) update({ model: m.data[0] });
      })
      .catch(() => fail("Cannot reach the API. Start FastAPI and reload."))
      .finally(() => load(false));
  }, []);
  function reset() {
    setChat(empty);
    write("");
    setMode("Chat");
    fail("");
    if (innerWidth <= 760) toggle(false);
    input.current.focus();
  }
  async function action(row, type) {
    if (busy || loading) return;
    const url = "/chats/" + row.id;
    load(true);
    try {
      if (type === "open") {
        setChat((await api.get(url)).data);
        write("");
        fail("");
        if (innerWidth <= 760) toggle(false);
      }
      if (type === "rename") {
        const title = prompt("Rename conversation", row.title)?.trim();
        if (title) {
          await api.patch(url, { title });
          setList(list.map((c) => (c.id === row.id ? { ...c, title } : c)));
          if (chat.id === row.id) setChat({ ...chat, title });
        }
      }
      if (type === "delete" && confirm("Delete this conversation?")) {
        await api.delete(url);
        setList(list.filter((c) => c.id !== row.id));
        if (chat.id === row.id) reset();
      }
      if (type === "clear" && confirm("Clear all messages in this chat?")) {
        await api.delete(url + "/messages");
        setChat({ ...chat, messages: [] });
      }
    } catch {
      fail("Unable to update this conversation. Try reloading.");
    } finally {
      load(false);
    }
  }
  async function send(text, regen = false) {
    if (busy || loading || (!regen && !text.trim())) return;
    fail("");
    setBusy(true);
    write("");
    let current = chat;
    const controller = (abort.current = new AbortController());
    try {
      if (!current.id) {
        current = (await api.post("/chats")).data;
        setList([current, ...list]);
      }
      const prefix = regen
        ? current.messages.slice(0, -1)
        : [...current.messages, { role: "user", text, mode }];
      let answer = "",
        done = false;
      const render = (provider) =>
        setChat({
          ...current,
          messages: [
            ...prefix,
            { role: "assistant", text: answer, provider, mode: prefix.at(-1).mode },
          ],
        });
      render();
      const result = await api.post(
        "/chat",
        {
          ...prefs,
          session_id: current.id,
          message: text,
          mode,
          regenerate: regen,
        },
        { adapter: "fetch", responseType: "stream", signal: controller.signal },
      );
      let buffer = "";
      for await (const chunk of result.data.pipeThrough(
        new TextDecoderStream(),
      )) {
        const lines = (buffer + chunk).split("\n");
        buffer = lines.pop();
        for (const line of lines) {
          const event = JSON.parse(line);
          if (event.error) throw new Error(event.error);
          if (event.delta) {
            answer += event.delta;
            render(event.provider);
          }
          if (event.done) {
            done = true;
            setList((old) => [
              { id: current.id, title: event.title },
              ...old.filter((c) => c.id !== current.id),
            ]);
            setChat((old) => ({ ...old, title: event.title }));
          }
        }
      }
      if (!done) throw new Error("Connection interrupted. Retry your message.");
    } catch (e) {
      setChat(current);
      if (!regen) write(text);
      if (!controller.signal.aborted) fail(e.message);
    } finally {
      setBusy(false);
    }
  }
  const welcome = !chat.messages.length;
  return (
    <div className={"shell " + (dark ? "dark" : "")}>
      {side && (
        <>
          <div className="overlay" onClick={() => toggle(false)} />
          <aside>
            <div className="brand">
              <Mark />
              ConversaAI
              <button title="Collapse sidebar" onClick={() => toggle(false)}>
                <PanelLeft />
              </button>
            </div>
            <button className="new" disabled={busy || loading} onClick={reset}>
              <SquarePen />
              New chat
            </button>
            <label className="search">
              <Search />
              <input
                aria-label="Search chat history"
                placeholder="Search chats"
                value={query}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            <h4>Conversations</h4>
            <nav>
              {loading ? (
                <div className="skeleton animate-pulse" />
              ) : (
                list
                  .filter((c) =>
                    c.title.toLowerCase().includes(query.toLowerCase()),
                  )
                  .map((row) => (
                    <div
                      key={row.id}
                      className={"row " + (row.id === chat.id ? "active" : "")}
                    >
                      <button onClick={() => action(row, "open")}>
                        <MessagesSquare />
                        <span className="truncate">{row.title}</span>
                      </button>
                      <button
                        title="Rename"
                        onClick={() => action(row, "rename")}
                      >
                        <Pencil />
                      </button>
                      <button
                        title="Delete"
                        onClick={() => action(row, "delete")}
                      >
                        <Trash2 />
                      </button>
                    </div>
                  ))
              )}
              {!list.length && !loading && <p>Your chats will appear here.</p>}
            </nav>
            <button onClick={() => theme(!dark)}>
              {dark ? <Sun /> : <Moon />}
              {dark ? "Light" : "Dark"} mode
            </button>
            <button onClick={() => dialog.current.showModal()}>
              <Settings2 />
              Settings
            </button>
          </aside>
        </>
      )}
      <main>
        <header>
          {!side && (
            <>
              <button title="Open sidebar" onClick={() => toggle(true)}>
                <PanelLeft />
              </button>
              <button
                title="New chat"
                disabled={busy || loading}
                onClick={reset}
              >
                <SquarePen />
              </button>
            </>
          )}
          <label className="model">
            <select
              aria-label="Model"
              disabled={busy}
              value={prefs.model || ""}
              onChange={(e) => update({ model: e.target.value })}
            >
              {models.map((m) => (
                <option key={m} value={m}>
                  {m.startsWith("Groq/") ? m : m.split("/")[1]}
                </option>
              ))}
            </select>
            <ChevronDown />
          </label>
          <div className="flex-1" />
          {!welcome && (
            <button
              disabled={busy}
              title="Clear chat"
              onClick={() => action(chat, "clear")}
            >
              <Trash2 />
            </button>
          )}
          <button
            title="Model settings"
            onClick={() => dialog.current.showModal()}
          >
            <SlidersHorizontal />
          </button>
        </header>
        <section className={welcome ? "welcome" : ""}>
          {welcome ? (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="hero"
            >
              <Mark size={66} />
              <h1>How can I help today?</h1>
              <p>Ask a question, explore an idea, or build something new.</p>
              <div className="cards">
                {examples.map(([Icon, name, label, question]) => (
                  <button
                    key={name}
                    onClick={() => {
                      setMode(name === "Learn" ? "Chat" : name);
                      write(question);
                      input.current.focus();
                    }}
                  >
                    <i>
                      <Icon />
                    </i>
                    <ArrowUpRight />
                    <b>{name}</b>
                    <span>{label}</span>
                  </button>
                ))}
              </div>
            </motion.div>
          ) : (
            <div className="thread">
              {chat.messages.map((item, i) => (
                <Message
                  key={i}
                  item={item}
                  last={i === chat.messages.length - 1}
                  busy={busy}
                  send={send}
                />
              ))}
              <div ref={bottom} />
            </div>
          )}
        </section>
        <footer>
          {error && (
            <div role="alert">
              {error}
              <button title="Dismiss" onClick={() => fail("")}>
                <X />
              </button>
            </div>
          )}
          <div className="composer">
            <textarea
              maxLength={12000}
              ref={input}
              rows={1}
              placeholder="Message ConversaAI…"
              aria-label="Message"
              value={draft}
              disabled={busy}
              onChange={(e) => write(e.target.value)}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  send(draft);
                }
              }}
            />
            <div className="flex items-center">
              <label className="chip">
                <MessagesSquare />
                <select
                  aria-label="Response mode"
                  value={mode}
                  disabled={busy}
                  onChange={(e) => setMode(e.target.value)}
                >
                  {["Chat", "Code", "Summary", "Interview", "JSON"].map((m) => (
                    <option key={m}>{m}</option>
                  ))}
                </select>
                <ChevronDown />
              </label>
              <button
                className="send"
                title={busy ? "Stop generation" : "Send message"}
                disabled={!busy && (!draft.trim() || loading || !models.length)}
                onClick={() => (busy ? abort.current.abort() : send(draft))}
              >
                {busy ? <Square /> : <ArrowUp />}
              </button>
            </div>
          </div>
          <small>
            ConversaAI can make mistakes. Check important information.
          </small>
        </footer>
      </main>
      <dialog ref={dialog}>
        <div className="flex items-center justify-between">
          <h2>Settings</h2>
          <button title="Close" onClick={() => dialog.current.close()}>
            <X />
          </button>
        </div>
        <label>
          Temperature · {prefs.temperature}
          <input
            type="range"
            min="0"
            max="1"
            step=".05"
            value={prefs.temperature}
            onChange={(e) => update({ temperature: +e.target.value })}
          />
        </label>
        <label>
          Maximum tokens · {prefs.max_tokens}
          <input
            type="range"
            min="64"
            max="4096"
            step="64"
            value={prefs.max_tokens}
            onChange={(e) => update({ max_tokens: +e.target.value })}
          />
        </label>
        <label>
          Custom instructions
          <textarea
            placeholder="For example, reply in Hinglish"
            rows="5"
            maxLength={2000}
            value={prefs.instructions}
            onChange={(e) => update({ instructions: e.target.value })}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={prefs.stream}
            onChange={(e) => update({ stream: e.target.checked })}
          />{" "}
          Stream text responses
        </label>
        <button className="new" onClick={() => dialog.current.close()}>
          Done
        </button>
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
