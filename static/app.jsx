const { useEffect, useMemo, useState } = React;

const API = {
  async request(path, method = "GET", body) {
    const options = {
      method,
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCSRFToken(),
      },
      credentials: "same-origin",
    };
    if (body) {
      options.body = JSON.stringify(body);
    }
    const res = await fetch(path, options);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Request failed");
    }
    return data;
  },
};

function getCSRFToken() {
  const name = "csrftoken=";
  const decoded = decodeURIComponent(document.cookie);
  const parts = decoded.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(name)) {
      return trimmed.substring(name.length);
    }
  }
  return "";
}

function AuthPanel({ user, onAuth }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  async function handleLogin() {
    const data = await API.request("/api/login", "POST", { email, password });
    onAuth(data);
  }

  async function handleRegister() {
    const data = await API.request("/api/register", "POST", { email, password });
    onAuth(data);
  }

  async function handleLogout() {
    await API.request("/api/logout", "POST");
    onAuth(null);
  }

  if (user) {
    return (
      <div className="auth-panel">
        <div className="auth-user">
          <span className="pill">Signed in</span>
          <strong>{user.email}</strong>
        </div>
        <button className="btn ghost" onClick={handleLogout}>Log out</button>
      </div>
    );
  }

  return (
    <div className="auth-panel">
      <div className="field">
        <label>Email</label>
        <input value={email} onChange={(e) => setEmail(e.target.value)} />
      </div>
      <div className="field">
        <label>Password</label>
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </div>
      <div className="auth-actions">
        <button className="btn" onClick={handleLogin}>Login</button>
        <button className="btn ghost" onClick={handleRegister}>Register</button>
      </div>
    </div>
  );
}

function SongCard({ song, onPlay, onLike, onLibrary, signedIn }) {
  return (
    <div className="card">
      <div className="card-main">
        <div className="card-title">{song.title}</div>
        <div className="card-meta">{song.artist}{song.album ? ` • ${song.album}` : ""}</div>
        <div className="card-tags">{song.genres.join(", ")}</div>
      </div>
      <div className="card-actions">
        <button className="btn small" onClick={() => onPlay(song)} disabled={!song.audio_url}>
          {song.audio_url ? "Play" : "No audio"}
        </button>
        <button className="btn ghost small" onClick={() => onLike(song)} disabled={!signedIn}>
          {song.liked ? "Unlike" : "Like"}
        </button>
        <button className="btn ghost small" onClick={() => onLibrary(song)} disabled={!signedIn}>
          {song.in_library ? "Remove" : "Add"}
        </button>
      </div>
    </div>
  );
}

function Section({ title, subtitle, children }) {
  return (
    <section className="section">
      <div className="section-title">
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children}
    </section>
  );
}

