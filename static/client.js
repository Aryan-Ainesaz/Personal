const socket = io();

let roomState = null;
let role = null;
let player = {
  code: '',
  name: '',
  teamIdx: null,
  answers: {},
  step: 0,
  joined: false,
};

function showScreen(id) {
  document.querySelectorAll('.screen').forEach((screen) => screen.classList.remove('active'));
  const el = document.getElementById(id);
  if (el) el.classList.add('active');
}

function fmtTime(totalSeconds) {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = Math.max(0, totalSeconds % 60);
  return `${minutes}:${String(seconds).padStart(2, '0')}`;
}

function currentCase() {
  if (!roomState || player.teamIdx === null) return null;
  return roomState.roundCases?.[player.teamIdx] || null;
}

function teamName(idx) {
  return roomState?.teams?.[idx]?.name || `Team ${idx + 1}`;
}

function renderTeamMembers(team) {
  if (!team.members || !team.members.length) {
    return '<div style="font-size:12px;color:var(--muted);">No players yet</div>';
  }
  return team.members.map((member) => `<div class="lobby-member">${member}</div>`).join('');
}

function renderLobby() {
  if (!roomState) return;
  document.getElementById('lobby-code-display').textContent = `# ${roomState.code}`;
  document.getElementById('dash-round-pill').textContent = `Round ${roomState.currentRound || 0} / ${roomState.rounds || 4}`;
  const teamsEl = document.getElementById('lobby-teams');
  teamsEl.innerHTML = roomState.teams.map((team) => `
    <div class="lobby-team">
      <div class="lobby-team-name">${team.name}</div>
      ${renderTeamMembers(team)}
    </div>
  `).join('');
}

function renderHostDashboard() {
  if (!roomState) return;
  document.getElementById('dash-title').textContent = `Round ${roomState.currentRound} — Live`;
  document.getElementById('dash-sub').textContent = `Game code: ${roomState.code}`;
  document.getElementById('dash-round-pill').textContent = `Round ${roomState.currentRound} / ${roomState.rounds}`;
  document.getElementById('dash-round-num').textContent = roomState.currentRound;
  document.getElementById('dash-teams-count').textContent = roomState.teams.length;
  document.getElementById('dash-submissions').textContent = `${Object.keys(roomState.submissions || {}).length}/${roomState.teams.length}`;
  const timerEl = document.getElementById('dash-timer');
  timerEl.textContent = fmtTime(roomState.timeLeft || 0);
  timerEl.className = (roomState.timeLeft || 0) < 120 ? 'stat-val timer-warn' : 'stat-val timer-val';

  document.getElementById('dash-teams-grid').innerHTML = roomState.teams.map((team, idx) => {
    const caseData = roomState.roundCases?.[idx];
    const submitted = Boolean(roomState.submissions?.[String(idx)] || team.submitted);
    return `
      <div class="team-card">
        <div class="team-card-header">
          <div class="team-card-name">${team.name}</div>
          <div class="team-score-big">${team.score || 0}</div>
        </div>
        <div class="case-tag">${caseData ? caseData.type : '—'}</div>
        <div class="case-name">${caseData ? caseData.title : 'Waiting for round...'}</div>
        <div class="progress-bar"><div class="progress-fill" style="width:${submitted ? 100 : 0}%"></div></div>
        <div class="member-list">${team.members.length ? team.members.join(', ') : 'No players'}</div>
        ${submitted ? '<div style="font-size:11px;color:var(--success);margin-top:6px;">✓ Submitted</div>' : ''}
      </div>
    `;
  }).join('');

  const ranked = [...roomState.teams].map((team, idx) => ({ ...team, idx })).sort((a, b) => (b.score || 0) - (a.score || 0));
  const maxScore = ranked[0]?.score || 1;
  const ranks = ['gold', 'silver', 'bronze'];
  document.getElementById('dash-leaderboard').innerHTML = ranked.map((team, idx) => `
    <div class="lb-row">
      <div class="lb-rank ${ranks[idx] || ''}">${idx + 1}</div>
      <div class="lb-name">${team.name}</div>
      <div class="lb-bar"><div class="lb-fill" style="width:${Math.max(4, ((team.score || 0) / maxScore) * 100)}%"></div></div>
      <div class="lb-score">${team.score || 0} pts</div>
    </div>
  `).join('');
}

