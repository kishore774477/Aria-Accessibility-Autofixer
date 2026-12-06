// Issue messages and fix descriptions quote snippets of the SCANNED HTML
// (e.g. "<img src=...> has no alt attribute") -- inserting that
// unescaped via innerHTML would make the browser actually parse/render
// the quoted markup (an early version of this dashboard did exactly
// that, and genuinely fetched an image named in a sample page's own
// issue message). Everything dynamic is escaped before going into
// innerHTML.
function escapeHtml(str) {
  return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    if (btn.dataset.tab === 'accuracy') loadSweep();
  });
});

function renderIssues(container, issues) {
  if (issues.length === 0) {
    container.innerHTML = '<p class="hint" style="color:#5fd0a0">No issues detected.</p>';
    return;
  }
  container.innerHTML = issues.map((i) => `
    <div class="issue ${i.severity}">
      ${escapeHtml(i.message)}
      <span class="fixable-tag ${i.fixable ? 'yes' : 'no'}">${i.fixable ? 'auto-fixable' : 'needs human'}</span>
      <span class="wcag">${escapeHtml(i.wcag)}</span>
    </div>`).join('');
}

async function loadSamples() {
  const meta = await (await fetch('/api/meta')).json();
  const select = document.getElementById('sampleSelect');
  select.innerHTML += meta.samples.map((s) => `<option value="${s}">${s.replace(/_/g, ' ')}</option>`).join('');
  select.addEventListener('change', async () => {
    if (!select.value) return;
    const data = await (await fetch(`/api/sample/${select.value}`)).json();
    document.getElementById('htmlInput').value = data.html;
    scanOnly();
  });
  if (meta.samples.length) {
    select.value = meta.samples[0];
    const data = await (await fetch(`/api/sample/${meta.samples[0]}`)).json();
    document.getElementById('htmlInput').value = data.html;
  }
}

async function scanOnly() {
  const html = document.getElementById('htmlInput').value;
  const r = await fetch('/api/scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ html }) });
  const data = await r.json();
  document.getElementById('scoreMetrics').innerHTML = `
    <div class="metric ${data.score >= 90 ? 'good' : 'bad'}"><div class="v">${data.score}</div><div class="k">accessibility score</div></div>
    <div class="metric"><div class="v">${data.issues.length}</div><div class="k">issues found</div></div>
  `;
  renderIssues(document.getElementById('issuesBefore'), data.issues);
  document.getElementById('afterPanel').innerHTML = '<p class="hint">Click "Scan &amp; auto-fix" to see the fixed HTML and remaining issues.</p>';
}

async function scanAndFix() {
  const html = document.getElementById('htmlInput').value;
  const r = await fetch('/api/fix', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ html }) });
  const data = await r.json();

  document.getElementById('scoreMetrics').innerHTML = `
    <div class="metric bad"><div class="v">${data.before.score}</div><div class="k">score before</div></div>
    <div class="metric good"><div class="v">${data.after.score}</div><div class="k">score after</div></div>
    <div class="metric"><div class="v">${data.before.issues.length - data.after.issues.length}</div><div class="k">issues resolved</div></div>
  `;
  renderIssues(document.getElementById('issuesBefore'), data.before.issues);

  const after = document.getElementById('afterPanel');
  after.innerHTML = `
    <h3 style="font-size:12px;color:#8a96a3;margin:0 0 6px">Fix log</h3>
    ${data.fix_records.map((r) => `<div class="fix-record ${r.needs_human_review ? 'review' : ''}">${escapeHtml(r.description)}${r.needs_human_review ? ' <strong>(needs human review)</strong>' : ' <strong>(verified)</strong>'}</div>`).join('') || '<p class="hint">No fixable issues.</p>'}
    <h3 style="font-size:12px;color:#8a96a3;margin:12px 0 6px">Remaining issues</h3>
    <div id="remainingIssues"></div>
    <h3 style="font-size:12px;color:#8a96a3;margin:12px 0 6px">Fixed HTML</h3>
    <pre>${escapeHtml(data.fixed_html)}</pre>
  `;
  renderIssues(document.getElementById('remainingIssues'), data.after.issues);
}

async function loadSweep() {
  const data = await (await fetch('/api/sweep')).json();
  const d = data.detection;
  const f = data.fixes;
  const pageRows = d.pages.map((p) => `
    <tr><td>${escapeHtml(p.page)}</td><td>${escapeHtml(p.detected.join(', '))}</td>
    <td class="${p.false_positives.length ? 'bad' : ''}">${escapeHtml(p.false_positives.join(', ')) || '—'}</td>
    <td class="${p.false_negatives.length ? 'bad' : ''}">${escapeHtml(p.false_negatives.join(', ')) || '—'}</td></tr>`).join('');
  const fixRows = f.pages.map((p) => `<tr><td>${escapeHtml(p.page)}</td><td>${p.before_score}</td><td>${p.after_score}</td><td>${p.issues_before} → ${p.issues_after}</td></tr>`).join('');
  document.getElementById('sweepOut').innerHTML = `
    <div class="metric-row">
      <div class="metric good"><div class="v">${d.precision}</div><div class="k">detection precision</div></div>
      <div class="metric good"><div class="v">${d.recall}</div><div class="k">detection recall</div></div>
      <div class="metric good"><div class="v">${f.fix_resolution_rate_pct}%</div><div class="k">fix resolution rate</div></div>
    </div>
    <h3 style="font-size:13px;color:#8a96a3">Detection per sample</h3>
    <table><thead><tr><th>Page</th><th>Detected</th><th>False positives</th><th>False negatives</th></tr></thead><tbody>${pageRows}</tbody></table>
    <h3 style="font-size:13px;color:#8a96a3;margin-top:14px">Before/after score per sample</h3>
    <table><thead><tr><th>Page</th><th>Before</th><th>After</th><th>Issues</th></tr></thead><tbody>${fixRows}</tbody></table>
  `;
}

document.getElementById('btnScan').addEventListener('click', scanOnly);
document.getElementById('btnFix').addEventListener('click', scanAndFix);
loadSamples().then(scanOnly);
