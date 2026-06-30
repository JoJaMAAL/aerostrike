// AeroStrike Web Launcher - JS
let stages = [];
let selectedStage = null;
let selectedDifficulty = "normal";

// Fetch stages from server (dynamic) with fallback
async function loadStages() {
  try {
    const res = await fetch('/stages');
    const rawStages = await res.json();
    
    stages = rawStages.map(s => ({
      id: s.id,
      name: s.name,
      theme: s.theme,
      desc: getDescriptionForTheme(s.theme)
    }));
    
    if (!selectedStage && stages.length > 0) {
      selectedStage = stages[0].id;
    }
    
    renderStages();
  } catch (e) {
    // Hardcoded fallback (robust)
    stages = [
      { id: "stage_01", name: "Coastal Assault", theme: "coast", desc: "Oceanfront combat operations" },
      { id: "stage_02", name: "Urban Siege", theme: "city", desc: "City warfare under heavy fire" },
      { id: "stage_03", name: "Deep Space", theme: "space", desc: "Zero gravity dogfights" },
      { id: "stage_04", name: "Aqua Planet", theme: "water", desc: "Underwater atmospheric assault" },
      { id: "stage_05", name: "Asteroid Fields", theme: "asteroid", desc: "Rocky debris navigation" },
      { id: "stage_06", name: "Sun Orbit", theme: "sun", desc: "Extreme heat combat zone" },
      { id: "stage_07", name: "Gun Field", theme: "gun", desc: "Heavy artillery defense line" }
    ];
    selectedStage = stages[0].id;
    renderStages();
  }
}

function getDescriptionForTheme(theme) {
  const map = {
    coast: "Oceanfront combat operations",
    city: "City warfare under heavy fire",
    space: "Zero gravity dogfights",
    water: "Underwater atmospheric assault",
    asteroid: "Rocky debris navigation",
    sun: "Extreme heat combat zone",
    gun: "Heavy artillery defense line"
  };
  return map[theme] || "Tactical strike mission";
}

// Render stage cards
function renderStages() {
  const container = document.getElementById('stage-grid');
  container.innerHTML = '';

  stages.forEach(stage => {
    const isActive = selectedStage === stage.id;
    const card = document.createElement('div');
    let borderColor = '#1f3a5f';
    if (stage.theme === 'space') borderColor = '#60a5fa';
    else if (stage.theme === 'water') borderColor = '#67e8f9';
    else if (stage.theme === 'sun') borderColor = '#fb923c';
    else if (stage.theme === 'asteroid') borderColor = '#a78bfa';
    else if (stage.theme === 'gun') borderColor = '#f87171';
    card.className = `stage-card rounded-2xl p-4 cursor-pointer bg-[#0a0f1c] ${isActive ? 'active' : ''}`;
    card.style.border = `1px solid ${isActive ? '#40c4ff' : borderColor}`;
    card.innerHTML = `
      <div class="flex justify-between items-start mb-1.5">
        <div>
          <div class="font-semibold text-[17px] tracking-[-0.3px]">${stage.name}</div>
          <div class="text-[10px] text-[#8aa4c0] font-mono tracking-widest">${(stage.theme || 'UNKNOWN').toUpperCase()}</div>
        </div>
      </div>
      
      <div class="text-[13px] text-[#a3b8d0] leading-snug mb-2">${stage.desc}</div>
      
      <div class="flex items-center justify-between text-[10px]">
        <div class="font-mono text-[#4a5d78]">${stage.id}</div>
        ${isActive ? '<div class="px-1.5 py-px text-[#40c4ff] bg-[#0f1f3a] rounded text-[9px] font-medium">ACTIVE</div>' : ''}
      </div>
    `;
    
    card.onclick = () => {
      selectedStage = stage.id;
      renderStages();
    };
    
    container.appendChild(card);
  });
}

// Difficulty buttons
function updateDifficultyUI() {
  document.querySelectorAll('.difficulty-btn').forEach(btn => {
    const diff = btn.dataset.diff;
    btn.classList.remove('active-diff', 'border-[#40c4ff]', 'bg-[#0f1f3a]');
    
    if (diff === selectedDifficulty) {
      btn.classList.add('active-diff', 'border-[#40c4ff]', 'bg-[#0f1f3a]');
    }
  });
}

function selectDifficulty(diff) {
  selectedDifficulty = diff;
  updateDifficultyUI();
}

// Save last selection to file via server
async function saveToFileIfChecked() {
  const checkbox = document.getElementById('save-to-file');
  if (!checkbox || !checkbox.checked || !selectedStage) return;

  try {
    await fetch('/save-last', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        stage: selectedStage,
        difficulty: selectedDifficulty,
        timestamp: new Date().toISOString()
      })
    });
  } catch (e) {
    console.warn('Could not save selection to file');
  }
}

