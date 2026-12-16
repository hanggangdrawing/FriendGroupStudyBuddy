import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppNavBar from "../../components/ui/AppNavBar";
import Avatar from "../../components/ui/Avatar";
import AvatarStack from "../../components/ui/AvatarStack";
import IconButton from "../../components/ui/IconButton";
import Icon from "../../components/ui/Icon";
import Tag from "../../components/ui/Tag";
import Sheet from "../../components/ui/Sheet";
import { SEED_POLLS, FRIENDS } from "../../data/seed";
import { useUser, getStoredToken } from "../../lib/useUser";
import {
  polls as fetchPolls,
  createPoll as createPollApi,
  votePoll as votePollApi,
} from "../../lib/api";

export default function PollsScreen() {
  const user = useUser();
  const navigate = useNavigate();
  const token = getStoredToken();
  const [polls, setPolls] = useState(() => (token ? [] : SEED_POLLS));
  const [loading, setLoading] = useState(Boolean(token));
  const [error, setError] = useState("");
  const [composerOpen, setComposerOpen] = useState(false);

  const reload = () => {
    if (!token) return;
    setLoading(true);
    setError("");
    fetchPolls(token)
      .then((rows) => {
        setPolls(rows);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message || "Couldn't load polls.");
        setLoading(false);
      });
  };

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchPolls(token)
      .then((rows) => {
        if (!active) return;
        setPolls(rows);
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Couldn't load polls.");
        setLoading(false);
      });
    return () => { active = false; };
  }, [token]);

  if (!user) return null;

  const vote = async (pollId, optionId) => {
    if (!token) {
      setPolls((rows) => rows.map((poll) => {
        if (poll.id !== pollId) return poll;
        return {
          ...poll,
          options: poll.options.map((option) => ({
            ...option,
            votes: option.votes
              .filter((voter) => voter.id !== user.id)
              .concat(option.id === optionId ? [user] : []),
          })),
        };
      }));
      return;
    }

    try {
      const updated = await votePollApi(pollId, optionId, token);
      setPolls((rows) => rows.map((poll) => (poll.id === updated.id ? updated : poll)));
      setError("");
    } catch (err) {
      setError(err.message || "Couldn't save vote.");
    }
  };

  const create = async (payload) => {
    if (token) {
      const created = await createPollApi(payload, token);
      setPolls((rows) => [created, ...rows]);
      return;
    }

    const id = `local-${Date.now()}`;
    setPolls((rows) => [{
      id,
      author: user,
      time: "just now",
      question: payload.question,
      options: payload.options.map((label, i) => ({
        id: `${id}-${i}`,
        label,
        votes: [],
      })),
    }, ...rows]);
  };

  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100%", paddingBottom: 40 }}>
      <AppNavBar
        title="Polls"
        subtitle="Decide together — drama-free"
        leading={<IconButton name="back" size={36} onClick={() => navigate("/home")} />}
        trailing={<IconButton name="plus" size={36} onClick={() => setComposerOpen(true)} />}
      />
      <div style={{ display: "flex", flexDirection: "column", gap: 14, padding: "0 22px" }}>
        {loading && <Notice>Loading polls…</Notice>}
        {!loading && error && (
          <Notice>
            {error}
            {token && (
              <button onClick={reload} style={retryButton}>Retry</button>
            )}
          </Notice>
        )}
        {!loading && !error && polls.length === 0 && (
          <Notice>No polls yet. Tap + to ask the cabin.</Notice>
        )}
        {!loading && polls.map((poll) => (
          <PollCard key={poll.id} poll={poll} user={user} onVote={vote} />
        ))}
      </div>

      <Sheet open={composerOpen} onClose={() => setComposerOpen(false)} title="New poll">
        <PollComposer onCreate={create} onClose={() => setComposerOpen(false)} />
      </Sheet>
    </div>
  );
}

function Notice({ children }) {
  return (
    <div className="j-card" style={{
      padding: 20, textAlign: "center", fontSize: 13,
      color: "var(--ink-mute)", lineHeight: 1.5,
    }}>
      {children}
    </div>
  );
}