function renderJoinTeams() {
  if (!roomState) return;
  const area = document.getElementById('join-teams-area');
  area.style.display = 'block';
  const grid = document.getElementById('team-grid');
  grid.innerHTML = roomState.teams.map((team, idx) => `
    <div class="team-tile" onclick="selectTeam(${idx}, this)">
      <div class="team-tile-name">${team.name}</div>
      <div class="team-tile-count">${team.members.length} player${team.members.length === 1 ? '' : 's'}</div>
    </div>
  `).join('');
  document.getElementById('find-btn').style.display = 'none';
}

function renderPlayerWaiting() {
  if (!roomState || player.teamIdx === null) return;
  document.getElementById('pv-team-name').textContent = teamName(player.teamIdx);
  document.getElementById('pv-player-name').textContent = player.name || 'Player';
  document.getElementById('pv-timer').textContent = fmtTime(roomState.timeLeft || 0);
  document.getElementById('nav-row').style.display = 'none';
  document.getElementById('player-body').innerHTML = `
    <div class="waiting-state">
      <div style="margin-bottom:1.5rem;font-size:32px;">⏳</div>
      <h2 style="font-family:var(--font-display);font-size:22px;font-weight:700;margin-bottom:0.5rem;">You're in — ${teamName(player.teamIdx)}</h2>
      <p class="text-muted" style="margin-bottom:2rem;">Waiting for the host to start the game…</p>
      <div><span class="pulse"></span><span style="font-size:13px;color:var(--muted);">Waiting for host</span></div>
    </div>`;
}

function renderPlayerRound() {
  if (!roomState || player.teamIdx === null) return;
  const caseData = currentCase();
  if (!caseData) {
    renderPlayerWaiting();
    return;
  }

  const questions = caseData.questions || [];
  const totalSteps = questions.length + 1;
  const dots = Array.from({ length: totalSteps }, (_, idx) => `<div class="dot ${idx < player.step ? 'done' : idx === player.step ? 'active' : ''}"></div>`).join('');
  const prevBtn = document.getElementById('pv-prev');
  const nextBtn = document.getElementById('pv-next');
  prevBtn.style.visibility = player.step > 0 ? 'visible' : 'hidden';
  document.getElementById('pv-team-name').textContent = teamName(player.teamIdx);
  document.getElementById('pv-player-name').textContent = player.name || 'Player';
  document.getElementById('pv-timer').textContent = fmtTime(roomState.timeLeft || 0);

  if (player.step === 0) {
    document.getElementById('player-body').innerHTML = `
      <div class="step-dots">${dots}</div>
      <div class="case-hero">
        <div class="case-type-badge">${caseData.type}</div>
        <h2>${caseData.title}</h2>
        <p>${caseData.context}</p>
        <div class="rubric-row">${(caseData.rubric || []).map((tag) => `<span class="rubric-tag">${tag}</span>`).join('')}</div>
      </div>
      <p class="text-muted" style="font-size:13px;text-align:center;">Read the case, then work through ${questions.length} questions with your team.</p>`;
    nextBtn.textContent = 'Start →';
    return;
  }

  const questionIndex = player.step - 1;
  if (questionIndex < questions.length) {
    document.getElementById('player-body').innerHTML = `
      <div class="step-dots">${dots}</div>
      <div class="q-card">
        <div class="q-num">Question ${player.step} of ${questions.length}</div>
        <div class="q-text">${questions[questionIndex]}</div>
        <textarea class="q-textarea" id="q-answer" placeholder="Type your team's answer here..." rows="6">${player.answers[questionIndex] || ''}</textarea>
      </div>`;
    nextBtn.textContent = player.step === totalSteps - 1 ? '✓ Submit' : 'Next →';
  }
}

