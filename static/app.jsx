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

function AuthPanel({ user, onAuth, onForgot }) {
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
      <button className="link" onClick={onForgot}>Forgot password?</button>
    </div>
  );
}

function SongCard({ song, onPlay, onLike, onLibrary, signedIn, onPlaylist, onRemoveFromPlaylist }) {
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
        {onPlaylist && (
          <button className="btn ghost small" onClick={() => onPlaylist(song)} disabled={!signedIn}>
            Add to playlist
          </button>
        )}
        {onRemoveFromPlaylist && (
          <button className="btn ghost small" onClick={() => onRemoveFromPlaylist(song)}>
            Remove from playlist
          </button>
        )}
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
  const [featured, setFeatured] = useState([]);
  const [recent, setRecent] = useState([]);
  const [artists, setArtists] = useState([]);
  const [albums, setAlbums] = useState([]);
  const [playlists, setPlaylists] = useState([]);
  const [activePlaylist, setActivePlaylist] = useState(null);
  const [route, setRoute] = useState(window.location.pathname);
  const [nowPlaying, setNowPlaying] = useState(null);
  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotStatus, setForgotStatus] = useState("");
  const [resetPassword, setResetPassword] = useState("");
  const [resetStatus, setResetStatus] = useState("");
  const [searching, setSearching] = useState(false);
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

  async function loadFeatured() {
    const data = await API.request("/api/featured");
    setFeatured(data.results || []);
  }

  async function loadRecent() {
    if (!user) {
      setRecent([]);
      return;
    }
    const data = await API.request("/api/recent");
    setRecent(data.results || []);
  }

  async function loadArtists() {
    const data = await API.request("/api/artists");
    setArtists(data.results || []);
  }

  async function loadAlbums() {
    const data = await API.request("/api/albums");
    setAlbums(data.results || []);
  }

  async function loadPlaylists() {
    if (!user) {
      setPlaylists([]);
      setActivePlaylist(null);
      return;
    }
    const data = await API.request("/api/playlists");
    setPlaylists(data.results || []);
  }

  async function loadPlaylistDetail(playlistId) {
    if (!user || !playlistId) return;
    const data = await API.request(`/api/playlists/${playlistId}`);
    setActivePlaylist(data);
  }

  async function refreshAll() {
    await loadSongs();
    await loadLibrary();
    await loadLikes();
    await loadRecs();
    await loadFeatured();
    await loadRecent();
    await loadArtists();
    await loadAlbums();
    await loadPlaylists();
  }

  async function handlePlay(song) {
    if (!song.audio_url) return;
    if (audioRef.current) {
      audioRef.current.src = song.audio_url;
      audioRef.current.play();
      setNowPlaying(song);
      if (user) {
        await API.request("/api/plays", "POST", { song_id: song.id });
        loadRecent();
      }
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

  async function handleCreatePlaylist() {
    if (!user) return alert("Login required");
    const name = window.prompt("Playlist name?");
    if (!name) return;
    await API.request("/api/playlists", "POST", { name });
    await loadPlaylists();
  }

  async function handleAddToPlaylist(song) {
    if (!user) return alert("Login required");
    if (!playlists.length) {
      alert("Create a playlist first.");
      return;
    }
    const name = window.prompt(
      "Add to which playlist? Type the exact name:\n" + playlists.map((p) => p.name).join(", ")
    );
    if (!name) return;
    const playlist = playlists.find((p) => p.name.toLowerCase() === name.toLowerCase());
    if (!playlist) {
      alert("Playlist not found.");
      return;
    }
    await API.request(`/api/playlists/${playlist.id}/add`, "POST", { song_id: song.id });
    loadPlaylistDetail(playlist.id);
  }

  async function handleRemoveFromPlaylist(song) {
    if (!activePlaylist) return;
    await API.request(`/api/playlists/${activePlaylist.id}/remove`, "POST", { song_id: song.id });
    loadPlaylistDetail(activePlaylist.id);
  }

  function navigate(path) {
    window.history.pushState({}, "", path);
    setRoute(path);
  }

  useEffect(() => {
    loadMe().then(refreshAll);
  }, []);

  useEffect(() => {
    refreshAll();
  }, [user]);

  useEffect(() => {
    if (route !== "/search") return;
    const handler = setTimeout(async () => {
      setSearching(true);
      try {
        await loadSongs();
      } finally {
        setSearching(false);
      }
    }, 300);
    return () => clearTimeout(handler);
  }, [query, route]);

  useEffect(() => {
    const onPop = () => setRoute(window.location.pathname);
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const heroStats = useMemo(() => {
    return {
      songs: songs.length,
      liked: likes.length,
      library: library.length,
    };
  }, [songs, likes, library]);

  const resetParams = useMemo(() => new URLSearchParams(window.location.search), [route]);
  const resetUid = resetParams.get("uid");
  const resetToken = resetParams.get("token");

  async function handleForgotSubmit() {
    if (!forgotEmail) return;
    await API.request("/api/password-reset", "POST", { email: forgotEmail });
    setForgotStatus("If that email exists, a reset link was sent.");
  }

  async function handleResetSubmit() {
    if (!resetUid || !resetToken || !resetPassword) return;
    await API.request("/api/password-reset/confirm", "POST", {
      uid: resetUid,
      token: resetToken,
      new_password: resetPassword,
    });
    setResetStatus("Password updated. You can log in now.");
    navigate("/");
  }

  const routes = [
    { path: "/", label: "Home" },
    { path: "/search", label: "Search" },
    { path: "/library", label: "Library" },
    { path: "/likes", label: "Likes" },
    { path: "/recs", label: "Recommendations" },
    { path: "/playlists", label: "Playlists" },
    { path: "/recent", label: "Recent" },
    { path: "/artists", label: "Artists" },
    { path: "/albums", label: "Albums" },
  ];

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
          <AuthPanel user={user} onAuth={setUser} onForgot={() => navigate("/forgot")} />
        </div>
      </header>

      <main className="main">
        <nav className="nav">
          {routes.map((r) => (
            <button
              key={r.path}
              className={`nav-link ${route === r.path ? "active" : ""}`}
              onClick={() => navigate(r.path)}
            >
              {r.label}
            </button>
          ))}
        </nav>

        {route === "/forgot" && (
          <Section title="Forgot Password" subtitle="We will email you a reset link.">
            <div className="card form-card">
              <div className="field">
                <label>Email</label>
                <input value={forgotEmail} onChange={(e) => setForgotEmail(e.target.value)} />
              </div>
              <button className="btn" onClick={handleForgotSubmit}>Send reset link</button>
              {forgotStatus && <p className="muted">{forgotStatus}</p>}
            </div>
          </Section>
        )}

        {route === "/reset" && (
          <Section title="Set New Password" subtitle="Use the link from your email.">
            <div className="card form-card">
              {!resetUid || !resetToken ? (
                <p className="muted">Missing reset token. Please request a new reset link.</p>
              ) : (
                <React.Fragment>
                  <div className="field">
                    <label>New password</label>
                    <input
                      type="password"
                      value={resetPassword}
                      onChange={(e) => setResetPassword(e.target.value)}
                    />
                  </div>
                  <button className="btn" onClick={handleResetSubmit}>Update password</button>
                  {resetStatus && <p className="muted">{resetStatus}</p>}
                </React.Fragment>
              )}
            </div>
          </Section>
        )}

        {route === "/" && (
          <React.Fragment>
            <Section title="Top Charts" subtitle="Most played right now.">
              <div className="grid">
                {featured.map((song) => (
                  <SongCard
                    key={song.id}
                    song={song}
                    onPlay={handlePlay}
                    onLike={handleLike}
                    onLibrary={handleLibrary}
                    onPlaylist={handleAddToPlaylist}
                    signedIn={!!user}
                  />
                ))}
              </div>
            </Section>
            <Section title="Recommended For You" subtitle="Fresh picks based on your taste.">
              <div className="grid">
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
          </React.Fragment>
        )}

        {route === "/search" && (
          <Section title="Search" subtitle="Find songs by title, artist, or album.">
            <div className="search-bar">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search songs"
              />
              <button className="btn" onClick={loadSongs}>Search</button>
            </div>
            <div className="search-status">
              {searching ? "Searching..." : `${songs.length} results`}
            </div>
            <div className="grid">
              {songs.map((song) => (
                <SongCard
                  key={song.id}
                  song={song}
                  onPlay={handlePlay}
                  onLike={handleLike}
                  onLibrary={handleLibrary}
                  onPlaylist={handleAddToPlaylist}
                  signedIn={!!user}
                />
              ))}
            </div>
          </Section>
        )}

        {route === "/library" && (
          <Section title="Library" subtitle="Your saved tracks.">
            <div className="grid">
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
        )}

        {route === "/likes" && (
          <Section title="Likes" subtitle="Your favorites.">
            <div className="grid">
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
        )}

        {route === "/recs" && (
          <Section title="Recommendations" subtitle="Based on your taste.">
            <div className="grid">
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
        )}

        {route === "/playlists" && (
          <Section title="Playlists" subtitle="Create playlists and add songs.">
            <div className="playlist-bar">
              <button className="btn" onClick={handleCreatePlaylist} disabled={!user}>New Playlist</button>
              <div className="playlist-list">
                {playlists.map((p) => (
                  <button
                    key={p.id}
                    className={`nav-link ${activePlaylist && activePlaylist.id === p.id ? "active" : ""}`}
                    onClick={() => loadPlaylistDetail(p.id)}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>
            {activePlaylist && (
              <div className="grid">
                {activePlaylist.songs.map((song) => (
                  <SongCard
                    key={song.id}
                    song={song}
                    onPlay={handlePlay}
                    onLike={handleLike}
                    onLibrary={handleLibrary}
                    onRemoveFromPlaylist={handleRemoveFromPlaylist}
                    signedIn={!!user}
                  />
                ))}
              </div>
            )}
          </Section>
        )}

        {route === "/recent" && (
          <Section title="Recently Played" subtitle="Your last plays.">
            <div className="grid">
              {recent.map((song) => (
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
        )}

        {route === "/artists" && (
          <Section title="Artists" subtitle="Most represented artists.">
            <div className="stats-grid">
              {artists.map((artist) => (
                <div key={artist.id} className="stat-card">
                  <div className="card-title">{artist.name}</div>
                  <div className="card-meta">{artist.song_count} songs</div>
                </div>
              ))}
            </div>
          </Section>
        )}

        {route === "/albums" && (
          <Section title="Albums" subtitle="Albums in your catalog.">
            <div className="stats-grid">
              {albums.map((album) => (
                <div key={album.id} className="stat-card">
                  <div className="card-title">{album.title}</div>
                  <div className="card-meta">{album.artist} • {album.year || "—"}</div>
                  <div className="card-tags">{album.song_count} tracks</div>
                </div>
              ))}
            </div>
          </Section>
        )}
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
