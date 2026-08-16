/* agent · 前端逻辑：会话、SSE 流式对话、工具事件、材料库、档案 */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const MODULE_NAMES = {
    course: '课程学习',
    homework: '作业与考试',
    thesis: '论文与科研',
    general: '普通问答',
  };
  const CATEGORY_NAMES = { course: '课程', thesis: '论文', other: '其他' };

  let currentLanguage = 'zh';
  let currentTheme = 'blue';
  let currentSettings = null;

  const I18N = {
    zh: {
      brandSub: '高校学习助手', newSession: '+ 新建会话',
      sessions: '会话', materials: '材料库', profile: '学生档案', courses: '课程',
      wrongBook: '错题本', thesisProjects: '论文项目',
      upload: '↑ 上传材料', saveProfile: '保存档案', coursePlaceholder: '添加课程…',
      practice: '↻ 错题重练（随机 3 题）',
      newThesis: '＋ 新建 / 更新论文', thesisTitle: '论文题目', thesisDirection: '研究方向',
      thesisDeadline: '截止（如 2026-12-01）', saveThesis: '保存论文项目',
      inputPlaceholder: '输入问题…（Enter 发送，Shift+Enter 换行）',
      send: '发送', settings: '设置', cancel: '取消', save: '保存', close: '关闭',
      modelProvider: '模型服务商', baseUrl: 'API 地址', apiKey: 'API Key',
      chatModel: '对话模型', reasonerModel: '推理模型', language: '语言',
      permissions: '权限', permWebSearch: '联网搜索', permFile: '工作区文件读写',
      permKb: '知识库检索', permUpload: '材料上传', appearance: '外观颜色',
      thinkingEffort: '思考强度', attach: '上传文件',
      learning: '学习', applyProvider: '应用服务商',
      copy: '复制', regenerate: '重新生成', continueReply: '继续', stop: '停止',
      rename: '✎ 重命名', pin: '📌 置顶', unpin: '📌 取消置顶', clearCtx: '🧹 清空上下文', deleteSess: '🗑 删除会话',
      archive: '📦 归档', restore: '↺ 恢复', archived: '已归档', deleteConfirm: '确定删除这个会话？此操作不可恢复。',
      sessionMenu: '会话操作', thinking: '思考中', stopped: '已停止（未保存，可重新生成）', autoTheme: '跟随系统', dropHint: '松开上传到材料库',
      themeCream: '米白（默认）', themeDark: '深色', themeSage: '灰绿', themeMist: '雾蓝', themeRose: '干枯玫瑰',
      heroTitle: 'agent · 高校学习助手', heroSub: '你的专属学习伙伴：课程梳理、作业答疑、论文辅助，一站搞定。',
      cardCourse: '📚 课程学习', cardCourseDesc: '总结课件、生成笔记与思维导图', cardCoursePrompt: '帮我总结这份课件的核心概念（按《数据结构》通用内容梳理）',
      cardHomework: '✏️ 作业考试', cardHomeworkDesc: '思路引导、答案解析、错题重练', cardHomeworkPrompt: '这道题怎么做：lim x->0 sinx/x 等于多少？请先给思路引导',
      cardThesis: '📄 论文科研', cardThesisDesc: '开题、文献、润色、引用格式', cardThesisPrompt: '论文开题怎么写？我的方向是推荐系统',
      cardGeneral: '🧮 通用问答', cardGeneralDesc: '计算、搜索与日常问题', cardGeneralPrompt: '计算 6*7 等于多少，并用工具验证',
      backChat: '← 返回对话', general: '通用设置', model: '模型',
      currentStatus: '当前状态', generalHint: '模型、外观、权限、语言与学生档案请在左侧二级目录中配置；变更即时生效。',
      appearanceTheme: '主题配色', permHint: '控制 Agent 可用的能力，变更即时生效。',
      languageSelect: '界面与回复语言', profileHint: '档案会注入对话上下文，让回答更贴合你的专业背景。',
      grade: '年级',
      providerPresets: '服务商预设（一键切换）', presetName: '预设名称…',
      savePreset: '保存当前为预设', activate: '切换', deletePreset: '删除',
      welcome: '<p>你好，我是 <b>agent</b> —— 高校学习助手。</p>' +
        '<p>左侧可以新建会话、上传课程材料、维护学生档案与课程。</p>' +
        '<p>试试：<span class="kbd">帮我总结这份课件</span> · <span class="kbd">这道题怎么做</span> · ' +
        '<span class="kbd">论文开题怎么写</span> · <span class="kbd">计算 6*7</span></p>',
      emptySessions: '（暂无会话）', emptyDocs: '（尚未上传材料）', emptyCourses: '（未添加课程）',
      emptyWrong: '（做错的题会记在这里）', emptyThesis: '（暂无论文项目）', noWrong: '暂无错题',
    },
    en: {
      brandSub: 'Study Assistant', newSession: '+ New Session',
      sessions: 'Sessions', materials: 'Library', profile: 'Profile', courses: 'Courses',
      wrongBook: 'Wrong Book', thesisProjects: 'Thesis Projects',
      upload: '↑ Upload', saveProfile: 'Save Profile', coursePlaceholder: 'Add course…',
      practice: '↻ Practice wrong questions (3)',
      newThesis: '＋ New / Update Thesis', thesisTitle: 'Thesis title', thesisDirection: 'Direction',
      thesisDeadline: 'Deadline (e.g. 2026-12-01)', saveThesis: 'Save Thesis',
      inputPlaceholder: 'Ask anything… (Enter to send, Shift+Enter for newline)',
      send: 'Send', settings: 'Settings', cancel: 'Cancel', save: 'Save', close: 'Close',
      modelProvider: 'Model Provider', baseUrl: 'API Base URL', apiKey: 'API Key',
      chatModel: 'Chat model', reasonerModel: 'Reasoner model', language: 'Language',
      permissions: 'Permissions', permWebSearch: 'Web search', permFile: 'Workspace files',
      permKb: 'Knowledge base search', permUpload: 'Material upload', appearance: 'Appearance',
      thinkingEffort: 'Thinking', attach: 'Upload file',
      learning: 'Learning', applyProvider: 'Apply provider',
      copy: 'Copy', regenerate: 'Regenerate', continueReply: 'Continue', stop: 'Stop',
      rename: '✎ Rename', pin: '📌 Pin', unpin: '📌 Unpin', clearCtx: '🧹 Clear context', deleteSess: '🗑 Delete session',
      archive: '📦 Archive', restore: '↺ Restore', archived: 'Archived', deleteConfirm: 'Delete this session? This cannot be undone.',
      sessionMenu: 'Session actions', thinking: 'Thinking', stopped: 'Stopped (not saved, regenerate to retry)', autoTheme: 'Follow system', dropHint: 'Drop to upload to library',
      themeCream: 'Cream (default)', themeDark: 'Dark', themeSage: 'Sage', themeMist: 'Misty blue', themeRose: 'Dusty rose',
      heroTitle: 'agent · Study Assistant', heroSub: 'Course notes, homework help, thesis support — all in one place.',
      cardCourse: '📚 Course', cardCourseDesc: 'Summaries, notes and mind maps', cardCoursePrompt: 'Summarize the core concepts of this course',
      cardHomework: '✏️ Homework', cardHomeworkDesc: 'Guided hints, solutions, wrong-book drills', cardHomeworkPrompt: 'How to solve: lim x->0 sinx/x = ? Give hints first',
      cardThesis: '📄 Thesis', cardThesisDesc: 'Outline, literature, polishing, citations', cardThesisPrompt: 'How to write a thesis proposal? My field is recommender systems',
      cardGeneral: '🧮 General', cardGeneralDesc: 'Calculations, search and Q&A', cardGeneralPrompt: 'Calculate 6*7 and verify with a tool',
      backChat: '← Back to chat', general: 'General', model: 'Model',
      currentStatus: 'Current status', generalHint: 'Configure model, appearance, permissions, language and profile from the left menu; changes apply instantly.',
      appearanceTheme: 'Theme color', permHint: 'Control which capabilities the agent may use; changes apply instantly.',
      languageSelect: 'UI and reply language', profileHint: 'Your profile is injected into the conversation context.',
      grade: 'Grade',
      providerPresets: 'Provider presets (one-click switch)', presetName: 'Preset name…',
      savePreset: 'Save current as preset', activate: 'Switch', deletePreset: 'Delete',
      welcome: '<p>Hi, I am <b>agent</b> — your study assistant.</p>' +
        '<p>Create sessions, upload materials, and manage your profile in the sidebar.</p>' +
        '<p>Try: <span class="kbd">summarize this course</span> · <span class="kbd">how to solve this problem</span> · ' +
        '<span class="kbd">thesis outline</span> · <span class="kbd">calculate 6*7</span></p>',
      emptySessions: '(No sessions)', emptyDocs: '(No materials yet)', emptyCourses: '(No courses)',
      emptyWrong: '(Wrong questions will be saved here)', emptyThesis: '(No thesis projects)', noWrong: 'No wrong questions',
    },
  };

  function i18n(key) {
    return (I18N[currentLanguage] && I18N[currentLanguage][key]) || I18N.zh[key] || key;
  }

  function applyLanguage(lang) {
    if (lang === 'zh' || lang === 'en') currentLanguage = lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      el.textContent = i18n(el.getAttribute('data-i18n'));
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach((el) => {
      el.setAttribute('placeholder', i18n(el.getAttribute('data-i18n-placeholder')));
    });
    document.documentElement.lang = currentLanguage === 'en' ? 'en' : 'zh-CN';
  }

  const THEMES = {
    // 米白（默认 · 莫兰迪浅白米黄）
    blue:   { accent: '#9a8f74', accentStrong: '#7d735c', accentText: '#7d735c', bg: '#f6f3ec', panel: '#fdfbf6', hover: '#efeadf', input: '#faf8f2', border: '#e5ded0', borderStrong: '#d5ccb8', text: '#4a443a', dim: '#6f6859', faint: '#9a927f', gradFrom: '#b3a88c', warn: '#b48a5c', info: '#7f9aa0', accentRgb: '154,143,116' },
    // 暖深色（莫兰迪暗调）
    dark:   { accent: '#c9b48a', accentStrong: '#b09a6e', accentText: '#d6c49e', bg: '#1c1a16', panel: '#242119', hover: '#2d2920', input: '#171512', border: '#3b362b', borderStrong: '#4c4638', text: '#e9e4d8', dim: '#a49c8a', faint: '#7a7361', gradFrom: '#8d8464', warn: '#d9b36a', info: '#86a5a8', accentRgb: '201,180,138' },
    // 灰绿（鼠尾草）
    green:  { accent: '#7f8c6f', accentStrong: '#657254', accentText: '#657254', bg: '#f3f4ee', panel: '#fcfcf7', hover: '#eaece2', input: '#f7f8f2', border: '#dde2d2', borderStrong: '#c6ceb8', text: '#434a3a', dim: '#6b7460', faint: '#99a18b', gradFrom: '#99a686', warn: '#b4a05c', info: '#7f9aa0', accentRgb: '127,140,111' },
    // 雾蓝（灰蓝）
    purple: { accent: '#72879b', accentStrong: '#5b7085', accentText: '#5b7085', bg: '#f2f4f6', panel: '#fbfcfd', hover: '#e9edf0', input: '#f7f9fa', border: '#dbe1e6', borderStrong: '#c3ccd4', text: '#3f4a55', dim: '#66717c', faint: '#98a2ab', gradFrom: '#8da0b3', warn: '#b49c5c', info: '#7fa0a0', accentRgb: '114,135,155' },
    // 干枯玫瑰（豆沙粉）
    orange: { accent: '#b28482', accentStrong: '#966a68', accentText: '#966a68', bg: '#f9f5f3', panel: '#fdfbfa', hover: '#f3ece9', input: '#faf7f5', border: '#e9dedb', borderStrong: '#d8c4c0', text: '#4c403e', dim: '#776866', faint: '#a4938f', gradFrom: '#c59a97', warn: '#b48a5c', info: '#7f9aa0', accentRgb: '178,132,130' },
  };

  function resolveTheme(name) {
    if (name !== 'auto') return name;
    try {
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'blue';
    } catch (e) { return 'blue'; }
  }

  function applyTheme(name) {
    currentTheme = THEMES[name] ? name : 'blue';
    const eff = resolveTheme(currentTheme);
    const t = THEMES[eff];
    const root = document.documentElement.style;
    root.setProperty('--accent', t.accent);
    root.setProperty('--accent-strong', t.accentStrong);
    root.setProperty('--accent-text', t.accentText);
    root.setProperty('--accent-rgb', t.accentRgb);
    root.setProperty('--accent-dim', 'rgba(' + t.accentRgb + ', 0.12)');
    root.setProperty('--bg', t.bg);
    root.setProperty('--bg-panel', t.panel);
    root.setProperty('--bg-hover', t.hover);
    root.setProperty('--bg-input', t.input);
    root.setProperty('--border', t.border);
    root.setProperty('--border-strong', t.borderStrong);
    root.setProperty('--text', t.text);
    root.setProperty('--text-dim', t.dim);
    root.setProperty('--text-faint', t.faint);
    root.setProperty('--btn-grad-from', t.gradFrom);
    root.setProperty('--warn', t.warn);
    root.setProperty('--info', t.info);
    document.querySelectorAll('.swatch').forEach((b) => b.classList.toggle('active', b.dataset.theme === name));
  }

  if (window.matchMedia) {
    try {
      window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
        if (currentTheme === 'auto') applyTheme('auto');
      });
    } catch (e) { /* ignore */ }
  }

  let currentSessionId = null;
  let sending = false;
  let connTimer = null;

  /* ── 基础工具 ─────────────────────────────────── */

  async function api(path, opts = {}) {
    const res = await fetch(path, opts);
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const body = await res.json();
        if (body && body.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
      } catch (e) { /* ignore */ }
      throw new Error(detail);
    }
    return res;
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  /* 数学公式与 Markdown 渲染：
     先把 $..$ / $$..$$ 数学段拆出来用 KaTeX 渲染，其余交给 marked；
     任一环节缺失/失败都安全降级为纯文本。 */
  function splitMath(text) {
    const parts = [];
    const re = /\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$/g;
    let last = 0;
    let m;
    while ((m = re.exec(text)) !== null) {
      if (m.index > last) parts.push({ type: 'text', content: text.slice(last, m.index) });
      parts.push({ type: 'math', display: !!m[1], content: (m[1] || m[2]).trim() });
      last = m.index + m[0].length;
    }
    if (last < text.length) parts.push({ type: 'text', content: text.slice(last) });
    return parts;
  }

  function renderMath(content, display) {
    try {
      return window.katex.renderToString(content, {
        displayMode: display,
        throwOnError: false,
        strict: false,
      });
    } catch (e) {
      return display ? '$$' + content + '$$' : '$' + content + '$';
    }
  }

  function renderMarkdown(text) {
    let source = text;
    if (window.katex) {
      source = splitMath(text)
        .map((p) => (p.type === 'math' ? renderMath(p.content, p.display) : p.content))
        .join('');
    }
    if (window.marked) {
      try { return window.marked.parse(source); } catch (e) { /* fall through */ }
    }
    // 极简兜底：转义 + 换行
    return escapeHtml(text).replace(/\n/g, '<br>');
  }

  function scrollBottom(el) {
    el.scrollTop = el.scrollHeight;
  }

  function setConn(ok) {
    const el = $('conn-status');
    el.className = 'conn ' + (ok ? 'ok' : 'err');
    el.title = ok ? '服务连接正常' : '服务连接失败';
  }

  /* ── 会话 ─────────────────────────────────────── */

  async function refreshSessions() {
    const list = await (await api('/api/sessions')).json();
    const archived = await (await api('/api/sessions?archived=true')).json();
    const ul = $('session-list');
    ul.innerHTML = '';

    if (!list.length && !archived.length) {
      const li = document.createElement('li');
      li.className = 'empty';
      li.textContent = i18n('emptySessions');
      ul.appendChild(li);
      return;
    }

    // 未归档会话：悬停显示 归档 / 删除
    for (const s of list) {
      const li = document.createElement('li');
      li.title = s.id;
      li.classList.toggle('active', s.id === currentSessionId);
      const title = document.createElement('span');
      title.textContent = (s.pinned ? '📌 ' : '') + (s.title || '新会话');
      title.style.overflow = 'hidden';
      title.style.textOverflow = 'ellipsis';
      li.appendChild(title);
      const arch = document.createElement('span');
      arch.className = 'del';
      arch.textContent = '📦';
      arch.title = i18n('archive');
      arch.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/sessions/' + s.id, {
          method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ archived: true }),
        });
        if (s.id === currentSessionId) await newSession();
        refreshSessions();
      });
      li.appendChild(arch);
      const del = document.createElement('span');
      del.className = 'del';
      del.textContent = '×';
      del.title = i18n('deleteSess');
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!confirm(i18n('deleteConfirm'))) return;
        await api('/api/sessions/' + s.id, { method: 'DELETE' });
        if (s.id === currentSessionId) await newSession();
        refreshSessions();
      });
      li.appendChild(del);
      li.addEventListener('click', () => selectSession(s.id));
      ul.appendChild(li);
    }

    // 归档会话（可折叠）
    if (archived.length) {
      const wrap = document.createElement('li');
      wrap.className = 'archive-toggle';
      const label = document.createElement('span');
      label.textContent = '🗄 ' + i18n('archived') + ' (' + archived.length + ')';
      wrap.appendChild(label);
      const body = document.createElement('ul');
      body.className = 'list archive-list';
      body.hidden = true;
      for (const s of archived) {
        const li = document.createElement('li');
        li.title = s.id;
        const t = document.createElement('span');
        t.textContent = s.title || '新会话';
        t.style.overflow = 'hidden';
        t.style.textOverflow = 'ellipsis';
        li.appendChild(t);
        const res = document.createElement('span');
        res.className = 'del';
        res.textContent = '↺';
        res.title = i18n('restore');
        res.addEventListener('click', async (e) => {
          e.stopPropagation();
          await api('/api/sessions/' + s.id, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ archived: false }),
          });
          refreshSessions();
        });
        li.appendChild(res);
        const del = document.createElement('span');
        del.className = 'del';
        del.textContent = '×';
        del.title = i18n('deleteSess');
        del.addEventListener('click', async (e) => {
          e.stopPropagation();
          if (!confirm(i18n('deleteConfirm'))) return;
          await api('/api/sessions/' + s.id, { method: 'DELETE' });
          refreshSessions();
        });
        li.appendChild(del);
        li.addEventListener('click', () => selectSession(s.id));
        body.appendChild(li);
      }
      wrap.addEventListener('click', () => { body.hidden = !body.hidden; });
      ul.appendChild(wrap);
      ul.appendChild(body);
    }
  }

  async function newSession() {
    const s = await (await api('/api/sessions', { method: 'POST' })).json();
    await selectSession(s.id);
  }

  async function selectSession(id) {
    currentSessionId = id;
    const s = await (await api('/api/sessions/' + id)).json();
    $('session-title').textContent = (s.pinned ? '📌 ' : '') + (s.title || '新会话');
    const badge = $('module-badge');
    if (s.module && MODULE_NAMES[s.module]) {
      badge.textContent = MODULE_NAMES[s.module];
      badge.hidden = false;
    } else {
      badge.hidden = true;
    }
    const box = $('messages');
    box.innerHTML = '';
    const msgs = s.messages || [];
    for (let i = 0; i < msgs.length; i++) {
      const m = msgs[i];
      if (m.role === 'user') appendUser(m.content, false);
      else if (m.role === 'assistant') appendAssistant(m.content, { isLast: i === msgs.length - 1 });
    }
    if (!msgs.length) box.appendChild(welcome());
    scrollBottom(box);
    refreshContext();
    refreshSessions();
  }

  async function refreshContext() {
    if (!currentSessionId) return;
    try {
      const c = await (await api('/api/sessions/' + currentSessionId + '/context')).json();
      const used = (c.estimated_tokens / 1000).toFixed(1);
      const max = c.context_window >= 1000 ? (c.context_window / 1000).toFixed(0) + 'k' : String(c.context_window);
      $('context-meter').textContent = 'ctx ' + used + 'k / ' + max;
      $('context-meter').title = '上下文约 ' + c.estimated_tokens + ' tokens（估算）';
    } catch (e) { /* ignore */ }
  }

  function welcome() {
    const div = document.createElement('div');
    div.className = 'hero';
    const cards = [
      { icon: '📚', k: 'cardCourse' },
      { icon: '✏️', k: 'cardHomework' },
      { icon: '📄', k: 'cardThesis' },
      { icon: '🧮', k: 'cardGeneral' },
    ];
    div.innerHTML =
      '<div class="hero-brand">' +
      '<span class="hero-dot"></span>' +
      '<div><div class="hero-title">' + escapeHtml(i18n('heroTitle')) + '</div>' +
      '<div class="hero-sub">' + escapeHtml(i18n('heroSub')) + '</div></div>' +
      '</div>' +
      '<div class="hero-cards">' + cards.map((c) =>
        '<button class="hero-card" data-prompt="' + escapeHtml(i18n(c.k + 'Prompt')) + '">' +
        '<span class="hero-card-icon">' + c.icon + '</span>' +
        '<span class="hero-card-title">' + escapeHtml(i18n(c.k)) + '</span>' +
        '<span class="hero-card-desc">' + escapeHtml(i18n(c.k + 'Desc')) + '</span>' +
        '</button>').join('') +
      '</div>';
    div.querySelectorAll('.hero-card').forEach((card) => {
      card.addEventListener('click', () => send(card.dataset.prompt));
    });
    return div;
  }

  /* ── 消息渲染 ─────────────────────────────────── */

  function appendUser(text, scroll = true) {
    const box = $('messages');
    const hint = $('welcome-hint');
    if (hint) hint.remove();
    const hero = box.querySelector('.hero');
    if (hero) hero.remove();
    const div = document.createElement('div');
    div.className = 'msg user';
    div.innerHTML = '<span class="prompt">❯</span><div class="body"></div>';
    div.querySelector('.body').textContent = text;
    box.appendChild(div);
    if (scroll) scrollBottom(box);
    return div;
  }

  function appendAssistant(text, opts) {
    opts = opts || {};
    const box = $('messages');
    const div = document.createElement('div');
    div.className = 'msg assistant';
    div.innerHTML =
      '<span class="prompt"></span>' +
      '<div class="body">' + renderMarkdown(text || '') + '</div>' +
      '<div class="msg-actions"></div>';
    attachMsgActions(div, { content: text || '', isLast: opts.isLast });
    box.appendChild(div);
    scrollBottom(box);
    return div;
  }

  function attachMsgActions(div, opts) {
    const bar = div.querySelector('.msg-actions');
    if (!bar) return;
    bar.innerHTML = '';
    const mk = (label, fn) => {
      const b = document.createElement('button');
      b.className = 'ma-btn';
      b.textContent = label;
      b.addEventListener('click', fn);
      bar.appendChild(b);
    };
    mk(i18n('copy'), () => copyText(opts.content || ''));
    mk(i18n('continueReply'), () => send(i18n('continueReply')));
    if (opts.isLast) mk(i18n('regenerate'), () => regenerate(div));
  }

  function copyText(text) {
    const ok = () => setStatus('✓ ' + i18n('copy'), 1200);
    const fb = () => {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); ok(); } catch (e) { /* ignore */ }
      document.body.removeChild(ta);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok).catch(fb);
    } else fb();
  }

  function appendSystemLine(text) {
    const box = $('messages');
    const div = document.createElement('div');
    div.className = 'msg system-line';
    div.innerHTML = '<span class="prompt"></span><div class="body">' + escapeHtml(text) + '</div>';
    box.appendChild(div);
    scrollBottom(box);
    return div;
  }

  function appendError(text) {
    const box = $('messages');
    const div = document.createElement('div');
    div.className = 'msg error';
    div.innerHTML = '<span class="prompt">!</span><div class="body"></div>';
    div.querySelector('.body').textContent = text;
    box.appendChild(div);
    scrollBottom(box);
  }

  /* 工具活动卡片：调用时 ▸，完成后 ✓，点击头部展开参数与结果 */
  const toolLines = new Map();

  function toolStart(ev) {
    const box = $('messages');
    const div = document.createElement('div');
    div.className = 'tool-card';
    div.innerHTML =
      '<div class="tool-card-head">' +
      '<span class="arrow">▸</span><span class="tname">' + escapeHtml(ev.tool) + '</span>' +
      '<span class="targ">' + escapeHtml(String(ev.arguments || '').slice(0, 80)) + '</span>' +
      '<span class="tres"></span><span class="chev">⌄</span>' +
      '</div><div class="tool-card-detail"></div>';
    div.querySelector('.tool-card-detail').textContent = '参数：' + String(ev.arguments || '');
    div.querySelector('.tool-card-head').addEventListener('click', () => div.classList.toggle('open'));
    box.appendChild(div);
    scrollBottom(box);
    toolLines.set(ev.tool + ':' + (ev.id || 0), div);
    return div;
  }

  function toolResult(ev) {
    const key = ev.tool + ':' + (ev.id || 0);
    const div = toolLines.get(key);
    if (div) {
      const summary = String(ev.summary || '');
      div.querySelector('.tres').textContent = '→ ' + summary.slice(0, 60);
      div.querySelector('.tres').title = summary;
      div.querySelector('.arrow').textContent = '✓';
      div.classList.add('done');
      const detail = div.querySelector('.tool-card-detail');
      detail.textContent = detail.textContent + '\n\n结果：' + summary;
    }
    scrollBottom($('messages'));
  }

  /* ── SSE 流式发送（支持停止/计时/重新生成） ────── */

  let sendController = null;
  let sendTimer = null;
  let sendStart = 0;

  function setThinking() {
    if (sendTimer) clearInterval(sendTimer);
    sendStart = Date.now();
    sendTimer = setInterval(() => {
      const sec = Math.round((Date.now() - sendStart) / 1000);
      $('input-status').textContent = i18n('thinking') + ' ' + sec + 's';
    }, 1000);
  }

  function clearThinking() {
    if (sendTimer) { clearInterval(sendTimer); sendTimer = null; }
    $('input-status').textContent = '';
  }

  async function send(overrideText) {
    const input = $('input');
    const text = (overrideText != null ? overrideText : input.value).trim();
    if (!text || !currentSessionId || sending) return;

    appendUser(text);
    if (overrideText == null) {
      input.value = '';
      autoGrow(input);
    }
    sending = true;
    $('btn-send').disabled = true;
    $('btn-stop').hidden = false;
    setThinking();

    sendController = new AbortController();
    const st = { acc: '', div: null, moduleShown: false };
    try {
      const resp = await fetch('/api/sessions/' + currentSessionId + '/messages', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: text, model: $('model-select').value }),
        signal: sendController.signal,
      });
      if (!resp.ok) {
        let detail = resp.statusText;
        try { detail = (await resp.json()).detail || detail; } catch (e) { /* ignore */ }
        throw new Error(detail);
      }
      if (!resp.body) throw new Error('浏览器不支持流式读取');

      await consumeStream(resp, st);
      if (st.div) attachMsgActions(st.div, { content: st.acc, isLast: true });
      refreshSessions();
      clearThinking();
    } catch (err) {
      if (err.name === 'AbortError') {
        if (st.div) st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc);
        setStatus(i18n('stopped'), 3000);
      } else if (st.div && st.acc) {
        st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc);
        appendError('发送失败：' + (err.message || err));
      } else {
        appendError('发送失败：' + (err.message || err));
      }
      clearThinking();
    } finally {
      sending = false;
      sendController = null;
      $('btn-send').disabled = false;
      $('btn-stop').hidden = true;
      clearThinking();
    }
  }

  async function regenerate(oldDiv) {
    if (!currentSessionId || sending) return;
    oldDiv.remove();
    sending = true;
    $('btn-send').disabled = true;
    $('btn-stop').hidden = false;
    setThinking();
    sendController = new AbortController();
    const st = { acc: '', div: null, moduleShown: false };
    try {
      const resp = await fetch('/api/sessions/' + currentSessionId + '/regenerate', {
        method: 'POST',
        signal: sendController.signal,
      });
      if (!resp.ok) {
        let detail = resp.statusText;
        try { detail = (await resp.json()).detail || detail; } catch (e) { /* ignore */ }
        throw new Error(detail);
      }
      if (!resp.body) throw new Error('浏览器不支持流式读取');
      await consumeStream(resp, st);
      if (st.div) attachMsgActions(st.div, { content: st.acc, isLast: true });
      refreshSessions();
      clearThinking();
    } catch (err) {
      if (err.name === 'AbortError') {
        if (st.div) st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc);
        setStatus(i18n('stopped'), 3000);
      } else {
        if (st.div && st.acc) st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc);
        appendError('重新生成失败：' + (err.message || err));
      }
      clearThinking();
    } finally {
      sending = false;
      sendController = null;
      $('btn-send').disabled = false;
      $('btn-stop').hidden = true;
      clearThinking();
    }
  }

  async function consumeStream(resp, st) {
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      let idx;
      while ((idx = buf.indexOf('\n\n')) >= 0) {
        const raw = buf.slice(0, idx);
        buf = buf.slice(idx + 2);
        for (const line of raw.split('\n')) {
          if (!line.startsWith('data: ')) continue;
          let ev;
          try { ev = JSON.parse(line.slice(6)); } catch (e) { continue; }
          applyAssistantEvent(ev, st);
        }
      }
    }
  }

  function applyAssistantEvent(ev, st) {
    switch (ev.type) {
      case 'module': {
        if (!st.moduleShown) {
          appendSystemLine('进入模块：' + (MODULE_NAMES[ev.module] || ev.module));
          st.moduleShown = true;
        }
        const badge = $('module-badge');
        if (MODULE_NAMES[ev.module]) {
          badge.textContent = MODULE_NAMES[ev.module];
          badge.hidden = false;
        }
        break;
      }
      case 'tool_start': {
        toolStart({ tool: ev.tool, arguments: ev.arguments, id: 0 });
        $('input-status').textContent = '调用 ' + ev.tool + '…';
        break;
      }
      case 'tool_result': {
        toolResult({ tool: ev.tool, summary: ev.summary, id: 0 });
        $('input-status').textContent = '';
        break;
      }
      case 'delta': {
        if (!st.div) {
          const box = $('messages');
          st.div = document.createElement('div');
          st.div.className = 'msg assistant';
          st.div.innerHTML = '<span class="prompt"></span><div class="body"></div>';
          box.appendChild(st.div);
        }
        st.acc += ev.content;
        st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc) + '<span class="cursor"></span>';
        scrollBottom($('messages'));
        break;
      }
      case 'message': {
        if (st.div) st.div.querySelector('.body').innerHTML = renderMarkdown(st.acc || ev.content);
        scrollBottom($('messages'));
        refreshContext();
        break;
      }
      case 'error': {
        appendError('服务错误：' + ev.detail);
        break;
      }
      default: break;
    }
  }

  /* ── 输入框自适应高度 ─────────────────────────── */

  function autoGrow(el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 160) + 'px';
  }

  /* ── 材料库 ───────────────────────────────────── */

  async function refreshDocs() {
    const list = await (await api('/api/documents')).json();
    const ul = $('doc-list');
    ul.innerHTML = '';
    if (!list || !list.length) {
      const li = document.createElement('li');
      li.className = 'empty';
      li.textContent = i18n('emptyDocs');
      ul.appendChild(li);
      return;
    }
    for (const d of list) {
      const li = document.createElement('li');
      li.title = d.name;
      const name = document.createElement('span');
      name.textContent = d.name;
      name.style.overflow = 'hidden';
      name.style.textOverflow = 'ellipsis';
      li.appendChild(name);
      const st = document.createElement('span');
      st.className = 'status' + (d.status === 'failed' ? ' failed' : '');
      st.textContent =
        (CATEGORY_NAMES[d.category] ? CATEGORY_NAMES[d.category] + '·' : '') +
        (d.status === 'ready' ? (d.chunk_count || 0) + '块' : (d.status || ''));
      li.appendChild(st);
      const del = document.createElement('span');
      del.className = 'del';
      del.textContent = '×';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/documents/' + d.id, { method: 'DELETE' });
        refreshDocs();
      });
      li.appendChild(del);
      ul.appendChild(li);
    }
  }

  function uploadOne(file, category) {
    return new Promise((resolve, reject) => {
      const form = new FormData();
      form.append('file', file);
      form.append('category', category);
      const xhr = new XMLHttpRequest();
      xhr.open('POST', '/api/documents');
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
          setStatus(file.name + ' ' + Math.round((e.loaded / e.total) * 100) + '%');
        }
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try { resolve(JSON.parse(xhr.responseText)); } catch (e) { resolve(null); }
        } else {
          let detail = xhr.statusText;
          try { detail = JSON.parse(xhr.responseText).detail || detail; } catch (e) { /* ignore */ }
          reject(new Error(detail));
        }
      };
      xhr.onerror = () => reject(new Error('网络错误'));
      xhr.send(form);
    });
  }

  async function uploadFiles(files) {
    if (!files || !files.length) return;
    setStatus('上传解析中…');
    const category = $('upload-category').value;
    try {
      for (const file of files) {
        await uploadOne(file, category);
      }
      setStatus('上传完成');
      setTimeout(() => setStatus(''), 1500);
    } catch (err) {
      appendError('上传失败：' + (err.message || err));
      setStatus('');
    }
    await refreshDocs();
  }

  /* 拖拽上传 */
  let dragDepth = 0;

  function setupDragDrop() {
    document.addEventListener('dragenter', (e) => {
      if (e.dataTransfer && Array.from(e.dataTransfer.types).includes('Files')) {
        dragDepth++;
        $('drag-overlay').hidden = false;
      }
    });
    document.addEventListener('dragleave', () => {
      dragDepth = Math.max(0, dragDepth - 1);
      if (!dragDepth) $('drag-overlay').hidden = true;
    });
    document.addEventListener('dragover', (e) => {
      if (e.dataTransfer) e.preventDefault();
    });
    document.addEventListener('drop', (e) => {
      e.preventDefault();
      dragDepth = 0;
      $('drag-overlay').hidden = true;
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        uploadFiles(e.dataTransfer.files);
      }
    });
  }

  /* ── 学生档案与课程 ───────────────────────────── */

  async function loadProfile() {
    try {
      const p = await (await api('/api/profile')).json();
      $('profile-school').value = p.school || '';
      $('profile-major').value = p.major || '';
      $('profile-grade').value = p.grade || '';
    } catch (e) { /* ignore */ }
  }

  async function saveProfile() {
    await api('/api/profile', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        school: $('profile-school').value.trim(),
        major: $('profile-major').value.trim(),
        grade: $('profile-grade').value.trim(),
      }),
    });
    $('input-status').textContent = '档案已保存';
    setTimeout(() => { $('input-status').textContent = ''; }, 1500);
  }

  async function refreshCourses() {
    const list = await (await api('/api/courses')).json();
    const ul = $('course-list');
    ul.innerHTML = '';
    if (!list.length) {
      const li = document.createElement('li');
      li.className = 'empty';
      li.textContent = i18n('emptyCourses');
      ul.appendChild(li);
      return;
    }
    for (const c of list) {
      const li = document.createElement('li');
      li.title = c.term || '';
      li.textContent = c.name;
      const del = document.createElement('span');
      del.className = 'del';
      del.textContent = '×';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/courses/' + c.id, { method: 'DELETE' });
        refreshCourses();
      });
      li.appendChild(del);
      ul.appendChild(li);
    }
  }

  async function addCourse() {
    const name = $('course-name').value.trim();
    if (!name) return;
    await api('/api/courses', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    $('course-name').value = '';
    refreshCourses();
  }

  /* ── 错题本 ───────────────────────────────────── */

  async function refreshWrong() {
    // 考点统计
    const stats = await (await api('/api/wrong-questions/stats')).json();
    const statsBox = $('wrong-stats');
    statsBox.innerHTML = '';
    if (stats.length) {
      for (const s of stats) {
        const chip = document.createElement('span');
        chip.className = 'chip';
        chip.textContent = s.knowledge_point + ' ×' + s.count;
        chip.title = '未掌握 ' + s.unreviewed + ' 道';
        statsBox.appendChild(chip);
      }
    } else {
      const chip = document.createElement('span');
      chip.className = 'chip empty';
      chip.textContent = i18n('noWrong');
      statsBox.appendChild(chip);
    }

    // 列表
    const list = await (await api('/api/wrong-questions')).json();
    const ul = $('wrong-list');
    ul.innerHTML = '';
    if (!list.length) {
      const li = document.createElement('li');
      li.className = 'empty';
      li.textContent = i18n('emptyWrong');
      ul.appendChild(li);
      return;
    }
    for (const w of list.slice(0, 8)) {
      const li = document.createElement('li');
      li.className = w.reviewed ? 'reviewed' : '';
      li.title = w.question;

      const main = document.createElement('div');
      main.style.cssText = 'display:flex;flex-direction:column;min-width:0;flex:1;';
      const q = document.createElement('span');
      q.textContent = (w.reviewed ? '✓ ' : '• ') + w.question.slice(0, 28) + (w.question.length > 28 ? '…' : '');
      q.style.overflow = 'hidden';
      q.style.textOverflow = 'ellipsis';
      main.appendChild(q);

      const meta = document.createElement('span');
      meta.className = 'wrong-meta';
      meta.textContent = [w.subject, (w.knowledge_points || []).slice(0, 2).join('、'), w.reviewed ? '已掌握' : '未掌握']
        .filter(Boolean).join(' · ');
      main.appendChild(meta);
      li.appendChild(main);

      const review = document.createElement('span');
      review.className = 'del';
      review.textContent = w.reviewed ? '↺' : '✓';
      review.title = w.reviewed ? '标记为未掌握' : '标记为已掌握';
      review.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/wrong-questions/' + w.id + '/review', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ reviewed: !w.reviewed }),
        });
        refreshWrong();
      });
      li.appendChild(review);

      const del = document.createElement('span');
      del.className = 'del';
      del.textContent = '×';
      del.title = '删除';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/wrong-questions/' + w.id, { method: 'DELETE' });
        refreshWrong();
      });
      li.appendChild(del);

      ul.appendChild(li);
    }
  }

  async function startPractice() {
    const set = await (await api('/api/wrong-questions/practice?count=3')).json();
    if (!set.length) {
      $('input-status').textContent = '错题本还是空的，先去练习并记几道错题吧';
      setTimeout(() => { $('input-status').textContent = ''; }, 3000);
      return;
    }
    const lines = set.map((w, i) => `${i + 1}. ${w.question}`);
    await send('错题重练（' + set.length + ' 题）：请逐题让我先作答，再核对答案并讲解。题目如下：\n\n' + lines.join('\n\n'));
  }

  /* ── 论文项目 ───────────────────────────────────── */

  async function refreshThesis() {
    const list = await (await api('/api/thesis-projects')).json();
    const ul = $('thesis-list');
    ul.innerHTML = '';
    if (!list.length) {
      const li = document.createElement('li');
      li.className = 'empty';
      li.textContent = i18n('emptyThesis');
      ul.appendChild(li);
      return;
    }
    for (const p of list) {
      const li = document.createElement('li');
      li.title = (p.direction || '') + (p.deadline ? ' · 截止 ' + p.deadline : '');
      const main = document.createElement('div');
      main.style.cssText = 'display:flex;flex-direction:column;min-width:0;flex:1;';
      const title = document.createElement('span');
      title.textContent = p.title;
      title.style.overflow = 'hidden';
      title.style.textOverflow = 'ellipsis';
      main.appendChild(title);
      const meta = document.createElement('span');
      meta.className = 'wrong-meta';
      meta.textContent = p.stage + (p.deadline ? ' · ' + p.deadline : '');
      main.appendChild(meta);
      li.appendChild(main);
      const del = document.createElement('span');
      del.className = 'del';
      del.textContent = '×';
      del.title = '删除';
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        await api('/api/thesis-projects/' + p.id, { method: 'DELETE' });
        refreshThesis();
      });
      li.appendChild(del);
      ul.appendChild(li);
    }
  }

  async function saveThesis() {
    const title = $('thesis-title').value.trim();
    if (!title) return;
    await api('/api/thesis-projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title,
        direction: $('thesis-direction').value.trim(),
        deadline: $('thesis-deadline').value.trim(),
        stage: $('thesis-stage').value,
      }),
    });
    $('thesis-title').value = '';
    $('thesis-direction').value = '';
    $('thesis-deadline').value = '';
    refreshThesis();
    $('input-status').textContent = '论文项目已保存';
    setTimeout(() => { $('input-status').textContent = ''; }, 1500);
  }

  /* ── 设置 ─────────────────────────────────────── */

  let providerSnapshot = null;  // 打开设置时的 provider 表单快照（判断是否改动）

  async function loadSettings() {
    try {
      currentSettings = await (await api('/api/settings')).json();
    } catch (e) {
      currentSettings = { language: 'zh', theme: 'blue', permissions: {}, provider: {}, active_preset: '' };
    }
    applyTheme(currentSettings.theme || 'blue');
    applyLanguage(currentSettings.language || 'zh');

    $('set-provider').value = currentSettings.provider.name || 'deepseek';
    $('set-base-url').value = currentSettings.provider.base_url || '';
    $('set-api-key').value = '';
    $('set-chat-model').value = currentSettings.provider.chat_model || '';
    $('set-reasoner-model').value = currentSettings.provider.reasoner_model || '';
    $('set-language').value = currentSettings.language || 'zh';
    $('set-perm-websearch').checked = !!currentSettings.permissions.web_search;
    $('set-perm-file').checked = !!currentSettings.permissions.file_access;
    $('set-perm-kb').checked = !!currentSettings.permissions.knowledge_search;
    $('set-perm-upload').checked = !!currentSettings.permissions.upload;
    $('quick-perm-websearch').checked = $('set-perm-websearch').checked;
    $('quick-perm-file').checked = $('set-perm-file').checked;
    $('quick-perm-kb').checked = $('set-perm-kb').checked;
    $('quick-perm-upload').checked = $('set-perm-upload').checked;
    providerSnapshot = {
      name: $('set-provider').value,
      base_url: $('set-base-url').value,
      chat_model: $('set-chat-model').value,
      reasoner_model: $('set-reasoner-model').value,
      has_key: !!currentSettings.provider.has_key,
    };
    updateKeyHint();
    renderPresets();
    renderStatusSummary();
  }

  function providerChanged() {
    if (!providerSnapshot) return true;
    return providerSnapshot.name !== $('set-provider').value
      || providerSnapshot.base_url !== $('set-base-url').value
      || providerSnapshot.chat_model !== $('set-chat-model').value
      || providerSnapshot.reasoner_model !== $('set-reasoner-model').value
      || providerSnapshot.has_key !== !!currentSettings.provider.has_key;
  }

  function updateKeyHint() {
    const hint = $('set-key-hint');
    const isCustom = $('set-provider').value === 'custom';
    if (isCustom) {
      hint.textContent = '自定义服务商需填写 API 地址与 Key（OpenAI 兼容协议）';
    } else {
      hint.textContent = (currentSettings && currentSettings.provider.has_key)
        ? '已配置 API Key（留空保持原配置）'
        : '未配置 Key（留空将使用 .env 中的配置）';
    }
  }

  function setStatus(text, ms) {
    const el = $('input-status');
    el.textContent = text;
    if (ms) setTimeout(() => { if (el.textContent === text) el.textContent = ''; }, ms);
  }

  /* 二级目录：展开/收起（侧边栏「学习」等） */
  function toggleCategory(head) {
    const cat = head.closest('.nav-category');
    if (!cat) return;
    cat.classList.toggle('open');
  }

  /* 设置弹窗（独立模态，不占用对话界面） */
  function openSettingsView() {
    $('settings-overlay').hidden = false;
    loadSettings();
  }

  function closeSettingsView() {
    $('settings-overlay').hidden = true;
  }

  function switchSettingsPanel(name) {
    document.querySelectorAll('.snav-item').forEach((b) => {
      b.classList.toggle('active', b.dataset.panel === name);
    });
    document.querySelectorAll('.spanel').forEach((p) => {
      p.hidden = p.dataset.panel !== name;
    });
  }

  function renderStatusSummary() {
    const s = $('status-summary');
    if (!s || !currentSettings) return;
    const p = currentSettings.provider || {};
    const rows = [
      [i18n('modelProvider'), (p.name === 'custom' ? 'Custom' : 'DeepSeek') + ' · ' + (p.chat_model || '-')],
      [i18n('language'), currentSettings.language === 'en' ? 'English' : '中文'],
      [i18n('appearance'), currentTheme],
      [i18n('permissions'), (currentSettings.permissions.web_search ? '联网' : '') + (currentSettings.permissions.file_access ? '·文件' : '')],
    ];
    s.innerHTML = rows.map(([k, v]) =>
      '<div class="status-row"><span class="status-k">' + escapeHtml(k) + '</span><span class="status-v">' + escapeHtml(v) + '</span></div>'
    ).join('');
  }

  /* 内嵌设置：各控件变更即生效 */
  async function applyProvider() {
    if (!providerChanged()) {
      setStatus('服务商未改动');
      setTimeout(() => setStatus(''), 1500);
      return;
    }
    try {
      currentSettings = await (await api('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: {
            name: $('set-provider').value,
            base_url: $('set-base-url').value.trim(),
            api_key: $('set-api-key').value.trim(),
            chat_model: $('set-chat-model').value.trim(),
            reasoner_model: $('set-reasoner-model').value.trim(),
          },
        }),
      })).json();
      $('set-api-key').value = '';
      providerSnapshot = {
        name: $('set-provider').value,
        base_url: $('set-base-url').value,
        chat_model: $('set-chat-model').value,
        reasoner_model: $('set-reasoner-model').value,
        has_key: !!currentSettings.provider.has_key,
      };
      updateKeyHint();
      setStatus('服务商已应用', 2000);
    } catch (err) {
      setStatus('应用失败：' + (err.message || err), 3000);
    }
  }

  async function applyLanguageSetting() {
    const lang = $('set-language').value;
    try {
      currentSettings = await (await api('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language: lang }),
      })).json();
      applyLanguage(lang);
    } catch (err) {
      setStatus('语言设置失败：' + (err.message || err), 3000);
    }
  }

  async function applyThemeSetting(name) {
    applyTheme(name);
    try {
      currentSettings = await (await api('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ theme: name }),
      })).json();
      setStatus('配色已切换', 1500);
    } catch (err) {
      setStatus('配色保存失败：' + (err.message || err), 3000);
    }
  }

  async function putPerms() {
    try {
      await api('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          permissions: {
            web_search: $('set-perm-websearch').checked,
            file_access: $('set-perm-file').checked,
            knowledge_search: $('set-perm-kb').checked,
            upload: $('set-perm-upload').checked,
          },
        }),
      });
    } catch (err) {
      setStatus('权限更新失败：' + (err.message || err), 3000);
    }
  }

  /* ── 服务商预设 ───────────────────────────────── */

  async function renderPresets() {
    let data = { presets: {}, active: '' };
    try {
      data = await (await api('/api/settings/presets')).json();
    } catch (e) { /* ignore */ }
    const box = $('preset-list');
    box.innerHTML = '';
    const names = Object.keys(data.presets || {});
    $('preset-active').textContent = data.active ? i18n('activate') + ': ' + data.active : '';
    $('preset-active').hidden = !data.active;
    if (!names.length) {
      const empty = document.createElement('span');
      empty.className = 'hint';
      empty.textContent = currentLanguage === 'en' ? '(No presets yet)' : '（暂无预设）';
      box.appendChild(empty);
      return;
    }
    for (const name of names) {
      const p = data.presets[name];
      const row = document.createElement('div');
      row.className = 'preset-chip' + (data.active === name ? ' active' : '');
      const info = document.createElement('span');
      info.className = 'preset-info';
      info.textContent = name + (p.has_key ? '' : ' ·(env)');
      info.title = (p.kind === 'deepseek' ? 'DeepSeek' : 'Custom') + ' · ' + (p.base_url || '') + ' · ' + (p.chat_model || '');
      row.appendChild(info);
      const act = document.createElement('button');
      act.className = 'btn ghost small';
      act.textContent = i18n('activate');
      act.addEventListener('click', async () => {
        await activatePreset(name);
      });
      row.appendChild(act);
      const del = document.createElement('button');
      del.className = 'btn ghost small danger';
      del.textContent = '×';
      del.title = i18n('deletePreset');
      del.addEventListener('click', async () => {
        await api('/api/settings/presets/' + encodeURIComponent(name), { method: 'DELETE' });
        renderPresets();
      });
      row.appendChild(del);
      box.appendChild(row);
    }
  }

  async function activatePreset(name) {
    try {
      currentSettings = await (await api('/api/settings/provider/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })).json();
      applyTheme(currentSettings.theme);
      applyLanguage(currentSettings.language);
      setStatus('已切换到预设「' + name + '」', 2000);
      await loadSettings();
    } catch (err) {
      setStatus('切换失败：' + (err.message || err), 3000);
    }
  }

  async function saveCurrentAsPreset() {
    const name = $('set-preset-name').value.trim();
    if (!name) return;
    try {
      await api('/api/settings/presets', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          kind: $('set-provider').value,
          base_url: $('set-base-url').value.trim(),
          api_key: $('set-api-key').value.trim(),
          chat_model: $('set-chat-model').value.trim(),
          reasoner_model: $('set-reasoner-model').value.trim(),
        }),
      });
      $('set-preset-name').value = '';
      setStatus('预设已保存', 2000);
      renderPresets();
    } catch (err) {
      setStatus('保存预设失败：' + (err.message || err), 3000);
    }
  }

  /* ── 快速权限（输入行） ───────────────────────── */

  function togglePermPopover() {
    const pop = $('perm-popover');
    pop.hidden = !pop.hidden;
  }

  async function quickPermChange() {
    // 快速开关 → 同步设置面板 → 统一提交
    $('set-perm-websearch').checked = $('quick-perm-websearch').checked;
    $('set-perm-file').checked = $('quick-perm-file').checked;
    $('set-perm-kb').checked = $('quick-perm-kb').checked;
    $('set-perm-upload').checked = $('quick-perm-upload').checked;
    await putPerms();
  }

  /* ── 会话操作菜单（重命名/置顶/清空/删除） ─────── */

  function toggleSessionMenu() {
    const m = $('session-menu');
    m.hidden = !m.hidden;
  }

  async function sessionMenuAction(act) {
    const m = $('session-menu');
    m.hidden = true;
    if (!currentSessionId) return;
    try {
      if (act === 'rename') {
        const cur = ($('session-title').textContent || '').replace(/^📌\s*/, '');
        const title = prompt(i18n('rename'), cur);
        if (title != null && title.trim()) {
          await api('/api/sessions/' + currentSessionId, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: title.trim() }),
          });
          const s = await (await api('/api/sessions/' + currentSessionId)).json();
          $('session-title').textContent = (s.pinned ? '📌 ' : '') + s.title;
          refreshSessions();
        }
      } else if (act === 'pin') {
        const s = await (await api('/api/sessions/' + currentSessionId)).json();
        const pinned = !s.pinned;
        await api('/api/sessions/' + currentSessionId, {
          method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pinned }),
        });
        $('session-title').textContent = (pinned ? '📌 ' : '') + s.title;
        refreshSessions();
      } else if (act === 'archive') {
        const s = await (await api('/api/sessions/' + currentSessionId)).json();
        const archived = !s.archived;
        await api('/api/sessions/' + currentSessionId, {
          method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ archived }),
        });
        if (archived) await newSession();
        refreshSessions();
      } else if (act === 'clear') {
        await api('/api/sessions/' + currentSessionId + '/clear', { method: 'POST' });
        $('messages').innerHTML = '';
        $('messages').appendChild(welcome());
        $('module-badge').hidden = true;
        refreshContext();
        refreshSessions();
      } else if (act === 'delete') {
        await api('/api/sessions/' + currentSessionId, { method: 'DELETE' });
        await newSession();
      }
    } catch (err) {
      appendError('会话操作失败：' + (err.message || err));
    }
  }

  /* ── 事件绑定与初始化 ─────────────────────────── */

  function bind() {
    $('btn-new-session').addEventListener('click', newSession);
    $('btn-send').addEventListener('click', send);
    $('input').addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        send();
      }
    });
    $('input').addEventListener('input', () => autoGrow($('input')));
    $('btn-upload').addEventListener('click', () => $('file-input').click());
    $('file-input').addEventListener('change', (e) => {
      uploadFiles(e.target.files);
      e.target.value = '';
    });
    $('btn-save-profile').addEventListener('click', saveProfile);
    $('btn-add-course').addEventListener('click', addCourse);
    $('course-name').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') addCourse();
    });
    $('btn-practice').addEventListener('click', startPractice);
    $('btn-save-thesis').addEventListener('click', saveThesis);
    $('thesis-title').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') saveThesis();
    });
    $('set-provider').addEventListener('change', updateKeyHint);
    $('btn-apply-provider').addEventListener('click', applyProvider);
    $('btn-save-preset').addEventListener('click', saveCurrentAsPreset);
    $('set-preset-name').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') saveCurrentAsPreset();
    });
    $('set-language').addEventListener('change', applyLanguageSetting);
    ['set-perm-websearch', 'set-perm-file', 'set-perm-kb', 'set-perm-upload'].forEach((id) => {
      $(id).addEventListener('change', putPerms);
    });
    document.querySelectorAll('.swatch').forEach((b) => {
      b.addEventListener('click', () => applyThemeSetting(b.dataset.theme));
    });
    document.querySelectorAll('.cat-head').forEach((head) => {
      head.addEventListener('click', () => toggleCategory(head));
    });
    $('btn-settings').addEventListener('click', openSettingsView);
    $('btn-settings-close').addEventListener('click', closeSettingsView);
    $('settings-overlay').addEventListener('click', (e) => {
      if (e.target.id === 'settings-overlay') closeSettingsView();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !$('settings-overlay').hidden) closeSettingsView();
    });
    document.querySelectorAll('.snav-item').forEach((b) => {
      b.addEventListener('click', () => switchSettingsPanel(b.dataset.panel));
    });
    $('btn-attach').addEventListener('click', () => $('file-input').click());
    $('btn-perm').addEventListener('click', togglePermPopover);
    ['quick-perm-websearch', 'quick-perm-file', 'quick-perm-kb', 'quick-perm-upload'].forEach((id) => {
      $(id).addEventListener('change', quickPermChange);
    });
    $('btn-stop').addEventListener('click', () => {
      if (sendController) sendController.abort();
    });
    $('btn-session-menu').addEventListener('click', (e) => {
      e.stopPropagation();
      toggleSessionMenu();
    });
    document.querySelectorAll('#session-menu button').forEach((b) => {
      b.addEventListener('click', () => sessionMenuAction(b.dataset.act));
    });
    document.addEventListener('click', (e) => {
      const pop = $('perm-popover');
      if (!pop.hidden && !pop.contains(e.target) && e.target.id !== 'btn-perm') {
        pop.hidden = true;
      }
      const sm = $('session-menu');
      if (!sm.hidden && !sm.contains(e.target) && e.target.id !== 'btn-session-menu') {
        sm.hidden = true;
      }
    });
    setupDragDrop();
  }

  async function init() {
    bind();
    setConn(true);
    await loadSettings();
    await refreshSessions();
    await refreshDocs();
    await loadProfile();
    await refreshCourses();
    await refreshWrong();
    await refreshThesis();
    // 每次加载都从干净的新会话开始（历史会话仍可从左侧列表点选）
    await newSession();
    // 心跳检测连接
    connTimer = setInterval(async () => {
      try {
        const r = await fetch('/health');
        setConn(r.ok);
      } catch (e) {
        setConn(false);
      }
    }, 15000);
  }

  document.addEventListener('DOMContentLoaded', () => {
    init().catch((err) => {
      appendError('初始化失败：' + (err.message || err));
    });
  });
})();
