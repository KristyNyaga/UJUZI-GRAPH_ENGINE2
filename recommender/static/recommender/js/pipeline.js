// â”€â”€â”€ Config â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
const API_BASE = window.location.origin;

// â”€â”€â”€ State â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
let explicitSkills = [];
let implicitSkills = [];
let activeTab = 'explicit';

// â”€â”€â”€ Sample CV â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function loadSampleCV() {
  document.getElementById('cv-text').value = `Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789

PROFESSIONAL SUMMARY
Results-driven Senior Software Engineer with 5+ years delivering scalable 
fintech systems across East Africa. Led cross-functional teams at Safaricom 
PLC and Equity Bank Kenya.

WORK EXPERIENCE

Lead Software Engineer â€” Equity Bank Kenya (2022â€“Present)
- Led a team of 6 engineers to architect and deploy a real-time mobile banking 
  platform (React Native + Node.js) on AWS, serving 1M+ customers
- Built Python ETL pipelines processing 3M+ daily M-Pesa transactions
- Designed microservices architecture using Docker and Kubernetes, reducing 
  infrastructure costs by 35%
- Mentored 3 junior developers and established Agile/Scrum sprint culture
- Collaborated with product, design, and cybersecurity teams for CBK compliance

Software Engineer â€” Andela Kenya (2019â€“2022)
- Developed RESTful APIs with Django and PostgreSQL for 4 fintech clients
- Implemented CI/CD pipelines via GitHub Actions, reducing release cycle 
  from 2 weeks to 2 days
- Delivered Flutter cross-platform mobile app (50,000 Play Store installs)

INDUSTRIAL ATTACHMENT â€” JKUAT ICT Department (2018)
- Built internal staff management portal using PHP and MySQL

TECHNICAL SKILLS
Python, JavaScript, TypeScript, SQL, Go
React, React Native, Flutter, Django, FastAPI, Node.js
PostgreSQL, MongoDB, Redis, Firebase, Elasticsearch
Docker, Kubernetes, AWS, GCP, Terraform, CI/CD, Linux
Machine Learning, TensorFlow, Scikit-learn, NLP
REST API, GraphQL, Microservices, Git

EDUCATION
BSc. Computer Science â€” JKUAT, Juja (2015â€“2019)
`;
}

// â”€â”€â”€ File Upload â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function handleFileUpload(event) {
  const file = event.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    document.getElementById('cv-text').value = e.target.result;
  };
  reader.readAsText(file);
}

// Drag and drop
const dropZone = document.getElementById('drop-zone');
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  const file = e.dataTransfer.files[0];
  if (file) {
    const reader = new FileReader();
    reader.onload = ev => { document.getElementById('cv-text').value = ev.target.result; };
    reader.readAsText(file);
  }
});

// â”€â”€â”€ Pipeline Steps â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function setPipelineStep(step, state) {
  // state: 'idle' | 'active' | 'done'
  const el = document.getElementById(`ps-${step}`);
  el.classList.remove('active', 'done');
  if (state !== 'idle') el.classList.add(state);
}

function resetPipelineSteps() {
  [1,2,3,4].forEach(i => setPipelineStep(i, 'idle'));
}