function renderResults() {
  if (!roomState) return;
  const sorted = [...roomState.teams].map((team, idx) => ({ ...team, idx })).sort((a, b) => (b.score || 0) - (a.score || 0));
  const order = [1, 0, 2];
  const blocks = ['p2', 'p1', 'p3'];
  const labels = ['🥈', '🥇', '🥉'];
  document.getElementById('podium').innerHTML = order.map((rank, podiumIdx) => {
    const team = sorted[rank];
    if (!team) return '';
    return `
      <div class="podium-slot">
        <div class="podium-name">${team.name}</div>
        <div class="podium-score">${team.score || 0} pts</div>
        <div class="podium-block ${blocks[podiumIdx]}">${labels[podiumIdx]}</div>
      </div>`;
  }).join('');

  document.getElementById('results-list').innerHTML = sorted.map((team, idx) => `
    <div class="rl-row">
      <div style="font-family:var(--font-display);font-size:18px;font-weight:800;width:28px;color:var(--muted);">${idx + 1}</div>
      <div style="flex:1;font-weight:500;">${team.name}</div>
      <div style="font-family:var(--font-display);font-weight:700;font-size:16px;">${team.score || 0} pts</div>
    </div>`).join('');
}

function syncView() {
  if (!roomState) return;
  if (roomState.status === 'results') {
    showScreen('results');
    renderResults();
    return;
  }
  if (role === 'host') {
    if (roomState.status === 'round') {
      showScreen('host-dash');
      renderHostDashboard();
    } else {
      showScreen('lobby');
      renderLobby();
    }
    return;
  }
  if (role === 'player') {
    showScreen('player-view');
    if (roomState.status === 'round') {
      renderPlayerRound();
    } else {
      renderPlayerWaiting();
    }
  }
}

function hostGame() {
  role = 'host';
  const code = document.getElementById('game-code-input').value.trim().toUpperCase();
  const numTeams = parseInt(document.getElementById('setup-teams').value, 10) || 3;
  const teamNames = (document.getElementById('setup-teamnames').value || '')
    .split(',')
    .map((name) => name.trim())
    .filter(Boolean);
  const caseType = document.getElementById('setup-casetype').value;
  const rounds = selectedRounds;

  socket.emit('host_create', {
    code,
    numTeams,
    teamNames,
    caseType,
    rounds,
  });
}

function findGame() {
  role = 'player';
  player.code = document.getElementById('join-code').value.trim().toUpperCase();
  player.name = document.getElementById('join-name').value.trim();
  if (!player.name) {
    alert('Enter your name first');
    return;
  }
  if (!player.code) {
    alert('Enter a game code');
    return;
  }
  socket.emit('get_room', { code: player.code });
}

function selectTeam(idx, el) {
  if (!roomState) return;
  player.teamIdx = idx;
  document.querySelectorAll('.team-tile').forEach((tile) => tile.classList.remove('selected'));
  el.classList.add('selected');
  socket.emit('player_join', { code: player.code, name: player.name, teamIdx: idx });
}

function startRound() {
  if (!roomState) return;
  socket.emit('start_round', { code: roomState.code, time: 900 });
}

function toggleTimer() {
  if (!roomState) return;
  socket.emit('toggle_timer', { code: roomState.code });
}

function addTime(seconds) {
  if (!roomState) return;
  socket.emit('add_time', { code: roomState.code, seconds });
}

function nextRound() {
  if (!roomState) return;
  socket.emit('next_round', { code: roomState.code });
}

function endGame() {
  if (!roomState) return;
  socket.emit('end_game', { code: roomState.code });
}

