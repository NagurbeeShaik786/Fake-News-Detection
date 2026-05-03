/* ── FakeShield — vanilla JS (Flask backend) ──── */

const FAKE_EXAMPLE =
  "SHOCKING: Scientists PROVE vaccines cause autism in new study that mainstream media won't report! They're hiding the TRUTH from you! URGENT!!";

const REAL_EXAMPLE =
  "Federal Reserve raises interest rates by 0.25 percentage points amid ongoing inflation concerns, according to a statement released Wednesday by the central bank.";

/* ── DOM refs ─────────────────────────────────── */
const newsInput   = document.getElementById('newsInput');
const btnAnalyze  = document.getElementById('btnAnalyze');
const btnLabel    = document.getElementById('btnLabel');
const charCount   = document.getElementById('charCount');
const errorBox    = document.getElementById('errorBox');
const statsRow    = document.getElementById('statsRow');
const resultCard  = document.getElementById('resultCard');
const historyCard = document.getElementById('historyCard');

/* ── Live counter ─────────────────────────────── */
newsInput.addEventListener('input', () => {
  const txt = newsInput.value;
  const words = txt.trim() ? txt.trim().split(/\s+/).length : 0;
  charCount.textContent = txt.length + ' characters · ' + words + ' words';
  hideError();
});

/* ── Ctrl+Enter shortcut ──────────────────────── */
newsInput.addEventListener('keydown', function (e) {
  if (e.key === 'Enter' && e.ctrlKey) analyze();
});

/* ── Example buttons ──────────────────────────── */
document.getElementById('btnFakeExample').addEventListener('click', function () {
  newsInput.value = FAKE_EXAMPLE;
  newsInput.dispatchEvent(new Event('input'));
});
document.getElementById('btnRealExample').addEventListener('click', function () {
  newsInput.value = REAL_EXAMPLE;
  newsInput.dispatchEvent(new Event('input'));
});

/* ── Analyze button ───────────────────────────── */
btnAnalyze.addEventListener('click', analyze);

/* ── Error helpers ────────────────────────────── */
function showError(msg) {
  errorBox.innerHTML = '<span>⚠</span> ' + msg;
  errorBox.style.display = 'flex';
}
function hideError() {
  errorBox.style.display = 'none';
}

/* ── Loading state ────────────────────────────── */
function setLoading(on) {
  btnAnalyze.disabled = on;
  btnAnalyze.classList.toggle('loading', on);

  var existing = btnAnalyze.querySelector('.btn-icon, .spinner');
  if (existing) existing.remove();

  if (on) {
    var spinner = document.createElement('div');
    spinner.className = 'spinner';
    btnAnalyze.insertBefore(spinner, btnLabel);
    btnLabel.textContent = 'Analyzing…';
  } else {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'btn-icon');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('stroke-linejoin', 'round');
    path.setAttribute('d', 'M9.663 17h4.673M12 3v1m6.364 1.636-.707.707M21 12h-1M4 12H3m3.343-5.657-.707-.707m2.828 9.9a5 5 0 117.072 0l-.347.346a2.667 2.667 0 01-3.772-3.772l.346-.347z');
    svg.appendChild(path);
    btnAnalyze.insertBefore(svg, btnLabel);
    btnLabel.textContent = 'Analyze News';
  }
}

/* ── Main analyze function ────────────────────── */
function analyze() {
  var text = newsInput.value.trim();
  if (!text || text.length < 10) {
    showError('Please enter at least 10 characters of news text.');
    return;
  }

  hideError();
  setLoading(true);
  resultCard.style.display = 'none';

  fetch('/ml/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: text }),
  })
    .then(function (res) {
      if (!res.ok) {
        return res.json().then(function (e) { throw new Error(e.error || 'Server error ' + res.status); });
      }
      return res.json();
    })
    .then(function (data) {
      renderResult(data);
      resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
      fetchHistory();
      fetchStats();
    })
    .catch(function (e) {
      showError(e.message || 'Unable to reach the server. Please try again.');
    })
    .finally(function () {
      setLoading(false);
    });
}