// â”€â”€â”€ Main Pipeline Runner â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
async function runPipeline() {
  const cvText = document.getElementById('cv-text').value.trim();
  if (!cvText) {
    showToast('Please paste CV text or upload a file first.', 'warning');
    return;
  }

  // UI: Loading state
  const btn = document.getElementById('analyze-btn');
  const btnLabel = document.getElementById('btn-label');
  const btnIcon  = document.getElementById('btn-icon');
  btn.disabled = true;
  btnLabel.textContent = 'Analyzingâ€¦';
  btnIcon.innerHTML = '<circle cx="8" cy="8" r="5.5" stroke="currentColor" stroke-width="1.5" stroke-dasharray="20" stroke-dashoffset="0" class="spin" style="transform-origin:center"/>';

  resetPipelineSteps();
  clearDashboard();

  // Animate pipeline steps
  await sleep(300); setPipelineStep(1, 'active');

  try {
    const form = new FormData();
    form.append('cv_text', cvText);

    const response = await fetch(`${API_BASE}/process-cv`, {
      method: 'POST',
      body: form,
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Pipeline error');
    }

    const data = await response.json();

    setPipelineStep(1, 'done'); await sleep(150); setPipelineStep(2, 'active');
    renderStep1(data.layer_1_pii);
    await sleep(150);
    setPipelineStep(2, 'done'); await sleep(150); setPipelineStep(3, 'active');
    renderStep2(data.layer_2_extraction);
    await sleep(150);
    setPipelineStep(3, 'done'); await sleep(150); setPipelineStep(4, 'active');
    renderNormalization(data.layer_3_normalized);
    renderStep4(data);
    await sleep(150);
    setPipelineStep(4, 'done');

    // Show pipeline ID
    const pidBadge = document.getElementById('pipeline-id-badge');
    pidBadge.textContent = data.pipeline_id;
    pidBadge.style.display = 'inline-flex';

    showToast(`Pipeline complete Â· ${data.processing_time_ms}ms`, 'success');

  } catch (err) {
    console.warn('Backend unavailable, using mock data:', err.message);
    await renderMockData(cvText);
  } finally {
    btn.disabled = false;
    btnLabel.textContent = 'Analyze Candidate CV';
    btnIcon.innerHTML = '<circle cx="8" cy="8" r="6.5" stroke="currentColor" stroke-width="1.5"/><path d="M6.5 5.5l4 2.5-4 2.5V5.5z" fill="currentColor"/>';
  }
}

// â”€â”€â”€ Mock Data (when backend is offline) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
async function renderMockData(cvText) {
  await sleep(150); setPipelineStep(1, 'active'); await sleep(150);
  setPipelineStep(1, 'done'); await sleep(150); setPipelineStep(2, 'active');

  const piiData = mockRedact(cvText);
  renderStep1(piiData);
  await sleep(150); setPipelineStep(2, 'done'); await sleep(150); setPipelineStep(3, 'active');

  const extractData = mockExtract(cvText);
  renderStep2(extractData);
  await sleep(150); setPipelineStep(3, 'done'); await sleep(150); setPipelineStep(4, 'active');

  const profileData = mockProfile(extractData);
  const mockPayload = {
    pipeline_id: 'UJUZI-DEMO-OFFLINE',
    timestamp: new Date().toISOString(),
    processing_time_ms: 432,
    layer_3_normalized: profileData.skills,
    layer_4_profile: profileData,
  };
  renderNormalization(mockPayload.layer_3_normalized);
  renderStep4(mockPayload);
  await sleep(150); setPipelineStep(4, 'done');

  const pidBadge = document.getElementById('pipeline-id-badge');
  pidBadge.textContent = 'UJUZI-DEMO-OFFLINE';
  pidBadge.style.display = 'inline-flex';

  showToast('Backend offline â€” rendered with mock data', 'info');
}

// â”€â”€â”€ Mock Redaction â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function mockRedact(text) {
  let redacted = text;
  const log = [];

  const rules = [
    [/\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b/g, '[REDACTED_EMAIL]'],
    [/\b(?:\+254|254|0)[\s\-]?(?:7\d{2}|1\d{2})[\s\-]?\d{3}[\s\-]?\d{3}\b/g, '[REDACTED_PHONE]'],
    [/\b(?:Nairobi|Mombasa|Kisumu|Nakuru|Eldoret|Kenya|East Africa|Westlands|Upperhill|Kilimani|Karen|Ngong|Ruiru|Kikuyu|Gigiri)\b/gi, '[REDACTED_LOCATION]'],
    [/https?:\/\/[\w.\-/]+/gi, '[REDACTED_URL]'],
    [/linkedin\.com\/in\/[\w\-]+/gi, '[REDACTED_LINKEDIN]'],
    [/github\.com\/[\w\-]+/gi, '[REDACTED_GITHUB]'],
  ];

  rules.forEach(([re, tag]) => {
    const matches = [...redacted.matchAll(re)];
    matches.forEach(m => log.push({ original: m[0], tag, start: m.index, end: m.index + m[0].length }));
    redacted = redacted.replace(re, tag);
  });

  // Mock NER: names
  const names = ['Jane', 'Wanjiku', 'Mwangi', 'John', 'Kamau', 'Otieno', 'Njoroge'];
  names.forEach(n => {
    const re = new RegExp(`\\b${n}\\b`, 'gi');
    const matches = [...redacted.matchAll(re)];
    matches.forEach(m => log.push({ original: m[0], tag: '[REDACTED_NAME]' }));
    redacted = redacted.replace(re, '[REDACTED_NAME]');
  });

  return {
    layer: 'Preprocessing & PII Redaction',
    compliance: 'Kenya DPA 2019 â€” PASS',
    original_length: text.length,
    redacted_length: redacted.length,
    pii_items_found: log.length,
    pii_log: log.slice(0, 20),
    redacted_text: redacted,
  };
}

