import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppNavBar from "../../components/ui/AppNavBar";
import Avatar from "../../components/ui/Avatar";
import IconButton from "../../components/ui/IconButton";
import Sheet from "../../components/ui/Sheet";
import Tag from "../../components/ui/Tag";
import { SEED_TASKS, TAG_TONES, findFriend } from "../../data/seed";
import { useUser, getStoredToken } from "../../lib/useUser";
import {
  tasks as fetchTasks,
  createTask as createTaskApi,
  updateTask as updateTaskApi,
} from "../../lib/api";

const EMPTY_TASKS = { todo: [], doing: [], done: [] };

export default function KanbanScreen() {
  const user = useUser();
  const token = getStoredToken();
  const navigate = useNavigate();
  const [tasks, setTasks] = useState(() => (token ? EMPTY_TASKS : SEED_TASKS));
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(Boolean(token));
  const [error, setError] = useState("");
  const [composer, setComposer] = useState(null);

  const reload = () => {
    if (!token) return;
    setLoading(true);
    setError("");
    fetchTasks(token)
      .then((rows) => {
        setTasks(groupTasks(rows));
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || "Couldn't load tasks.");
        setLoading(false);
      });
  };

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchTasks(token)
      .then((rows) => {
        if (!active) return;
        setTasks(groupTasks(rows));
        setError("");
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Couldn't load tasks.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  if (!user) return null;

  const move = async (id, from, to) => {
    const card = tasks[from].find((x) => x.id === id);
    if (!card) return;

    let updated = { ...card, status: to };
    if (token) {
      try {
        updated = await updateTaskApi(id, { status: to }, token);
        setError("");
      } catch (err) {
        setError(err.message || "Couldn't move task.");
        return;
      }
    }

    setTasks((t) => {
      const current = t[from].find((x) => x.id === id);
      if (!current) return t;
      return {
        ...t,
        [from]: t[from].filter((x) => x.id !== id),
        [to]: [{ ...current, ...updated }, ...t[to]],
      };
    });
  };

  const create = async ({ title, status }) => {
    if (token) {
      const created = await createTaskApi({ title, status }, token);
      setTasks((t) => ({ ...t, [created.status]: [created, ...t[created.status]] }));
      setError("");
      return;
    }
    const created = {
      id: `local-${Date.now()}`,
      title,
      status,
      assignee: user.id,
      author: user,
    };
    setTasks((t) => ({ ...t, [status]: [created, ...t[status]] }));
  };

  const filterFn = (t) => filter === "all" || assigneeId(t) === user.id;

  const columns = [
    { id: "todo",  label: "To do",       next: "doing", prev: null,    color: "var(--ink-mute)" },
    { id: "doing", label: "In progress", next: "done",  prev: "todo",  color: "var(--accent)" },
    { id: "done",  label: "Shipped",     next: null,    prev: "doing", color: "var(--sage)" },
  ];

  const totalMine = ["todo", "doing", "done"].reduce(
    (s, c) => s + tasks[c].filter((t) => assigneeId(t) === user.id).length, 0);

  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <AppNavBar
        title="Project board"
        subtitle="Hanggangdrawing · sprint 3"
        leading={<IconButton name="back" size={36} onClick={() => navigate("/study")} />}
        trailing={<IconButton name="plus" onClick={() => setComposer("todo")} />}
      />

      <div style={{ padding: "0 22px 12px", display: "flex", gap: 8 }}>
        <FilterChip on={filter === "all"} onClick={() => setFilter("all")}>
          All · {tasks.todo.length + tasks.doing.length + tasks.done.length}
        </FilterChip>
        <FilterChip on={filter === "mine"} onClick={() => setFilter("mine")}>
          Mine · {totalMine}
        </FilterChip>
      </div>

      {loading && (
        <div style={{ padding: "0 22px 10px", fontSize: 12, color: "var(--ink-mute)" }}>
          Loading tasks…
        </div>
      )}
      {error && (
        <div style={{
          margin: "0 22px 10px", padding: "8px 12px", borderRadius: 10,
          background: "var(--paper-soft)", fontSize: 11, color: "#dc2626", fontWeight: 600,
          display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8,
        }}>
          <span>{error}</span>
          {token && (
            <button onClick={reload} style={retryButton}>Retry</button>
          )}
        </div>
      )}

      <div className="scroll-area" style={{
        flex: 1, overflowX: "auto", overflowY: "hidden",
        display: "flex", gap: 12, padding: "0 22px 40px",
        scrollSnapType: "x mandatory",
      }}>
        {columns.map((col) => {
          const items = tasks[col.id].filter(filterFn);
          return (
            <div key={col.id} style={{
              flex: "0 0 84%", maxWidth: 320,
              display: "flex", flexDirection: "column", gap: 8,
              scrollSnapAlign: "start",
            }}>
              <div style={{
                display: "flex", alignItems: "center", justifyContent: "space-between",
                padding: "0 4px 6px",
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <div style={{
                    width: 8, height: 8, borderRadius: "50%", background: col.color,
                  }} />
                  <span style={{
                    fontSize: 12, fontWeight: 700, letterSpacing: 0.2,
                    textTransform: "uppercase", color: "var(--ink-soft)",
                  }}>{col.label}</span>
                  <span style={{
                    fontSize: 11, color: "var(--ink-mute)", fontWeight: 600,
                    background: "var(--paper-soft)", padding: "2px 7px", borderRadius: 999,
                  }}>{items.length}</span>
                </div>
                <button
                  onClick={() => setComposer(col.id)}
                  style={{
                    background: "transparent", border: "none", color: "var(--ink-mute)",
                    fontSize: 18, padding: 0, lineHeight: 1, width: 22, height: 22,
                    cursor: "pointer",
                  }}>＋</button>
              </div>

              <div className="scroll-area" style={{
                flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 8,
                paddingBottom: 6,
              }}>
                {items.map((task, i) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    col={col}
                    onMove={move}
                    isMine={assigneeId(task) === user.id}
                    index={i}
                  />
                ))}
                {items.length === 0 && (
                  <div style={{
                    padding: "20px 12px", textAlign: "center",
                    color: "var(--ink-mute)", fontSize: 12, fontStyle: "italic",
                    border: "1px dashed var(--line)", borderRadius: 12,
                  }}>
                    {filter === "mine" ? "No tasks here — sweet" : "Empty"}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <Sheet open={composer !== null} onClose={() => setComposer(null)} title="New task">
        <TaskComposer
          onCreate={(title) => create({ title, status: composer })}
          onClose={() => setComposer(null)}
        />
      </Sheet>
    </div>
  );
}

function FilterChip({ on, onClick, children }) {
  return (
    <button onClick={onClick} style={{
      padding: "6px 12px", borderRadius: 999,
      background: on ? "var(--ink)" : "var(--card)",
      color: on ? "var(--paper)" : "var(--ink-soft)",
      border: "1px solid " + (on ? "var(--ink)" : "var(--line)"),
      fontSize: 12, fontWeight: 600,
    }}>{children}</button>
  );
}

function TaskCard({ task, col, onMove, isMine, index }) {
  const tone = TAG_TONES[task.tag] || "default";
  const assignee = assigneeOf(task);
  const prioColor = task.prio === "high" ? "var(--terra)" : task.prio === "med" ? "var(--ochre)" : "var(--ink-mute)";
  return (
    <div className="j-card fade-up" style={{
      padding: 12, animationDelay: `${index * 0.03}s`,
      borderLeft: `3px solid ${prioColor}`,
      borderTopLeftRadius: 18, borderBottomLeftRadius: 18,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8, marginBottom: 8 }}>
        <span style={{
          fontSize: 13, lineHeight: 1.35, fontWeight: 600, color: "var(--ink)",
          flex: 1,
        }}>{task.title}</span>
        {isMine && <div style={{
          width: 6, height: 6, borderRadius: "50%", background: "var(--accent)", marginTop: 6,
        }} />}
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        {task.tag ? <Tag tone={tone}>#{task.tag}</Tag> : <span />}
        {assignee && <Avatar friend={assignee} size={22} />}
      </div>
      <div style={{
        marginTop: 10, paddingTop: 8, borderTop: "0.5px solid var(--line-soft)",
        display: "flex", gap: 6, justifyContent: "space-between",
      }}>
        {col.prev ? (
          <button onClick={() => onMove(task.id, col.id, col.prev)} style={moveBtn}>
            ← back
          </button>
        ) : <div />}
        {col.next ? (
          <button onClick={() => onMove(task.id, col.id, col.next)} style={moveBtn}>
            move →
          </button>
        ) : (
          <span style={{
            fontSize: 10, color: "var(--sage)", fontWeight: 700,
            letterSpacing: 0.3, textTransform: "uppercase",
          }}>✓ shipped</span>
        )}
      </div>
    </div>
  );
}

function TaskComposer({ onCreate, onClose }) {
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const valid = title.trim().length > 0;

  const submit = async () => {
    if (!valid || busy) return;
    setBusy(true);
    setError("");
    try {
      await onCreate(title.trim());
      onClose();
    } catch (err) {
      setError(err.message || "Couldn't create task.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ padding: "0 18px 8px", display: "flex", flexDirection: "column", gap: 12 }}>
      <input
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        onKeyDown={(e) => { if (e.key === "Enter") submit(); }}
        placeholder="What needs doing?"
        maxLength={200}
        style={fieldStyle}
      />
      {error && (
        <div style={{ fontSize: 12, color: "#dc2626", fontWeight: 600 }}>{error}</div>
      )}
      <button
        onClick={submit}
        disabled={!valid || busy}
        style={{
          padding: "14px 18px", borderRadius: 999, border: "none",
          background: valid && !busy ? "var(--accent)" : "var(--line-soft)",
          color: valid && !busy ? "#fbf6e8" : "var(--ink-mute)",
          fontSize: 14, fontWeight: 700, letterSpacing: 0.4,
          cursor: valid && !busy ? "pointer" : "not-allowed",
        }}
      >
        {busy ? "Adding…" : "Add task"}
      </button>
    </div>
  );
}

function assigneeId(task) {
  if (!task.assignee) return null;
  return typeof task.assignee === "object" ? task.assignee.id : task.assignee;
}

function assigneeOf(task) {
  if (!task.assignee) return null;
  return typeof task.assignee === "object" ? task.assignee : findFriend(task.assignee);
}

function groupTasks(rows) {
  const grouped = { todo: [], doing: [], done: [] };
  for (const task of rows) {
    if (grouped[task.status]) grouped[task.status].push(task);
  }
  return grouped;
}

const moveBtn = {
  background: "transparent", border: "none", color: "var(--ink-mute)",
  fontSize: 11, fontWeight: 600, padding: "2px 0",
};

const fieldStyle = {
  width: "100%", boxSizing: "border-box",
  padding: "12px 14px", borderRadius: 14,
  border: "1.5px solid var(--line)", background: "var(--card)",
  color: "var(--ink)", fontFamily: "var(--font-body)", fontSize: 14,
  outline: "none",
};

const retryButton = {
  background: "transparent", border: "none", color: "var(--accent)",
  fontSize: 11, fontWeight: 700, padding: 0, cursor: "pointer",
};
