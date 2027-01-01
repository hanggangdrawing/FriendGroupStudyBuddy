import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import AppNavBar from "../../components/ui/AppNavBar";
import Avatar from "../../components/ui/Avatar";
import IconButton from "../../components/ui/IconButton";
import Icon from "../../components/ui/Icon";
import Tag from "../../components/ui/Tag";
import SectionHead from "../../components/ui/SectionHead";
import Sheet from "../../components/ui/Sheet";
import { POSTS, STUDYING_NOW, SEED_POLLS, findFriend } from "../../data/seed";
import { useUser, getStoredToken } from "../../lib/useUser";
import {
  polls as fetchPolls,
  votePoll as votePollApi,
  posts as fetchPosts,
  createPost as createPostApi,
  reactPost as reactPostApi,
} from "../../lib/api";

const REACTION_OPTIONS = ["🔥", "📚", "✅", "❤️"];

export default function HomeScreen() {
  const user = useUser();
  const navigate = useNavigate();
  const token = getStoredToken();
  const [posts, setPosts] = useState(() => (token ? [] : POSTS));
  const [postsLoading, setPostsLoading] = useState(Boolean(token));
  const [postsError, setPostsError] = useState("");
  const [composerOpen, setComposerOpen] = useState(false);
  const seedPoll = SEED_POLLS.find((p) => p.closesIn === "Closes today") || SEED_POLLS[0];
  const [livePoll, setLivePoll] = useState(token ? null : seedPoll);
  const [pollError, setPollError] = useState("");
  const today = new Date();
  const dateStr = today.toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" });

  useEffect(() => {
    if (!token) return;
    fetchPolls(token)
      .then((rows) => setLivePoll(rows[0] || null))
      .catch(() => {});
  }, [token]);

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchPosts(token)
      .then((rows) => {
        if (!active) return;
        setPosts(rows);
        setPostsLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setPostsError(err.message || "Couldn't load timeline.");
        setPostsLoading(false);
      });
    return () => { active = false; };
  }, [token]);

  const reloadPosts = () => {
    if (!token) return;
    setPostsLoading(true);
    setPostsError("");
    fetchPosts(token)
      .then((rows) => {
        setPosts(rows);
        setPostsLoading(false);
      })
      .catch((err) => {
        setPostsError(err.message || "Couldn't load timeline.");
        setPostsLoading(false);
      });
  };

  const vote = async (pollId, optionId) => {
    if (!livePoll) return;
    if (!token) {
      setLivePoll((poll) => poll && poll.id === pollId ? {
        ...poll,
        options: poll.options.map((option) => ({
          ...option,
          votes: option.votes
            .filter((voter) => voter.id !== user.id)
            .concat(option.id === optionId ? [user] : []),
        })),
      } : poll);
      return;
    }
    try {
      const updated = await votePollApi(pollId, optionId, token);
      setLivePoll(updated);
      setPollError("");
    } catch (err) {
      setPollError(err.message || "Couldn't save vote.");
    }
  };

  const react = async (postId, emoji) => {
    if (!token) {
      setPosts((arr) => arr.map((p) => {
        if (p.id !== postId) return p;
        const reactions = { ...(p.reactions || {}) };
        const mine = p.my_reactions || [];
        const has = mine.includes(emoji);
        if (has) {
          reactions[emoji] = (reactions[emoji] || 1) - 1;
          if (reactions[emoji] <= 0) delete reactions[emoji];
        } else {
          reactions[emoji] = (reactions[emoji] || 0) + 1;
        }
        return {
          ...p,
          reactions,
          my_reactions: has ? mine.filter((e) => e !== emoji) : [...mine, emoji],
        };
      }));
      return;
    }
    try {
      const updated = await reactPostApi(postId, emoji, token);
      setPosts((arr) => arr.map((p) => (p.id === updated.id ? updated : p)));
      setPostsError("");
    } catch (err) {
      setPostsError(err.message || "Couldn't save reaction.");
    }
  };

  const create = async (payload) => {
    if (token) {
      const created = await createPostApi(payload, token);
      setPosts((arr) => [created, ...arr]);
      return;
    }
    const id = `local-${Date.now()}`;
    setPosts((arr) => [{
      id,
      author: user,
      time: "just now",
      title: payload.title,
      body: payload.body,
      reactions: {},
      my_reactions: [],
      comments: 0,
    }, ...arr]);
  };

  if (!user) return null;

  const totalVotes = livePoll
    ? livePoll.options.reduce((s, x) => s + x.votes.length, 0)
    : 0;

  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100%" }}>
      <AppNavBar
        title={`Hi, ${user.name}.`}
        subtitle={dateStr}
        leading={
          <div style={{
            display: "flex", alignItems: "center", gap: 6,
            fontSize: 11, fontWeight: 600, letterSpacing: 0.18, textTransform: "uppercase",
            color: "var(--ink-mute)",
          }}>
            <Icon name="leaf" size={14} stroke="var(--sage)" />
            <span>Day 14 streak</span>
          </div>
        }
        trailing={<IconButton name="bell" badge={2} />}
      />

      <div style={{ padding: "0 22px 8px" }}>
        <div className="j-card" style={{ padding: "14px 16px", position: "relative" }}>
          <div className="tape" style={{ top: -8, left: 22 }} />
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <div style={{ display: "flex", flexDirection: "column" }}>
              <span className="hand" style={{ fontSize: 18, color: "var(--accent)", lineHeight: 1 }}>studying now</span>
              <span style={{ fontSize: 11, color: "var(--ink-mute)", marginTop: 2 }}>
                {STUDYING_NOW.length} people · pomodoro in progress
              </span>
            </div>
            <button onClick={() => navigate("/timer")} style={{
              background: "var(--ink)", color: "var(--paper-soft)",
              border: "none", borderRadius: 999, padding: "8px 14px",
              fontSize: 12, fontWeight: 600, display: "flex", alignItems: "center", gap: 6,
            }}>
              <Icon name="play" size={11} />
              Join
            </button>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            {STUDYING_NOW.slice(0, 5).map((s) => (
              <div key={s.id} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4, flex: 1 }}>
                <Avatar friend={s.id} size={32} status="studying" />
                <span style={{ fontSize: 10, color: "var(--ink-mute)", fontWeight: 500 }}>{s.minLeft}m</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {livePoll && (
        <div style={{ padding: "12px 22px 0" }}>
          <div className="j-card" style={{
            padding: 16, background: "var(--paper-soft)",
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
              <Tag tone="terra">
                {livePoll.closesIn ? `Live poll · ${livePoll.closesIn.toLowerCase()}` : "Live poll"}
              </Tag>
              <span style={{ fontSize: 11, color: "var(--ink-mute)" }}>{totalVotes} votes</span>
            </div>
            <div style={{
              fontFamily: "var(--font-display)", fontWeight: 700,
              fontSize: 22, color: "var(--ink)", lineHeight: 1.15, marginBottom: 10,
            }}>{livePoll.question}</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {livePoll.options.slice(0, 2).map((o) => {
                const pct = totalVotes ? Math.round(o.votes.length / totalVotes * 100) : 0;
                const isMine = o.votes.some((voter) => voter.id === user.id);
                return (
                  <button
                    key={o.id}
                    onClick={() => vote(livePoll.id, o.id)}
                    style={{
                      position: "relative", padding: "8px 12px", background: "var(--card)",
                      borderRadius: 10, overflow: "hidden", textAlign: "left", width: "100%",
                      border: isMine ? "1.5px solid var(--accent)" : "1px solid transparent",
                      cursor: "pointer",
                    }}
                  >
                    <div style={{
                      position: "absolute", inset: 0, width: `${pct}%`,
                      background: "var(--tint-sage)",
                    }} />
                    <div style={{
                      position: "relative", display: "flex", justifyContent: "space-between",
                      fontSize: 13, color: "var(--ink)",
                    }}>
                      <span>{o.label}</span>
                      <span style={{ color: "var(--ink-mute)", fontWeight: 600 }}>{pct}%</span>
                    </div>
                  </button>
                );
              })}
            </div>
            {pollError && (
              <div style={{ fontSize: 11, color: "#dc2626", marginTop: 8 }}>{pollError}</div>
            )}
            <button onClick={() => navigate("/polls")} style={{
              marginTop: 10, background: "transparent", border: "none", padding: 0,
              color: "var(--accent)", fontSize: 12, fontWeight: 600, cursor: "pointer",
            }}>
              View all polls →
            </button>
          </div>
        </div>
      )}

      <SectionHead action={{ label: "New post", onClick: () => setComposerOpen(true) }}>
        Timeline
      </SectionHead>

      <div style={{ display: "flex", flexDirection: "column", gap: 12, padding: "0 22px" }}>
        {postsLoading && <Notice>Loading timeline…</Notice>}
        {!postsLoading && postsError && (
          <Notice>
            {postsError}
            {token && (
              <button onClick={reloadPosts} style={retryButton}>Retry</button>
            )}
          </Notice>
        )}
        {!postsLoading && !postsError && posts.length === 0 && (
          <Notice>No posts yet. Tap New post to share an update.</Notice>
        )}
        {!postsLoading && posts.map((p, i) => <PostCard key={p.id} post={p} onReact={react} index={i} />)}
      </div>

      <Sheet open={composerOpen} onClose={() => setComposerOpen(false)} title="New post">
        <PostComposer onCreate={create} onClose={() => setComposerOpen(false)} />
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

function PostCard({ post, onReact, index }) {
  const author = typeof post.author === "string" ? findFriend(post.author) : post.author;
  const time = post.time || timeAgo(post.created_at);
  const reactions = post.reactions || {};
  const mine = post.my_reactions || [];
  const emojis = [...new Set([...REACTION_OPTIONS, ...Object.keys(reactions)])];
  const tags = {
    code: { tone: "sage", label: "code" },
    flashcards: { tone: "ochre", label: "flashcards" },
    results: { tone: "terra", label: "results" },
  };
  const tag = post.tag ? tags[post.tag] : null;
  return (
    <div className="j-card fade-up" style={{
      padding: 18, animationDelay: `${index * 0.04}s`,
    }}>
      <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 12 }}>
        <Avatar friend={author} size={36} />
        <div style={{ flex: 1, display: "flex", flexDirection: "column" }}>
          <span style={{ fontSize: 14, fontWeight: 600, color: "var(--ink)" }}>{author.name}</span>
          <span style={{ fontSize: 11, color: "var(--ink-mute)" }}>{author.role} · {time}</span>
        </div>
        {tag && <Tag tone={tag.tone}>#{tag.label}</Tag>}
      </div>

      <div style={{
        fontFamily: "var(--font-display)", fontWeight: 700,
        fontSize: 22, lineHeight: 1.15, color: "var(--ink)", marginBottom: 8,
        letterSpacing: -0.01,
      }}>{post.title}</div>

      <div style={{
        fontSize: 14, lineHeight: 1.5, color: "var(--ink-soft)", marginBottom: 14,
      }}>{post.body}</div>

      <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
        {emojis.map((emoji) => {
          const count = reactions[emoji] || 0;
          const active = mine.includes(emoji);
          return (
            <button key={emoji} onClick={() => onReact(post.id, emoji)} style={{
              display: "inline-flex", alignItems: "center", gap: 4,
              padding: "5px 10px", borderRadius: 999,
              background: active ? "var(--tint-sage)" : "var(--paper-soft)",
              border: active ? "1px solid var(--accent)" : "1px solid var(--line-soft)",
              fontSize: 12, color: "var(--ink-soft)", fontWeight: 500,
            }}>
              <span>{emoji}</span>
              {count > 0 && <span>{count}</span>}
            </button>
          );
        })}
        <div style={{ flex: 1 }} />
        <button style={{
          display: "inline-flex", alignItems: "center", gap: 5,
          padding: "5px 10px", borderRadius: 999,
          background: "transparent", border: "none",
          fontSize: 12, color: "var(--ink-mute)", fontWeight: 500,
        }}>
          <Icon name="reply" size={13} />
          {post.comments ?? 0}
        </button>
      </div>
    </div>
  );
}

function PostComposer({ onCreate, onClose }) {
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const valid = title.trim().length > 0 && body.trim().length > 0;

  const submit = async () => {
    if (!valid || busy) return;
    setBusy(true);
    setError("");
    try {
      await onCreate({ title: title.trim(), body: body.trim() });
      onClose();
    } catch (err) {
      setError(err.message || "Couldn't create post.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ padding: "0 18px 8px", display: "flex", flexDirection: "column", gap: 12 }}>
      <input
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="What's the update?"
        maxLength={200}
        style={fieldStyle}
      />
      <textarea
        value={body}
        onChange={(e) => setBody(e.target.value)}
        placeholder="Share it with the cabin…"
        rows={4}
        maxLength={2000}
        style={{ ...fieldStyle, resize: "vertical", minHeight: 110 }}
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
        {busy ? "Posting…" : "Post to timeline"}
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