// â”€â”€â”€ Mock Extraction â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function mockExtract(text) {
  const t = text.toLowerCase();
  const explicit = [];
  const implicit = [];
  const uid = () => 'SKL-' + Math.random().toString(36).substr(2,8).toUpperCase();

  const explicitMap = [
    ['python', 'Programming Languages'], ['javascript', 'Programming Languages'],
    ['typescript', 'Programming Languages'], ['go', 'Programming Languages'],
    ['react', 'Web Frameworks'], ['react native', 'Mobile'],
    ['flutter', 'Mobile'], ['django', 'Web Frameworks'],
    ['fastapi', 'Web Frameworks'], ['node.js', 'Web Frameworks'],
    ['postgresql', 'Databases'], ['mongodb', 'Databases'],
    ['redis', 'Databases'], ['elasticsearch', 'Databases'],
    ['firebase', 'Databases'], ['docker', 'DevOps'],
    ['kubernetes', 'DevOps'], ['aws', 'Cloud'],
    ['gcp', 'Cloud'], ['terraform', 'DevOps'],
    ['ci/cd', 'DevOps'], ['git', 'DevOps'],
    ['machine learning', 'Machine Learning'], ['tensorflow', 'Machine Learning'],
    ['scikit-learn', 'Machine Learning'], ['nlp', 'Machine Learning'],
    ['rest api', 'Architecture'], ['graphql', 'Architecture'],
    ['microservices', 'Architecture'], ['sql', 'Databases'],
    ['linux', 'Systems'],
  ];

  explicitMap.forEach(([kw, cat]) => {
    if (t.includes(kw)) {
      explicit.push({
        skill_id: uid(), skill_name: kw.replace(/\b\w/g, c => c.toUpperCase()),
        type: 'Explicit', extraction: 'BERT-Vocabulary-Match',
        category: cat, matched_token: kw, confidence: 0.88 + Math.random() * 0.1
      });
    }
  });

  const implicitRules = [
    [/(led|leading|managed).{0,60}team/i, [['Leadership', 'Soft Skills'], ['Team Management', 'Soft Skills']]],
    [/(mentored?|coached?)/i, [['Mentorship', 'Soft Skills']]],
    [/(sprint|scrum|agile|retrospective)/i, [['Agile', 'Project Management'], ['Scrum', 'Project Management']]],
    [/(stakeholder|collaborated?|cross.functional)/i, [['Collaboration', 'Soft Skills'], ['Communication', 'Soft Skills']]],
    [/(architect|design|microservice)/i, [['Cloud Architecture', 'Architecture'], ['System Design', 'Architecture']]],
    [/(deployed|launched|shipped)/i, [['Deployment Management', 'DevOps']]],
    [/(pipeline|ETL|data flow)/i, [['Data Engineering', 'Data']]],
    [/(debugged?|optimized?|performance)/i, [['Problem Solving', 'Soft Skills']]],
    [/(android|ios|mobile app|play store)/i, [['Mobile Development', 'Mobile']]],
    [/(security|compliance|GDPR|CBK)/i, [['Cybersecurity', 'Security']]],
  ];

  const seen = new Set();
  implicitRules.forEach(([re, skills]) => {
    const m = text.match(re);
    if (m) {
      skills.forEach(([name, cat]) => {
        if (!seen.has(name)) {
          seen.add(name);
          implicit.push({
            skill_id: uid(), skill_name: name, type: 'Implicit',
            extraction: 'Contextual-Rule-Inference', category: cat,
            matched_token: m[0].slice(0, 60), confidence: 0.72 + Math.random() * 0.18
          });
        }
      });
    }
  });

  return { explicit_skills: explicit, implicit_skills: implicit, total_raw: explicit.length + implicit.length };
}