function PollCard({ poll, user, onVote }) {
  const author = poll.author;
  const total = poll.options.reduce((s, o) => s + o.votes.length, 0);
  const myVote = poll.options.find((o) => o.votes.some((v) => v.id === user.id));
  const closed = poll.closesIn === "Closed";

  return (
    <div className="j-card fade-up" style={{ padding: 18 }}>
      <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 12 }}>
        <Avatar friend={author} size={28} />
        <div style={{ flex: 1, display: "flex", flexDirection: "column", lineHeight: 1.1 }}>
          <span style={{ fontSize: 13, fontWeight: 600 }}>{author.name}</span>
          <span style={{ fontSize: 11, color: "var(--ink-mute)" }}>
            asked · {poll.time || timeAgo(poll.created_at)}
          </span>
        </div>
        <Tag tone={closed ? "default" : "terra"}>{poll.closesIn || "Live"}</Tag>
      </div>

      <div style={{
        fontFamily: "var(--font-display)", fontWeight: 700,
        fontSize: 22, color: "var(--ink)", lineHeight: 1.15, marginBottom: 14,
      }}>{poll.question}</div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {poll.options.map((o) => {
          const pct = total ? Math.round(o.votes.length / total * 100) : 0;
          const isMine = myVote?.id === o.id;
          return (
            <button
              key={o.id}
              onClick={() => !closed && onVote(poll.id, o.id)}
              disabled={closed}
              style={{
                position: "relative", padding: "10px 14px", borderRadius: 12,
                background: "var(--paper-soft)",
                border: isMine ? "1.5px solid var(--accent)" : "1px solid var(--line-soft)",
                textAlign: "left", overflow: "hidden", cursor: closed ? "default" : "pointer",
              }}
            >
              <div style={{
                position: "absolute", inset: 0, width: `${pct}%`,
                background: isMine ? "var(--tint-strong)" : "var(--tint-sage)",
                transition: "width 0.3s",
              }} />
              <div style={{
                position: "relative", display: "flex", justifyContent: "space-between", alignItems: "center",
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {isMine && (
                    <div style={{
                      width: 16, height: 16, borderRadius: "50%",
                      background: "var(--accent)", display: "inline-flex",
                      alignItems: "center", justifyContent: "center",
                    }}>
                      <Icon name="check" size={11} stroke="#fff" strokeWidth="3" />
                    </div>
                  )}
                  <span style={{
                    fontSize: 14, color: "var(--ink)",
                    fontWeight: isMine ? 600 : 500,
                  }}>{o.label}</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {o.votes.length > 0 && <AvatarStack ids={o.votes} size={18} max={3} />}
                  <span style={{
                    fontSize: 12, color: "var(--ink-mute)", fontWeight: 600,
                    minWidth: 32, textAlign: "right",
                  }}>{pct}%</span>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      <div style={{
        marginTop: 12, paddingTop: 10, borderTop: "0.5px solid var(--line-soft)",
        display: "flex", justifyContent: "space-between", alignItems: "center",
      }}>
        <span style={{ fontSize: 11, color: "var(--ink-mute)" }}>
          {total} votes · {total > 0 ? Math.round(total / FRIENDS.length * 100) : 0}% of the cabin
        </span>
        <button style={{
          background: "transparent", border: "none", color: "var(--accent)",
          fontSize: 12, fontWeight: 600, padding: 0,
        }}>See discussion →</button>
      </div>
    </div>
  );
}

function PollComposer({ onCreate, onClose }) {
  const [question, setQuestion] = useState("");
  const [optionsText, setOptionsText] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const options = optionsText.split("\n").map((s) => s.trim()).filter(Boolean);
  const unique = new Set(options.map((o) => o.toLowerCase())).size === options.length;
  const valid = question.trim().length > 0 && options.length >= 2 && options.length <= 10 && unique;

  const submit = async () => {
    if (!valid || busy) return;
    setBusy(true);
    setError("");
    try {
      await onCreate({ question: question.trim(), options });
      onClose();
    } catch (err) {
      setError(err.message || "Couldn't create poll.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ padding: "0 18px 8px", display: "flex", flexDirection: "column", gap: 12 }}>
      <input
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="What should we decide?"
        maxLength={200}
        style={fieldStyle}
      />
      <textarea
        value={optionsText}
        onChange={(e) => setOptionsText(e.target.value)}
        placeholder={"One option per line\nMath\nVerbal\nAnalytical"}
        rows={4}
        style={{ ...fieldStyle, resize: "vertical", minHeight: 110 }}
      />
      <div style={{ fontSize: 11, color: "var(--ink-mute)", lineHeight: 1.4 }}>
        Add at least two unique options, one per line.
      </div>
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
        {busy ? "Creating…" : "Create poll"}
      </button>
    </div>
  );
}

function timeAgo(iso) {
  if (!iso) return "just now";
  const hasZone = /[zZ]$|[+-]\d\d:\d\d$/.test(iso);
  const seconds = Math.max(0, Math.floor((Date.now() - new Date(hasZone ? iso : `${iso}Z`).getTime()) / 1000));
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

const fieldStyle = {
  width: "100%", boxSizing: "border-box",
  padding: "12px 14px", borderRadius: 14,
  border: "1.5px solid var(--line)", background: "var(--card)",
  color: "var(--ink)", fontFamily: "var(--font-body)", fontSize: 14,
  outline: "none",
};

const retryButton = {
  display: "block", margin: "10px auto 0",
  background: "transparent", border: "none",
  color: "var(--accent)", fontSize: 12, fontWeight: 700, cursor: "pointer",
};
