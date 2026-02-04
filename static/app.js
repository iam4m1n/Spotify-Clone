const state = {
  user: null,
  songs: [],
  library: [],
  likes: [],
  recs: [],
  query: "",
};

const els = {
  authStatus: document.getElementById("auth-status"),
  searchInput: document.getElementById("search-input"),
  searchBtn: document.getElementById("search-btn"),
  songsList: document.getElementById("songs-list"),
  tabLibrary: document.getElementById("tab-library"),
  tabLikes: document.getElementById("tab-likes"),
  tabRecs: document.getElementById("tab-recs"),
  tabs: document.querySelectorAll(".tab"),
  nowPlaying: document.getElementById("now-playing"),
  audio: document.getElementById("audio"),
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

async function api(path, method = "GET", body) {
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
}

function renderAuth() {
  if (state.user) {
    els.authStatus.innerHTML = `
      <div class="auth-box">
        <span>${state.user.email}</span>
        <button class="btn secondary" id="logout-btn">Logout</button>
      </div>
    `;
    document.getElementById("logout-btn").addEventListener("click", async () => {
      await api("/api/logout", "POST");
      state.user = null;
      renderAuth();
      refreshAll();
    });
  } else {
    els.authStatus.innerHTML = `
      <div class="auth-box">
        <input id="auth-email" type="email" placeholder="email" />
        <input id="auth-pass" type="password" placeholder="password" />
        <button class="btn" id="login-btn">Login</button>
        <button class="btn secondary" id="register-btn">Register</button>
      </div>
    `;
    document.getElementById("login-btn").addEventListener("click", async () => {
      const email = document.getElementById("auth-email").value;
      const password = document.getElementById("auth-pass").value;
      try {
        const data = await api("/api/login", "POST", { email, password });
        state.user = data;
        renderAuth();
        refreshAll();
      } catch (err) {
        alert(err.message);
      }
    });
    document.getElementById("register-btn").addEventListener("click", async () => {
      const email = document.getElementById("auth-email").value;
      const password = document.getElementById("auth-pass").value;
      try {
        const data = await api("/api/register", "POST", { email, password });
        state.user = data;
        renderAuth();
        refreshAll();
      } catch (err) {
        alert(err.message);
      }
    });
  }
}

function songCard(song) {
  const playDisabled = song.audio_url ? "" : "disabled";
  return `
    <div class="item">
      <div>
        <div class="item-title">${song.title}</div>
        <div class="item-meta">${song.artist}${song.album ? " • " + song.album : ""}</div>
        <div class="item-meta">${song.genres.join(", ")}</div>
      </div>
      <div class="actions">
        <button class="btn secondary play-btn" data-id="${song.id}" ${playDisabled}>Play</button>
        <button class="btn secondary like-btn" data-id="${song.id}">${song.liked ? "Unlike" : "Like"}</button>
        <button class="btn secondary lib-btn" data-id="${song.id}">${song.in_library ? "Remove" : "Add"}</button>
      </div>
    </div>
  `;
}

function renderList(target, songs) {
  if (!songs.length) {
    target.innerHTML = "<p>No songs yet.</p>";
    return;
  }
  target.innerHTML = songs.map(songCard).join("");
  target.querySelectorAll(".play-btn").forEach((btn) => {
    btn.addEventListener("click", () => playSong(btn.dataset.id));
  });
  target.querySelectorAll(".like-btn").forEach((btn) => {
    btn.addEventListener("click", () => toggleLike(btn.dataset.id));
  });
  target.querySelectorAll(".lib-btn").forEach((btn) => {
    btn.addEventListener("click", () => toggleLibrary(btn.dataset.id));
  });
}

async function playSong(songId) {
  const song = state.songs.find((s) => s.id == songId) || state.library.find((s) => s.id == songId);
  if (!song || !song.audio_url) return;
  els.audio.src = song.audio_url;
  els.audio.play();
  els.nowPlaying.textContent = `Playing: ${song.title} - ${song.artist}`;
}

async function toggleLike(songId) {
  if (!state.user) return alert("Login required");
  const song = state.songs.find((s) => s.id == songId) || state.library.find((s) => s.id == songId);
  if (!song) return;
  if (song.liked) {
    await api("/api/likes/remove", "POST", { song_id: songId });
  } else {
    await api("/api/likes/add", "POST", { song_id: songId });
  }
  refreshAll();
}

async function toggleLibrary(songId) {
  if (!state.user) return alert("Login required");
  const song = state.songs.find((s) => s.id == songId) || state.library.find((s) => s.id == songId);
  if (!song) return;
  if (song.in_library) {
    await api("/api/library/remove", "POST", { song_id: songId });
  } else {
    await api("/api/library/add", "POST", { song_id: songId });
  }
  refreshAll();
}

async function loadMe() {
  const me = await api("/api/me");
  state.user = me && me.user === null ? null : me;
}

async function loadSongs() {
  const data = await api(`/api/songs?q=${encodeURIComponent(state.query)}`);
  state.songs = data.results || [];
}

async function loadLibrary() {
  if (!state.user) {
    state.library = [];
    return;
  }
  const data = await api("/api/library");
  state.library = data.results || [];
}

async function loadLikes() {
  if (!state.user) {
    state.likes = [];
    return;
  }
  const data = await api("/api/likes");
  state.likes = data.results || [];
}

async function loadRecs() {
  if (!state.user) {
    state.recs = [];
    return;
  }
  const data = await api("/api/recommendations");
  state.recs = data.results || [];
}

async function refreshAll() {
  await loadSongs();
  await loadLibrary();
  await loadLikes();
  await loadRecs();
  renderAuth();
  renderList(els.songsList, state.songs);
  renderList(els.tabLibrary, state.library);
  renderList(els.tabLikes, state.likes);
  renderList(els.tabRecs, state.recs);
}

els.searchBtn.addEventListener("click", async () => {
  state.query = els.searchInput.value.trim();
  await refreshAll();
});

els.searchInput.addEventListener("keypress", async (e) => {
  if (e.key === "Enter") {
    state.query = els.searchInput.value.trim();
    await refreshAll();
  }
});

els.tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    els.tabs.forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    const name = tab.dataset.tab;
    els.tabLibrary.classList.toggle("hidden", name !== "library");
    els.tabLikes.classList.toggle("hidden", name !== "likes");
    els.tabRecs.classList.toggle("hidden", name !== "recs");
  });
});

async function init() {
  await loadMe();
  renderAuth();
  await refreshAll();
}

init();