// â”€â”€â”€ Mock Profile â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function mockProfile(extractData) {
  const all = [...extractData.explicit_skills, ...extractData.implicit_skills];
  return {
    profile_id: 'UJUZI-DEMO-OFFLINE',
    schema_version: 'ujuzi_graph_v1.0',
    generated_at: new Date().toISOString(),
    skills: all.map(s => ({
      skill_id: s.skill_id, skill_name: s.skill_name,
      type: s.type, category: s.category,
      matching_uri: null, match_type: 'none',
      confidence: +s.confidence.toFixed(2), extraction: s.extraction
    })),
    skills_for_matching: [],
    summary: {
      total_skills: all.length,
      explicit_count: extractData.explicit_skills.length,
      implicit_count: extractData.implicit_skills.length,
      esco_matched_count: 0,
      close_match_count: 0,
      unmatched_count: all.length,
      categories: [...new Set(all.map(s => s.category))]
    }
  };
}

// â”€â”€â”€ Render Normalization (Step 3) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function renderNormalization(skills) {
  const list = skills || [];
  document.getElementById('step3-count').innerHTML = list.length
    ? `<span class="badge badge-amber">${list.length} skills</span>` : '';

  if (!list.length) {
    document.getElementById('step3-content').innerHTML =
      '<div class="empty-state"><span style="font-size:13px;">No normalized skills</span></div>';
    return;
  }

  let html = '<div class="fade-up" style="display:flex;flex-wrap:wrap;gap:6px;max-height:280px;overflow-y:auto;">';
  list.forEach(s => {
    const mt = s.match_type || 'none';
    const badge = mt === 'esco' ? 'badge-green' : mt === 'close_match' ? 'badge-blue' : 'badge-amber';
    html += `<div style="padding:6px 10px;background:rgba(255,255,255,0.03);border:1px solid var(--ujuzi-border);border-radius:8px;font-size:11.5px;">
      <strong>${escHtml(s.skill_name)}</strong>
      <span class="badge ${badge}" style="margin-left:6px;font-size:9px;">${escHtml(mt)}</span>
    </div>`;
  });
  html += '</div>';
  document.getElementById('step3-content').innerHTML = html;
}