function saveCurrentAnswer() {
  const textarea = document.getElementById('q-answer');
  if (textarea && player.step > 0) {
    player.answers[player.step - 1] = textarea.value;
  }
}

function nextStep() {
  if (!roomState || player.teamIdx === null) return;
  const caseData = currentCase();
  if (!caseData) return;
  saveCurrentAnswer();
  if (player.step === caseData.questions.length) {
    submitAnswers();
    return;
  }
  player.step += 1;
  renderPlayerRound();
}

function prevStep() {
  saveCurrentAnswer();
  if (player.step > 0) {
    player.step -= 1;
    renderPlayerRound();
  }
}

function submitAnswers() {
  if (!roomState || player.teamIdx === null) return;
  saveCurrentAnswer();
  socket.emit('submit_answers', {
    code: roomState.code,
    teamIdx: player.teamIdx,
    answers: player.answers,
  });
  document.getElementById('nav-row').style.display = 'none';
  document.getElementById('player-body').innerHTML = `
    <div class="submitted-state">
      <div class="check-icon">✅</div>
      <h2>Submitted!</h2>
      <p>Waiting for the next round…</p>
    </div>`;
}

socket.on('connected', () => {
  // no-op
});

socket.on('host_created', (payload) => {
  roomState = payload.room;
  role = 'host';
  renderLobby();
  showScreen('lobby');
});

socket.on('room_state', (state) => {
  roomState = state;
  if (role === 'host') {
    renderLobby();
    renderHostDashboard();
    syncView();
    return;
  }
  if (role === 'player') {
    const teamFound = player.teamIdx !== null && roomState.teams?.[player.teamIdx]?.members?.includes(player.name);
    if (roomState.status === 'lobby') {
      if (!teamFound) {
        renderJoinTeams();
        showScreen('join');
      } else {
        showScreen('player-view');
        renderPlayerWaiting();
      }
      return;
    }
    if (roomState.status === 'round') {
      showScreen('player-view');
      renderPlayerRound();
      return;
    }
    if (roomState.status === 'results') {
      showScreen('results');
      renderResults();
    }
  }
});

socket.on('team_options', (payload) => {
  roomState = payload.room;
  renderJoinTeams();
  showScreen('join');
});

socket.on('player_joined', (payload) => {
  if (!payload.success) {
    alert(payload.error || 'Join failed');
    return;
  }
  roomState = payload.room || roomState;
  player.teamIdx = payload.teamIdx;
  player.joined = true;
  if (roomState?.status === 'round') {
    showScreen('player-view');
    renderPlayerRound();
  } else {
    showScreen('player-view');
    renderPlayerWaiting();
  }
});

socket.on('round_started', (state) => {
  roomState = state;
  if (role === 'host') {
    showScreen('host-dash');
    renderHostDashboard();
    return;
  }
  if (role === 'player') {
    showScreen('player-view');
    player.step = 0;
    player.answers = {};
    renderPlayerRound();
  }
});

socket.on('timer', (payload) => {
  if (!roomState) return;
  roomState.timeLeft = payload.timeLeft ?? roomState.timeLeft;
  roomState.timerRunning = true;
  if (role === 'host' && document.getElementById('dash-timer')) {
    document.getElementById('dash-timer').textContent = payload.time;
  }
  if (role === 'player' && document.getElementById('pv-timer')) {
    document.getElementById('pv-timer').textContent = payload.time;
  }
});

socket.on('timer_end', () => {
  if (roomState) {
    roomState.timerRunning = false;
  }
});

socket.on('submission_received', () => {
  if (role === 'host' && roomState) {
    socket.emit('get_room', { code: roomState.code });
  }
});

socket.on('room_not_found', () => {
  alert('Room not found. Ask the host to create it first.');
});

function initJoinInput() {
  const joinCode = document.getElementById('join-code');
  if (joinCode) {
    joinCode.addEventListener('input', function () {
      this.value = this.value.toUpperCase();
    });
  }
}

initJoinInput();