function App() {
  const [user, setUser] = useState(null);
  const [query, setQuery] = useState("");
  const [songs, setSongs] = useState([]);
  const [library, setLibrary] = useState([]);
  const [likes, setLikes] = useState([]);
  const [recs, setRecs] = useState([]);
  const [nowPlaying, setNowPlaying] = useState(null);
  const audioRef = React.useRef(null);

  async function loadMe() {
    const me = await API.request("/api/me");
    setUser(me && me.user === null ? null : me);
  }

  async function loadSongs() {
    const data = await API.request(`/api/songs?q=${encodeURIComponent(query)}`);
    setSongs(data.results || []);
  }

  async function loadLibrary() {
    if (!user) {
      setLibrary([]);
      return;
    }
    const data = await API.request("/api/library");
    setLibrary(data.results || []);
  }

  async function loadLikes() {
    if (!user) {
      setLikes([]);
      return;
    }
    const data = await API.request("/api/likes");
    setLikes(data.results || []);
  }

  async function loadRecs() {
    if (!user) {
      setRecs([]);
      return;
    }
    const data = await API.request("/api/recommendations");
    setRecs(data.results || []);
  }

  async function refreshAll() {
    await loadSongs();
    await loadLibrary();
    await loadLikes();
    await loadRecs();
  }

  async function handlePlay(song) {
    if (!song.audio_url) return;
    if (audioRef.current) {
      audioRef.current.src = song.audio_url;
      audioRef.current.play();
      setNowPlaying(song);
    }
  }

  async function handleLike(song) {
    if (!user) return alert("Login required");
    if (song.liked) {
      await API.request("/api/likes/remove", "POST", { song_id: song.id });
    } else {
      await API.request("/api/likes/add", "POST", { song_id: song.id });
    }
    refreshAll();
  }

  async function handleLibrary(song) {
    if (!user) return alert("Login required");
    if (song.in_library) {
      await API.request("/api/library/remove", "POST", { song_id: song.id });
    } else {
      await API.request("/api/library/add", "POST", { song_id: song.id });
    }
    refreshAll();
  }

  useEffect(() => {
    loadMe().then(refreshAll);
  }, []);

  useEffect(() => {
    refreshAll();
  }, [user]);

  const heroStats = useMemo(() => {
    return {
      songs: songs.length,
      liked: likes.length,
      library: library.length,
    };
  }, [songs, likes, library]);

  return (
    <div className="app">
      <header className="hero">
        <div className="hero-content">
          <span className="pill">Mini Spotify</span>
          <h1>Your minimal music universe.</h1>
          <p>Search, collect, like, and play. Lightweight recommendations included.</p>
          <div className="hero-stats">
            <div>
              <strong>{heroStats.songs}</strong>
              <span>Songs</span>
            </div>
            <div>
              <strong>{heroStats.library}</strong>
              <span>Library</span>
            </div>
            <div>
              <strong>{heroStats.liked}</strong>
              <span>Likes</span>
            </div>
          </div>
        </div>
        <div className="hero-panel">
          <AuthPanel user={user} onAuth={setUser} />
        </div>
      </header>

      <main className="main">
        <Section title="Search" subtitle="Find songs by title, artist, or album.">
          <div className="search-bar">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search songs"
            />
            <button className="btn" onClick={loadSongs}>Search</button>
          </div>
          <div className="grid">
            {songs.map((song) => (
              <SongCard
                key={song.id}
                song={song}
                onPlay={handlePlay}
                onLike={handleLike}
                onLibrary={handleLibrary}
                signedIn={!!user}
              />
            ))}
          </div>
        </Section>

        <div className="columns">
          <Section title="Library" subtitle="Your saved tracks.">
            <div className="stack">
              {library.map((song) => (
                <SongCard
                  key={song.id}
                  song={song}
                  onPlay={handlePlay}
                  onLike={handleLike}
                  onLibrary={handleLibrary}
                  signedIn={!!user}
                />
              ))}
            </div>
          </Section>

          <Section title="Likes" subtitle="Your favorites.">
            <div className="stack">
              {likes.map((song) => (
                <SongCard
                  key={song.id}
                  song={song}
                  onPlay={handlePlay}
                  onLike={handleLike}
                  onLibrary={handleLibrary}
                  signedIn={!!user}
                />
              ))}
            </div>
          </Section>

          <Section title="Recommendations" subtitle="Based on your taste.">
            <div className="stack">
              {recs.map((song) => (
                <SongCard
                  key={song.id}
                  song={song}
                  onPlay={handlePlay}
                  onLike={handleLike}
                  onLibrary={handleLibrary}
                  signedIn={!!user}
                />
              ))}
            </div>
          </Section>
        </div>
      </main>

      <footer className="player">
        <div>
          <div className="player-label">Now Playing</div>
          <div className="player-title">
            {nowPlaying ? `${nowPlaying.title} - ${nowPlaying.artist}` : "Nothing playing"}
          </div>
        </div>
        <audio ref={audioRef} controls />
      </footer>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("app")).render(<App />);