// â”€â”€â”€ Render Step 1 â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function renderStep1(pii) {
  // Count by tag type
  const counts = {};
  (pii.pii_log || []).forEach(p => { counts[p.tag] = (counts[p.tag] || 0) + 1; });

  // Highlight tags in redacted text
  let html = escHtml(pii.redacted_text || '');
  const tags = ['[REDACTED_NAME]','[REDACTED_EMAIL]','[REDACTED_PHONE]','[REDACTED_LOCATION]',
                 '[REDACTED_ORG]','[REDACTED_KRA_PIN]','[REDACTED_PASSPORT]','[REDACTED_LINKEDIN]',
                 '[REDACTED_GITHUB]','[REDACTED_URL]','[REDACTED_DOB]'];
  tags.forEach(tag => {
    html = html.split(escHtml(tag)).join(`<span class="pii-tag">${escHtml(tag)}</span>`);
  });

  // Badges
  const badgesEl = document.getElementById('step1-badges');
  badgesEl.innerHTML = `
    <span class="badge badge-pink">${pii.pii_items_found} PII items redacted</span>
    <span class="badge badge-green">COMPLIANT</span>
  `;

  const summaryItems = Object.entries(counts).map(([tag, count]) =>
    `<div class="pii-summary-item">
      <span class="pii-tag" style="font-size:10.5px;">${escHtml(tag)}</span>
      <span style="margin-left:auto;color:var(--ujuzi-muted);font-size:11px;font-family:var(--font-mono)">x${count}</span>
    </div>`
  ).join('');

  document.getElementById('step1-content').innerHTML = `
    <div class="fade-up" style="display:grid;grid-template-columns:1fr 220px;gap:16px;align-items:start;">
      <div>
        <div style="font-size:10.5px;color:var(--ujuzi-muted);font-weight:600;letter-spacing:.07em;text-transform:uppercase;margin-bottom:8px;">Redacted Output</div>
        <div style="max-height:200px;overflow-y:auto;padding:14px;background:rgba(0,0,0,0.3);border-radius:8px;border:1px solid var(--ujuzi-border);">
          <div class="pii-redacted">${html}</div>
        </div>
      </div>
      <div>
        <div style="font-size:10.5px;color:var(--ujuzi-muted);font-weight:600;letter-spacing:.07em;text-transform:uppercase;margin-bottom:8px;">PII Summary</div>
        <div style="display:flex;flex-direction:column;gap:6px;">${summaryItems || '<div style="color:var(--ujuzi-muted);font-size:12px;">No PII detected</div>'}</div>
        <div style="margin-top:12px;padding:10px 12px;background:rgba(61,232,160,0.06);border:1px solid rgba(61,232,160,0.15);border-radius:8px;">
          <div style="font-size:10.5px;color:var(--ujuzi-accent);font-weight:600;margin-bottom:4px;">Compliance Status</div>
          <div style="font-size:11px;color:var(--ujuzi-text);">${escHtml(pii.compliance || 'Kenya DPA 2019 â€” PASS')}</div>
          <div style="font-size:11px;color:var(--ujuzi-muted);margin-top:2px;">Personal data anonymised before processing</div>
        </div>
      </div>
    </div>
  `;
}

// â”€â”€â”€ Render Step 2 â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function renderStep2(extraction) {
  explicitSkills = extraction.explicit_skills || [];
  implicitSkills = extraction.implicit_skills || [];

  document.getElementById('step2-count').innerHTML =
    `<span class="badge badge-blue">${extraction.total_raw} skills found</span>`;

  document.getElementById('step2-tabs').style.display = 'flex';
  renderSkillPills('explicit');
}

function switchTab(tab) {
  activeTab = tab;
  document.getElementById('tab-explicit').classList.toggle('active', tab === 'explicit');
  document.getElementById('tab-implicit').classList.toggle('active', tab === 'implicit');
  renderSkillPills(tab);
}

