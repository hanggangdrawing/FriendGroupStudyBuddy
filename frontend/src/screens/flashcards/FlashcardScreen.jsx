import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import IconButton from "../../components/ui/IconButton";
import Icon from "../../components/ui/Icon";
import { findDeck, findFriend, DECKS } from "../../data/seed";
import { getStoredToken } from "../../lib/useUser";
import { deck as fetchDeck, addCard, setCardProgress, resetDeckProgress } from "../../lib/api";

export default function FlashcardScreen() {
  const { id } = useParams();
  const navigate = useNavigate();
  const token = getStoredToken();
  const [deck, setDeck] = useState(() => (token ? null : findDeck(id)));
  const [idx, setIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [loading, setLoading] = useState(Boolean(token));
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(null);
  const [savingCard, setSavingCard] = useState(false);
  const [startingOver, setStartingOver] = useState(false);

  useEffect(() => {
    if (!token) return;
    let active = true;
    fetchDeck(id, token)
      .then((row) => {
        if (!active) return;
        setDeck(row);
        setIdx(0);
        setFlipped(false);
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Couldn't load deck.");
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id, token]);

  if (loading) return <MessageScreen text="Loading deck…" onBack={() => navigate("/study")} />;
  if (!deck) return <MessageScreen text={error || "Deck not found."} onBack={() => navigate("/study")} />;

  const cards = deck.cards;
  const card = cards[idx];
  const isLast = idx === cards.length - 1;
  const knownCount = cards.filter((c) => c.known).length;
  const owner = typeof deck.owner === "object" ? deck.owner : findFriend(deck.owner);

  const updateKnown = (cardId, known) => {
    setDeck((prev) => {
      const next = {
        ...prev,
        cards: prev.cards.map((c) => c.id === cardId ? { ...c, known } : c),
      };
      if (!token) {
        const stored = DECKS.find((d) => d.id === next.id);
        if (stored) Object.assign(stored, next);
      }
      return next;
    });
    if (token) {
      setCardProgress(deck.id, cardId, known, token).catch((err) => {
        setError(err.message || "Couldn't save progress.");
      });
    }
  };

  const next = (known) => {
    if (!card) return;
    updateKnown(card.id, known);
    setFlipped(false);
    if (!isLast) setTimeout(() => setIdx((i) => i + 1), 140);
  };

  const reset = () => {
    setIdx(0);
    setFlipped(false);
  };

  // Unlike "Done" (which only goes back to card 1), this also clears your marks.
  const startOver = async () => {
    if (startingOver) return;
    setError("");
    setStartingOver(true);
    try {
      if (token) await resetDeckProgress(deck.id, token);
      setDeck((prev) => {
        const next = { ...prev, cards: prev.cards.map((c) => ({ ...c, known: false })) };
        if (!token) {
          const stored = DECKS.find((d) => d.id === next.id);
          if (stored) Object.assign(stored, next);
        }
        return next;
      });
      reset();
    } catch (err) {
      setError(err.message || "Couldn't start over.");
    } finally {
      setStartingOver(false);
    }
  };

  const startAdd = () => {
    setError("");
    setAdding({ question: "", answer: "" });
  };

  const saveCard = async () => {
    if (!adding || savingCard) return;
    const question = adding.question.trim();
    const answer = adding.answer.trim();
    if (!question || !answer) return;

    setSavingCard(true);
    if (!token) {
      const created = { id: `${deck.id}-c${Date.now()}`, question, answer, known: false };
      setDeck((prev) => {
        const next = { ...prev, cards: [...prev.cards, created] };
        const stored = DECKS.find((d) => d.id === next.id);
        if (stored) Object.assign(stored, next);
        return next;
      });
      setAdding(null);
      setSavingCard(false);
      return;
    }

    try {
      const created = await addCard(deck.id, { question, answer }, token);
      setDeck((prev) => ({ ...prev, cards: [...prev.cards, { ...created, known: false }] }));
      setAdding(null);
      setError("");
    } catch (err) {
      setError(err.message || "Couldn't add card.");
    } finally {
      setSavingCard(false);
    }
  };

  if (adding) {
    return (
      <AddCardScreen
        draft={adding}
        setDraft={setAdding}
        onCancel={() => { setAdding(null); setError(""); }}
        onSave={saveCard}
        saving={savingCard}
        error={error}
      />
    );
  }

  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <div style={{
        padding: "62px 18px 8px", display: "flex", alignItems: "center", gap: 12,
      }}>
        <IconButton name="back" size={36} onClick={() => navigate("/study")} />
        <div style={{ flex: 1, lineHeight: 1.1 }}>
          <div style={{
            fontFamily: "var(--font-display)", fontWeight: 700,
            fontSize: 18, color: "var(--ink)",
          }}>{deck.title}</div>
          <div style={{ fontSize: 11, color: "var(--ink-mute)" }}>
            {cards.length ? `${idx + 1} of ${cards.length}` : "No cards yet"}
          </div>
        </div>
        <IconButton name="plus" size={36} onClick={startAdd} />
      </div>

      {error && (
        <div style={{
          margin: "0 22px 8px", padding: "8px 12px", borderRadius: 10,
          background: "var(--paper-soft)", fontSize: 11, color: "#dc2626", fontWeight: 600,
        }}>{error}</div>
      )}

      {cards.length > 0 && (
        <div style={{ padding: "0 22px 8px" }}>
          <div style={{ height: 4, background: "var(--line-soft)", borderRadius: 2, overflow: "hidden" }}>
            <div style={{
              height: "100%", width: `${((idx + (flipped ? 1 : 0)) / cards.length) * 100}%`,
              background: deck.color, transition: "width 0.3s",
            }} />
          </div>
        </div>
      )}

      <div style={{
        flex: 1, padding: "16px 22px 22px",
        display: "flex", flexDirection: "column", alignItems: "stretch", justifyContent: "center",
      }}>
        {cards.length === 0 ? (
          <div style={{ textAlign: "center", display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ fontFamily: "var(--font-display)", fontSize: 24, color: "var(--ink)" }}>
              No cards yet
            </div>
            <div style={{ fontSize: 13, color: "var(--ink-mute)" }}>
              Add the first question and answer to start studying.
            </div>
            <button onClick={startAdd} className="btn btn-accent" style={{ padding: "14px 18px" }}>
              <Icon name="plus" size={16} /> Add first card
            </button>
          </div>
        ) : (
          <>
            <div className="flip-scene">
              <div
                className={"flip-card" + (flipped ? " is-flipped" : "")}
                onClick={() => setFlipped((f) => !f)}
              >
                <CardFace deck={deck} owner={owner} text={card.question} side="front" />
                <CardFace deck={deck} owner={owner} text={card.answer} side="back" />
              </div>
            </div>
            <div style={{
              textAlign: "center", marginTop: 14,
              fontSize: 12, color: "var(--ink-mute)", letterSpacing: 0.2,
            }}>
              {flipped ? "Tap to flip back" : "Tap card to reveal"}
            </div>
          </>
        )}
      </div>

      <div style={{ padding: "0 22px 32px", display: "flex", gap: 10 }}>
        {cards.length === 0 ? (
          <button onClick={startAdd} className="btn btn-accent" style={{ flex: 1, padding: "14px 18px" }}>
            <Icon name="plus" size={16} /> Add card
          </button>
        ) : !isLast || flipped ? (
          <>
            <button onClick={() => next(false)} className="btn" style={{
              flex: 1, background: "var(--paper-soft)", color: "var(--ink)",
              border: "1px solid var(--line)", padding: "14px 18px",
            }}>
              <Icon name="x" size={16} /> Again
            </button>
            <button onClick={() => next(true)} className="btn btn-primary" style={{
              flex: 1, padding: "14px 18px", background: "var(--sage)",
            }}>
              <Icon name="check" size={16} /> Got it
            </button>
          </>
        ) : (
          <>
            <button onClick={startOver} disabled={startingOver} className="btn" style={{
              flex: 1, background: "var(--paper-soft)", color: "var(--ink)",
              border: "1px solid var(--line)", padding: "14px 18px",
              opacity: startingOver ? 0.6 : 1,
            }}>
              <Icon name="reset" size={16} /> {startingOver ? "Clearing…" : "Start over"}
            </button>
            <button onClick={reset} className="btn btn-accent" style={{ flex: 1, padding: "14px 18px" }}>
              <Icon name="check" size={16} /> Done · {knownCount}/{cards.length}
            </button>
          </>
        )}
      </div>
    </div>
  );
}

function MessageScreen({ text, onBack }) {
  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100vh", paddingBottom: 40 }}>
      <div style={{ padding: "62px 18px 8px", display: "flex", alignItems: "center", gap: 10 }}>
        <IconButton name="back" size={36} onClick={onBack} />
      </div>
      <div style={{ padding: "24px 24px", fontSize: 14, color: "var(--ink-mute)" }}>{text}</div>
    </div>
  );
}

function AddCardScreen({ draft, setDraft, onCancel, onSave, saving, error }) {
  const canSave = Boolean(draft.question.trim() && draft.answer.trim()) && !saving;
  return (
    <div className="paper-bg" style={{ width: "100%", minHeight: "100vh", paddingBottom: 40 }}>
      <div style={{ padding: "62px 18px 8px", display: "flex", alignItems: "center", gap: 10 }}>
        <IconButton name="back" size={36} onClick={onCancel} />
        <div style={{ flex: 1, fontSize: 16, fontWeight: 700, color: "var(--ink)" }}>
          Add card
        </div>
        <button onClick={onSave} disabled={!canSave} style={{
          padding: "8px 16px", borderRadius: 999, border: "none",
          background: canSave ? "var(--accent)" : "var(--paper-soft)",
          color: canSave ? "#fbf6e8" : "var(--ink-mute)",
          fontSize: 12, fontWeight: 700,
        }}>{saving ? "Adding…" : "Add"}</button>
      </div>

      <div style={{ padding: "8px 22px 24px", display: "flex", flexDirection: "column", gap: 12 }}>
        <textarea
          value={draft.question}
          onChange={(e) => setDraft({ ...draft, question: e.target.value })}
          placeholder="Question"
          rows={4}
          style={{
            width: "100%", resize: "vertical", border: "0.5px solid var(--card-edge)",
            borderRadius: 14, background: "var(--card)", padding: "14px 16px",
            outline: "none", fontFamily: "var(--font-body)", fontSize: 14,
            lineHeight: 1.55, color: "var(--ink)",
          }}
        />
        <textarea
          value={draft.answer}
          onChange={(e) => setDraft({ ...draft, answer: e.target.value })}
          placeholder="Answer"
          rows={4}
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

function CardFace({ deck, owner, text, side }) {
  const isBack = side === "back";
  return (
    <div
      className={"flip-face" + (isBack ? " flip-face-back" : "")}
      style={{
        background: isBack ? deck.color : "var(--card)",
        color: isBack ? "#fbf6e8" : "var(--ink)",
        border: isBack ? "none" : "0.5px solid var(--card-edge)",
      }}
    >
      <span style={{
        fontSize: 11, letterSpacing: 0.3, fontWeight: 600, textTransform: "uppercase",
        opacity: 0.6, marginBottom: 18,
      }}>{isBack ? "answer" : "question"}</span>
      <div style={{
        fontFamily: "var(--font-display)", fontWeight: 700,
        fontSize: isBack ? 26 : 28, lineHeight: 1.18, letterSpacing: -0.005,
      }}>{text}</div>
      <span style={{
        position: "absolute", bottom: 18, fontSize: 11,
        opacity: 0.5, letterSpacing: 0.2,
      }}>by {owner.name}</span>
    </div>
  );
}