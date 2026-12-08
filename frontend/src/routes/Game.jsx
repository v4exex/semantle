import { useState } from "react";
import { api } from "../api";

export default function Game() {
  const [gameId, setGameId] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function newGame() {
    setError("");
    setLoading(true);
    try {
      const data = await api("/api/games", { method: "POST" });
      setGameId(data.game_id);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container py-5" style={{ maxWidth: 640 }}>
      <h1 className="h3 mb-4">
        <i className="bi bi-chat-square-text me-2" />
        꼬맨틀
      </h1>

      <button className="btn btn-primary" onClick={newGame} disabled={loading}>
        <i className="bi bi-arrow-repeat me-1" />
        새 게임
      </button>

      {error && <div className="alert alert-danger mt-3">{error}</div>}
      {gameId !== null && <p className="mt-3 text-muted">게임 {gameId}번을 시작했다</p>}
    </div>
  );
}