// Restore last selection
async function restoreLastSelection() {
  try {
    const res = await fetch('/last-selection');
    const data = await res.json();
    if (data.stage && data.difficulty) {
      selectedStage = data.stage;
      selectedDifficulty = data.difficulty;
      renderStages();
      updateDifficultyUI();
      const status = document.getElementById('status');
      status.textContent = `Restored last: ${selectedStage} / ${selectedDifficulty}`;
      setTimeout(() => { if (status.textContent.includes('Restored')) status.textContent = ''; }, 1600);
    }
  } catch (e) {}
}

// Launch mission
async function launchMission() {
  if (!selectedStage) {
    alert('Please select a stage');
    return;
  }

  const statusEl = document.getElementById('status');
  statusEl.textContent = `LAUNCHING ${selectedStage.toUpperCase()} // ${selectedDifficulty.toUpperCase()} ...`;
  statusEl.style.color = '#40c4ff';

  // Save if option enabled
  await saveToFileIfChecked();

  try {
    const res = await fetch('/launch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        stage: selectedStage,
        difficulty: selectedDifficulty
      })
    });

    const data = await res.json();

    if (data.status === 'launched') {
      statusEl.innerHTML = `✓ INJECTION COMPLETE — GAME WINDOW ACTIVE<br><span class="text-[10px] opacity-75">This launcher remains open. Select another mission anytime.</span>`;
      statusEl.style.color = '#40c4ff';
      
      // "Return to launcher" is implicit since page stays
      setTimeout(() => {
        if (statusEl.textContent.includes('INJECTION')) {
          statusEl.innerHTML = `READY FOR NEXT DEPLOYMENT • <span onclick="window.location.reload()" class="cursor-pointer underline">RELOAD LAUNCHER</span>`;
        }
      }, 2800);
    } else {
      throw new Error(data.error || 'Launch failed');
    }
  } catch (err) {
    statusEl.textContent = `LAUNCH FAILED: ${err.message}`;
    statusEl.style.color = '#f87171';
    console.error(err);
  }
}

// Random mission
function launchRandom() {
  const randomStage = stages[Math.floor(Math.random() * stages.length)];
  selectedStage = randomStage.id;
  
  // Pick appropriate difficulty
  const diffs = ['normal', 'hard', 'insane'];
  selectedDifficulty = diffs[Math.floor(Math.random() * diffs.length)];
  
  renderStages();
  updateDifficultyUI();
  
  // Auto launch after visual update
  setTimeout(() => {
    launchMission();
  }, 180);
}

// Keyboard support
function setupKeyboard() {
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      launchMission();
    }
    if (e.key.toLowerCase() === 'r') {
      launchRandom();
    }
    if (e.key === 'ArrowRight' || e.key === 'd') {
      const idx = stages.findIndex(s => s.id === selectedStage);
      const next = (idx + 1) % stages.length;
      selectedStage = stages[next].id;
      renderStages();
    }
    if (e.key === 'ArrowLeft' || e.key === 'a') {
      const idx = stages.findIndex(s => s.id === selectedStage);
      const prev = (idx - 1 + stages.length) % stages.length;
      selectedStage = stages[prev].id;
      renderStages();
    }
  });
}

function setupKeyboard() {
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && selectedStage) launchMission();
    if (e.key.toLowerCase() === 'r') launchRandom();
    if (e.key === 'ArrowRight' || e.key === 'd') {
      const idx = stages.findIndex(s => s.id === selectedStage);
      const next = (idx + 1) % stages.length;
      selectedStage = stages[next].id;
      renderStages();
    }
    if (e.key === 'ArrowLeft' || e.key === 'a') {
      const idx = stages.findIndex(s => s.id === selectedStage);
      const prev = (idx - 1 + stages.length) % stages.length;
      selectedStage = stages[prev].id;
      renderStages();
    }
  });
}

// Init everything
function init() {
  loadStages().then(() => {
    updateDifficultyUI();
    setupKeyboard();
    restoreLastSelection();

    // set count
    const countEl = document.getElementById('stage-count');
    if (countEl) countEl.textContent = `${stages.length} THEATERS`;

    // Easter egg / help
    document.addEventListener('keypress', (e) => {
      if (e.key === '?') {
        const status = document.getElementById('status');
        status.innerHTML = 'ENTER=LAUNCH • R=RANDOM • ARROWS=SELECT STAGE • CHECKBOX=SAVE TO FILE';
        setTimeout(() => {
          if (status.innerHTML.includes('ENTER')) status.textContent = '';
        }, 2800);
      }
    });
  });
}

// Boot the app
window.onload = init;