/* ── Render result ────────────────────────────── */
function renderResult(d) {
  var isFake = d.label === 'FAKE';

  var vl = document.getElementById('verdictLabel');
  vl.textContent = isFake ? 'FAKE NEWS' : 'REAL NEWS';
  vl.className = 'verdict-label ' + (isFake ? 'fake' : 'real');

  document.getElementById('verdictConf').textContent = d.confidence.toFixed(1) + '% confidence';

  var ve = document.getElementById('verdictEmoji');
  ve.textContent = isFake ? '🚨' : '✅';
  ve.className = 'verdict-emoji ' + (isFake ? 'fake' : 'real');

  resultCard.style.borderColor = isFake ? 'rgba(255,71,87,0.3)' : 'rgba(46,213,115,0.3)';
  resultCard.style.boxShadow = isFake
    ? '0 0 35px rgba(255,71,87,0.18), 0 8px 40px rgba(0,0,0,0.45)'
    : '0 0 35px rgba(46,213,115,0.18), 0 8px 40px rgba(0,0,0,0.45)';

  /* probability bars */
  document.getElementById('probFakePct').textContent = d.fake_probability + '%';
  document.getElementById('probRealPct').textContent = d.real_probability + '%';
  var fakeBar = document.getElementById('probFakeBar');
  var realBar = document.getElementById('probRealBar');
  fakeBar.style.width = '0%';
  realBar.style.width = '0%';
  requestAnimationFrame(function () {
    requestAnimationFrame(function () {
      fakeBar.style.width = d.fake_probability + '%';
      realBar.style.width = d.real_probability + '%';
    });
  });

  /* features */
  var feats = [
    { label: 'CAPS Ratio',        value: (d.features.caps_ratio * 100).toFixed(1) + '%', flag: d.features.caps_ratio > 0.12 },
    { label: 'Exclamations',      value: d.features.exclamation_count,  flag: d.features.exclamation_count > 1 },
    { label: 'Sensational Words', value: d.features.sensational_words,  flag: d.features.sensational_words > 0 },
    { label: 'ALL CAPS Words',    value: d.features.caps_words,         flag: d.features.caps_words > 2 },
    { label: 'Word Count',        value: d.features.word_count,         flag: false },
    { label: 'Questions',         value: d.features.question_count,     flag: d.features.question_count > 2 },
  ];
  document.getElementById('featureGrid').innerHTML = feats.map(function (f) {
    return '<div class="feature-cell ' + (f.flag ? 'flagged' : '') + '">'
      + '<div class="feature-value">' + f.value + '</div>'
      + '<div class="feature-name">' + f.label + '</div>'
      + (f.flag ? '<div class="feature-warn">⚠ suspicious</div>' : '')
      + '</div>';
  }).join('');

  /* reasons */
  document.getElementById('reasonsList').innerHTML = d.reasons.map(function (r) {
    return '<div class="reason-item ' + (isFake ? 'fake' : 'real') + '">'
      + '<span class="reason-icon">' + (isFake ? '⚠' : '✓') + '</span>'
      + r + '</div>';
  }).join('');

  resultCard.style.display = 'block';
  resultCard.classList.remove('result-card');
  void resultCard.offsetWidth;
  resultCard.classList.add('result-card');
}

/* ── Stats ────────────────────────────────────── */
function fetchStats() {
  fetch('/ml/stats')
    .then(function (r) { return r.json(); })
    .then(function (d) {
      document.getElementById('statTotal').textContent = d.total_analyzed;
      document.getElementById('statFake').textContent  = d.fake_count;
      document.getElementById('statReal').textContent  = d.real_count;
      document.getElementById('statConf').textContent  = d.avg_confidence + '%';
      statsRow.style.display = 'grid';
    })
    .catch(function () {});
}

/* ── History ──────────────────────────────────── */
function fetchHistory() {
  fetch('/ml/history')
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var list = d.history || [];
      if (!list.length) return;
      document.getElementById('historyCount').textContent =
        list.length + ' entr' + (list.length === 1 ? 'y' : 'ies');
      document.getElementById('historyList').innerHTML = list.map(function (h) {
        var isFake = h.label === 'FAKE';
        var time = new Date(h.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        return '<div class="history-item ' + (isFake ? 'fake' : 'real') + '">'
          + '<div class="history-avatar ' + (isFake ? 'fake' : 'real') + '">' + (isFake ? '🚨' : '✅') + '</div>'
          + '<div class="history-body">'
          + '<div class="history-meta">'
          + '<span class="history-pill ' + (isFake ? 'fake' : 'real') + '">' + h.label + '</span>'
          + '<span class="history-conf">' + h.confidence + '% confidence</span>'
          + '</div>'
          + '<div class="history-text">' + h.text + '</div>'
          + '</div>'
          + '<div class="history-time">' + time + '</div>'
          + '</div>';
      }).join('');
      historyCard.style.display = 'block';
    })
    .catch(function () {});
}

/* ── Init ─────────────────────────────────────── */
fetchStats();
fetchHistory();