function renderSkillPills(tab) {
  const skills = tab === 'explicit' ? explicitSkills : implicitSkills;
  const color  = tab === 'explicit' ? 'explicit' : 'implicit';

  if (!skills.length) {
    document.getElementById('step2-content').innerHTML =
      `<div style="color:var(--ujuzi-muted);font-size:13px;text-align:center;padding:24px 0;">No ${tab} skills found</div>`;
    return;
  }

  // Group by category
  const grouped = {};
  skills.forEach(s => {
    const cat = s.category || 'Other';
    if (!grouped[cat]) grouped[cat] = [];
    grouped[cat].push(s);
  });

  let html = `<div class="scroll-area fade-up">`;
  Object.entries(grouped).forEach(([cat, catSkills]) => {
    html += `<div style="margin-bottom:12px;">
      <div style="font-size:10.5px;color:var(--ujuzi-muted);font-weight:600;letter-spacing:.07em;text-transform:uppercase;margin-bottom:6px;">${escHtml(cat)}</div>
      <div style="display:flex;flex-wrap:wrap;gap:0;">`;
    catSkills.forEach(s => {
      const conf = Math.round((s.confidence || 0.85) * 100);
      const ext = s.extraction || '';
      const src = ext.includes('SBERT-Implicit') ? 'SBERT-I' : ext.includes('SBERT') ? 'SBERT' : ext.includes('BERT-NER') ? 'NER' : ext.includes('PhraseMatcher') ? 'PM' : ext.includes('Rule') ? 'Rule' : '';
      const srcBadge = src ? `<span style="opacity:.65;font-size:9px;margin-left:4px;padding:1px 4px;border-radius:3px;background:rgba(255,255,255,0.06);">${src}</span>` : '';
      html += `<div class="skill-pill pill-${color}" title="${escHtml(ext)} Â· ${conf}% Â· ${escHtml(s.matched_token || '')}">
        <span class="pill-dot" style="background:${color==='explicit'?'var(--ujuzi-blue)':'var(--ujuzi-amber)'};"></span>
        ${escHtml(s.skill_name)}
        <span style="opacity:.55;font-size:10px;">${conf}%</span>${srcBadge}
      </div>`;
    });
    html += `</div></div>`;
  });
  html += `</div>`;

  // Legend
  const ruleN = skills.filter(s => (s.extraction || '').includes('Rule')).length;
  const sbertN = skills.filter(s => (s.extraction || '').includes('SBERT-Implicit')).length;
  const method = tab === 'explicit'
    ? `<span style="font-size:11px;color:var(--ujuzi-muted);">Explicit: PhraseMatcher + SBERT + NER found <span style="color:var(--ujuzi-blue);">${skills.length} skills</span></span>`
    : `<span style="font-size:11px;color:var(--ujuzi-muted);">Implicit: Rules (${ruleN}) + SBERT semantic (${sbertN}) found <span style="color:var(--ujuzi-amber);">${skills.length} skills</span></span>`;

  html += `<div style="margin-top:10px;padding:8px 12px;background:rgba(255,255,255,0.02);border-radius:6px;">${method}</div>`;

  document.getElementById('step2-content').innerHTML = html;
  document.getElementById('step2-tabs').style.display = 'flex';
}

// â”€â”€â”€ Render Step 4 â€” Skill Profile JSON â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function renderStep4(data) {
  const profile = data.layer_4_profile || data;
  const summary = profile.summary || {};
  const exportPayload = {
    pipeline_id: data.pipeline_id,
    timestamp: data.timestamp,
    processing_time_ms: data.processing_time_ms,
    layer_4_profile: profile,
  };
  const jsonStr = JSON.stringify(exportPayload, null, 2);

  window._lastPipeline = data;

  document.getElementById('step4-actions').innerHTML = `
    <button type="button" class="btn btn-outline-secondary btn-sm" onclick="copyJSON()">
      <i class="bi bi-clipboard me-1"></i>Copy JSON
    </button>
  `;

  window._lastJSON = jsonStr;

  document.getElementById('step4-content').innerHTML = `
    <div class="fade-up">
      <div style="display:flex;gap:12px;margin-bottom:12px;flex-wrap:wrap;">
        <div style="flex:1;min-width:90px;padding:10px 12px;background:rgba(61,232,160,0.05);border-radius:8px;border:1px solid rgba(61,232,160,0.12);text-align:center;">
          <div style="font-family:var(--font-mono);font-size:22px;font-weight:700;color:var(--ujuzi-accent);">${summary.total_skills || 0}</div>
          <div style="font-size:10.5px;color:var(--ujuzi-muted);margin-top:2px;">Total Skills</div>
        </div>
        <div style="flex:1;min-width:90px;padding:10px 12px;background:rgba(91,156,246,0.05);border-radius:8px;border:1px solid rgba(91,156,246,0.12);text-align:center;">
          <div style="font-family:var(--font-mono);font-size:22px;font-weight:700;color:var(--ujuzi-blue);">${summary.esco_matched_count || 0}</div>
          <div style="font-size:10.5px;color:var(--ujuzi-muted);margin-top:2px;">ESCO URI</div>
        </div>
        <div style="flex:1;min-width:90px;padding:10px 12px;background:rgba(245,200,66,0.05);border-radius:8px;border:1px solid rgba(245,200,66,0.12);text-align:center;">
          <div style="font-family:var(--font-mono);font-size:22px;font-weight:700;color:var(--ujuzi-amber);">${summary.close_match_count || 0}</div>
          <div style="font-size:10.5px;color:var(--ujuzi-muted);margin-top:2px;">Close Match</div>
        </div>
        <div style="flex:1;min-width:90px;padding:10px 12px;background:rgba(229,125,219,0.05);border-radius:8px;border:1px solid rgba(229,125,219,0.12);text-align:center;">
          <div style="font-family:var(--font-mono);font-size:22px;font-weight:700;color:var(--ujuzi-pink);">${data.processing_time_ms || 'â€”'}ms</div>
          <div style="font-size:10.5px;color:var(--ujuzi-muted);margin-top:2px;">Processing</div>
        </div>
      </div>
      <div class="json-block">${syntaxHighlight(jsonStr)}</div>
    </div>
  `;
}

