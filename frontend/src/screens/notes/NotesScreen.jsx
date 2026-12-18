import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import AppNavBar from "../../components/ui/AppNavBar";
import Avatar from "../../components/ui/Avatar";
import IconButton from "../../components/ui/IconButton";
import Icon from "../../components/ui/Icon";
import { NOTES, findFriend } from "../../data/seed";
import { useUser, getStoredToken } from "../../lib/useUser";
import { notes as fetchNotes, createNote, updateNote } from "../../lib/api";

export default function NotesScreen() {
  const user = useUser();
  const token = getStoredToken();
  const navigate = useNavigate();
  const [notes, setNotes] = useState(() => (token ? [] : NOTES));
  const [open, setOpen] = useState(null);
  const [editor, setEditor] = useState(null);
  const [loading, setLoading] = useState(Boolean(token));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchNotes(token)
      .then((rows) => {
        if (!active) return;
        setNotes(rows);
        setError("");
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Couldn't load notes.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  if (!user) return null;

  const startNew = () => {
    setError("");
    setEditor({ id: null, title: "", body: "", pinned: false });
  };

  const startEdit = (note) => {
    setError("");
    setEditor({ id: note.id, title: note.title, body: note.body, pinned: Boolean(note.pinned) });
  };

  const save = async () => {
    if (!editor || saving) return;
    const title = editor.title.trim();
    const body = editor.body.trim();
    if (!title || !body) return;

    const payload = { title, body, pinned: editor.pinned };
    setSaving(true);

    if (!token) {
      const label = "Edited just now";
      if (editor.id == null) {
        const note = { id: `n${Date.now()}`, ...payload, author: user, edited: label };
        setNotes((prev) => sortNotes([note, ...prev]));
        setOpen(note);
      } else {
        setNotes((prev) => sortNotes(prev.map((n) =>
          n.id === editor.id ? { ...n, ...payload, edited: label } : n
        )));
        setOpen((prev) => prev && prev.id === editor.id ? { ...prev, ...payload, edited: label } : prev);
      }
      setEditor(null);
      setSaving(false);
      return;
    }

    try {
      if (editor.id == null) {
        const created = await createNote(payload, token);
        setNotes((prev) => sortNotes([created, ...prev]));
        setOpen(created);
      } else {
        const updated = await updateNote(editor.id, payload, token);
        setNotes((prev) => sortNotes(prev.map((n) => n.id === updated.id ? updated : n)));
        setOpen((prev) => prev && prev.id === updated.id ? updated : prev);
      }
      setError("");
      setEditor(null);
    } catch (err) {
      setError(err.message || "Couldn't save note.");
    } finally {
      setSaving(false);
    }
  };

  if (editor) {
    return (
      <NoteEditor
        draft={editor}
        setDraft={setEditor}
        onCancel={() => { setEditor(null); setError(""); }}
        onSave={save}
        saving={saving}
        error={error}
      />
    );
  }

  if (open) {
    return (
      <NoteDetail
        note={open}
        canEdit={open.author.id === user.id}
        onEdit={() => startEdit(open)}
        onBack={() => setOpen(null)}
      />
    );
  }

  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100%", paddingBottom: 40 }}>
      <AppNavBar
        title="Notes"
        subtitle="Markdown · synced across the cabin"
        leading={<IconButton name="back" size={36} onClick={() => navigate("/study")} />}
        trailing={<IconButton name="plus" onClick={startNew} />}
      />
      <div style={{ padding: "0 22px", display: "flex", flexDirection: "column", gap: 12 }}>
        {loading && (
          <div style={{ fontSize: 12, color: "var(--ink-mute)", padding: "12px 0" }}>
            Loading notes…
          </div>
        )}
        {error && (
          <div style={{
            padding: "8px 12px", borderRadius: 10, background: "var(--paper-soft)",
            fontSize: 11, color: "#dc2626", fontWeight: 600,
          }}>{error}</div>
        )}
        {!loading && !error && notes.length === 0 && (
          <div style={{ fontSize: 13, color: "var(--ink-mute)", padding: "12px 0" }}>
            No notes yet. Tap + to write the first one.
          </div>
        )}
        {notes.map((n, i) => {
          const author = authorOf(n);
          return (
            <button key={n.id} onClick={() => setOpen(n)} className="j-card fade-up" style={{
              animationDelay: `${i * 0.04}s`,
              padding: 18, textAlign: "left", border: "0.5px solid var(--card-edge)",
              display: "flex", flexDirection: "column", gap: 8,
            }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                {n.pinned && <Icon name="pin" size={14} stroke="var(--accent)" />}
                <span style={{
                  fontFamily: "var(--font-display)", fontWeight: 700,
                  fontSize: 20, color: "var(--ink)", lineHeight: 1.1, letterSpacing: -0.01,
                }}>{n.title}</span>
              </div>
              <div style={{
                fontSize: 13, color: "var(--ink-soft)", lineHeight: 1.5,
                display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical",
                overflow: "hidden",
              }}>{n.body.replace(/[#\-*[\]]/g, "").trim().slice(0, 140)}…</div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
                <Avatar friend={author} size={18} />
                <span style={{ fontSize: 11, color: "var(--ink-mute)" }}>
                  {author.name} · {editedLabel(n)}
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

function NoteEditor({ draft, setDraft, onCancel, onSave, saving, error }) {
  const canSave = Boolean(draft.title.trim() && draft.body.trim()) && !saving;
  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100vh", paddingBottom: 40 }}>
      <div style={{ padding: "62px 18px 8px", display: "flex", alignItems: "center", gap: 10 }}>
        <IconButton name="back" size={36} onClick={onCancel} />
        <div style={{ flex: 1, fontSize: 16, fontWeight: 700, color: "var(--ink)" }}>
          {draft.id == null ? "New note" : "Edit note"}
        </div>
        <button onClick={onSave} disabled={!canSave} style={{
          padding: "8px 16px", borderRadius: 999, border: "none",
          background: canSave ? "var(--accent)" : "var(--paper-soft)",
          color: canSave ? "#fbf6e8" : "var(--ink-mute)",
          fontSize: 12, fontWeight: 700,
        }}>{saving ? "Saving…" : "Save"}</button>
      </div>

      <div style={{ padding: "8px 22px 24px", display: "flex", flexDirection: "column", gap: 12 }}>
        <input
          value={draft.title}
          onChange={(e) => setDraft({ ...draft, title: e.target.value })}
          placeholder="Note title"
          style={{
            border: "none", borderBottom: "0.5px solid var(--line-soft)",
            background: "transparent", outline: "none", padding: "8px 0",
            fontFamily: "var(--font-display)", fontWeight: 700,
            fontSize: 28, color: "var(--ink)",
          }}
        />
        <button
          onClick={() => setDraft({ ...draft, pinned: !draft.pinned })}
          style={{
            alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 6,
            padding: "6px 10px", borderRadius: 999, border: "none",
            background: "var(--paper-soft)", color: "var(--ink-soft)",
            fontSize: 11, fontWeight: 600,
          }}
        >
          <Icon name="pin" size={13} stroke={draft.pinned ? "var(--accent)" : "var(--ink-mute)"} />
          {draft.pinned ? "Pinned" : "Pin note"}
        </button>
        <textarea
          value={draft.body}
          onChange={(e) => setDraft({ ...draft, body: e.target.value })}
          placeholder="Write in Markdown…"
          rows={14}
          style={{
            width: "100%", resize: "vertical", border: "0.5px solid var(--card-edge)",
            borderRadius: 14, background: "var(--card)", padding: "14px 16px",
            outline: "none", fontFamily: "var(--font-body)", fontSize: 14,
            lineHeight: 1.55, color: "var(--ink)",
          }}
        />
        {error && (
          <div style={{
            padding: "8px 12px", borderRadius: 10, background: "var(--paper-soft)",
            fontSize: 11, color: "#dc2626", fontWeight: 600,
          }}>{error}</div>
        )}
      </div>
    </div>
  );
}

function NoteDetail({ note, canEdit, onEdit, onBack }) {
  const author = authorOf(note);
  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100%", paddingBottom: 40 }}>
      <div style={{ padding: "62px 18px 8px", display: "flex", alignItems: "center", gap: 10 }}>
        <IconButton name="back" size={36} onClick={onBack} />
        <div style={{ flex: 1 }} />
        {canEdit && <IconButton name="edit" size={36} onClick={onEdit} />}
      </div>
      <div style={{ padding: "8px 24px 24px", display: "flex", flexDirection: "column", gap: 10 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <Avatar friend={author} size={22} />
          <span style={{ fontSize: 12, color: "var(--ink-mute)" }}>
            {author.name} · {editedLabel(note)}
          </span>
        </div>
        <div className="display" style={{
          fontSize: 34, color: "var(--ink)", lineHeight: 1.05,
        }}>{note.title}</div>
      </div>
      <div className="j-card" style={{
        margin: "0 18px", padding: "8px 18px", position: "relative",
      }}>
        <div className="ruled" style={{
          padding: "12px 4px", fontSize: 14, lineHeight: 1.55,
          color: "var(--ink)", whiteSpace: "pre-wrap",
          fontFamily: "var(--font-body)",
        }}>
          {note.body.split("\n").map((line, i) => {
            if (line.startsWith("## ")) {
              return <div key={i} style={{
                fontFamily: "var(--font-display)", fontWeight: 700, fontSize: 20,
                color: "var(--ink)", margin: "10px 0 4px",
              }}>{line.slice(3)}</div>;
            }
            if (line.startsWith("- [ ] ")) {
              return <div key={i} style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <div style={{ width: 14, height: 14, border: "1.5px solid var(--ink-mute)", borderRadius: 3 }} />
                <span>{line.slice(6)}</span>
              </div>;
            }
            if (line.startsWith("- [x] ")) {
              return <div key={i} style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <div style={{
                  width: 14, height: 14, background: "var(--sage)", borderRadius: 3,
                  display: "inline-flex", alignItems: "center", justifyContent: "center",
                }}>
                  <Icon name="check" size={10} stroke="#fff" strokeWidth="3" />
                </div>
                <span style={{ textDecoration: "line-through", color: "var(--ink-mute)" }}>{line.slice(6)}</span>
              </div>;
            }
            if (line.startsWith("- ")) {
              return <div key={i} style={{ display: "flex", gap: 8 }}>
                <span style={{ color: "var(--accent)" }}>•</span><span>{line.slice(2)}</span>
              </div>;
            }
            if (/^\d+\. /.test(line)) {
              return <div key={i} style={{ display: "flex", gap: 8 }}>
                <span style={{ color: "var(--accent)", fontWeight: 600, minWidth: 18 }}>
                  {line.match(/^(\d+)\./)[1]}.
                </span>
                <span>{line.replace(/^\d+\. /, "")}</span>
              </div>;
            }
            return <div key={i}>{line || " "}</div>;
          })}
        </div>
      </div>
    </div>
  );
}

function authorOf(note) {
  return note.author && typeof note.author === "object" ? note.author : findFriend(note.author);
}

function editedLabel(note) {
  if (note.edited) return note.edited;
  if (!note.updated_at) return "";
  const hasZone = /[zZ]$|[+-]\d\d:\d\d$/.test(note.updated_at);
  return `Edited ${new Date(hasZone ? note.updated_at : `${note.updated_at}Z`).toLocaleDateString(
    undefined, { month: "short", day: "numeric" }
  )}`;
}

function sortNotes(rows) {
  return [...rows].sort((a, b) => {
    if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
    return String(b.updated_at || "").localeCompare(String(a.updated_at || ""));
  });
}