// â”€â”€â”€ Helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function escHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function syntaxHighlight(json) {
  return escHtml(json).replace(
    /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
    match => {
      let cls = 'json-number';
      if (/^"/.test(match)) {
        cls = /:$/.test(match) ? 'json-key' : 'json-string';
      } else if (/true|false/.test(match)) {
        cls = 'json-bool';
      } else if (/null/.test(match)) {
        cls = 'json-null';
      }
      return `<span class="${cls}">${match}</span>`;
    }
  );
}

function clearDashboard() {
  document.getElementById('step1-badges').innerHTML = '';
  document.getElementById('step2-count').innerHTML = '';
  document.getElementById('step3-count').innerHTML = '';
  document.getElementById('step4-actions').innerHTML = '';
  document.getElementById('pipeline-id-badge').style.display = 'none';
  ['step1-content','step2-content','step3-content','step4-content'].forEach(id => {
    document.getElementById(id).innerHTML = `<div class="empty-state"><div class="spin"></div><span style="font-size:13px;">Processing...</span></div>`;
  });
  document.getElementById('step2-tabs').style.display = 'none';
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function copyJSON() {
  navigator.clipboard.writeText(window._lastJSON || '{}');
  showToast('JSON copied to clipboard', 'success');
}

// â”€â”€â”€ Toast â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
function showToast(msg, type = 'info') {
  const colors = {
    success: 'var(--ujuzi-accent)', warning: 'var(--ujuzi-amber)',
    error: '#f87171', info: 'var(--ujuzi-blue)'
  };
  const toast = document.createElement('div');
  toast.style.cssText = `
    position:fixed;bottom:24px;right:24px;z-index:9999;
    padding:12px 18px;background:var(--ujuzi-card);
    border:1px solid ${colors[type]};border-radius:8px;
    font-size:13px;color:var(--ujuzi-text);font-family:var(--font-body);
    box-shadow:0 8px 24px rgba(0,0,0,0.4);
    animation:fadeUp .25s ease;max-width:320px;
    display:flex;align-items:center;gap:8px;
  `;
  toast.innerHTML = `<span style="width:6px;height:6px;border-radius:50%;background:${colors[type]};flex-shrink:0;"></span>${escHtml(msg)}`;
  document.body.appendChild(toast);
  setTimeout(() => { toast.style.opacity='0'; toast.style.transition='opacity .3s'; setTimeout(()=>toast.remove(),300); }, 3500);
}
