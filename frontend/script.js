/**
 * 题析通 - 前端交互脚本
 * 完整对接后端API，保持后端代码不变
 */

// ==========================================
// 全局配置和状态
// ==========================================
const API_BASE = 'http://localhost:5002/api';

let currentExamId = null;
let currentPptId = null;
let selectedFile = null;
let currentExamData = null;
let navList = []; // 线性题目索引：[{sIdx, qIdx}]
let currentNavPos = -1; // 当前题目在 navList 的位置
let selectedTheme = null; // 当前选择的主题（null表示使用默认主题）
let availableThemes = []; // 可用主题列表

// ==========================================
// DOM元素引用
// ==========================================
const DOM = {
    // 标签页
    tabBtns: document.querySelectorAll('.tab-btn'),
    tabPanels: document.querySelectorAll('.tab-panel'),

    // 上传
    uploadBox: document.getElementById('uploadBox'),
    fileInput: document.getElementById('fileInput'),
    selectFileBtn: document.getElementById('selectFileBtn'),
    fileSelected: document.getElementById('fileSelected'),
    fileName: document.getElementById('fileName'),
    fileSize: document.getElementById('fileSize'),
    changeFileBtn: document.getElementById('changeFileBtn'),

    // 主题选择器（弹窗）
    themeModal: document.getElementById('themeModal'),
    themeGrid: document.getElementById('themeGrid'),
    closeThemeModal: document.getElementById('closeThemeModal'),
    cancelThemeBtn: document.getElementById('cancelThemeBtn'),
    confirmThemeBtn: document.getElementById('confirmThemeBtn'),
    
    // 试卷列表
    examList: document.getElementById('examList'),
    totalExams: document.getElementById('totalExams'),
    searchInput: document.getElementById('searchInput'),
    
    // 顶部
    pageTitle: document.getElementById('pageTitle'),
    aiParseBtn: document.getElementById('aiParseBtn'),
    generateBtn: document.getElementById('generateBtn'),
    downloadBtn: document.getElementById('downloadBtn'),
    
    // 视图
    welcomeView: document.getElementById('welcomeView'),
    progressView: document.getElementById('progressView'),
    previewView: document.getElementById('previewView'),
    
    // 进度
    progressTitle: document.getElementById('progressTitle'),
    progressBar: document.getElementById('progressBar'),
    progressPercent: document.getElementById('progressPercent'),
    progressText: document.getElementById('progressText'),
    
    // 预览
    statsBar: document.getElementById('statsBar'),
    contentDisplay: document.getElementById('contentDisplay')
};

// ==========================================
// 初始化
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initUpload();
    initButtons();
    loadThemes();
    loadExamHistory();
    console.log('✅ 前端初始化完成');
});

// 初始化标签页切换
function initTabs() {
    DOM.tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabName = btn.dataset.tab;
            
            // 切换标签按钮状态
            DOM.tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            // 切换面板
            DOM.tabPanels.forEach(panel => {
                if (panel.id === `${tabName}Tab`) {
                    panel.classList.add('active');
                } else {
                    panel.classList.remove('active');
                }
            });
            
            // 如果切换到历史，刷新列表
            if (tabName === 'history') {
                loadExamHistory();
            }
        });
    });
}

// 初始化上传
function initUpload() {
    DOM.selectFileBtn.addEventListener('click', () => {
        DOM.fileInput.click();
    });
    
    DOM.fileInput.addEventListener('change', handleFileSelect);
    
    if (DOM.changeFileBtn) {
        DOM.changeFileBtn.addEventListener('click', () => {
            DOM.fileInput.click();
        });
    }
    
    // 拖拽上传
    DOM.uploadBox.addEventListener('dragover', (e) => {
        e.preventDefault();
        DOM.uploadBox.style.borderColor = 'var(--accent-blue)';
    });
    
    DOM.uploadBox.addEventListener('dragleave', () => {
        DOM.uploadBox.style.borderColor = 'var(--border-color)';
    });
    
    DOM.uploadBox.addEventListener('drop', (e) => {
        e.preventDefault();
        DOM.uploadBox.style.borderColor = 'var(--border-color)';
        const file = e.dataTransfer.files[0];
        if (file) {
            handleFileObject(file);
        }
    });
}

// 初始化按钮
function initButtons() {
    DOM.aiParseBtn.addEventListener('click', handleAIParse);
    DOM.generateBtn.addEventListener('click', handleGenerate);
    DOM.downloadBtn.addEventListener('click', showThemeModal);
    
    // 主题弹窗控制
    DOM.closeThemeModal.addEventListener('click', hideThemeModal);
    DOM.cancelThemeBtn.addEventListener('click', hideThemeModal);
    DOM.confirmThemeBtn.addEventListener('click', handleConfirmTheme);
    
    // 点击遮罩层关闭弹窗
    DOM.themeModal.querySelector('.theme-modal-overlay').addEventListener('click', hideThemeModal);
    
    // 题目展示区工具栏（上一题/下一题/下载PPT-单页）
    // 采用事件委托，避免按钮在重渲染后失效
    document.addEventListener('click', (e) => {
        const id = e.target && e.target.id;
        if (id === 'qPrevBtn') { navigateQuestion(-1); }
        if (id === 'qNextBtn') { navigateQuestion(1); }
        if (id === 'qDownloadBtn') { showThemeModal(); }
    });
}

// ==========================================
// 文件处理
// ==========================================
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFileObject(file);
    }
}

async function handleFileObject(file) {
    // 验证文件
    if (!file.name.endsWith('.docx')) {
        showError('只支持 .docx 格式的Word文档');
        return;
    }
    
    if (file.size > 50 * 1024 * 1024) {
        showError('文件大小不能超过 50MB');
        return;
    }
    
    selectedFile = file;
    console.log('✅ 文件选择:', file.name);
    
    try {
        // 显示进度
        showProgress('上传文件', 30, '正在上传到服务器...');
        
        // 上传文件
        const examId = await uploadFile(file);
        currentExamId = examId;
        
        showProgress('上传完成', 100, '文件上传成功');
        
        // 延迟后切换到历史标签
        setTimeout(() => {
            hideProgress();
            
            // 切换到历史标签页
            document.querySelector('[data-tab="history"]').click();
            
            // 刷新列表
            loadExamHistory();
            
            DOM.pageTitle.textContent = '请选择试卷并点击解析';
        }, 800);
        
    } catch (error) {
        showError('上传失败: ' + error.message);
    }
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / 1024 / 1024).toFixed(2) + ' MB';
}

// ==========================================
// 主题管理
// ==========================================
async function loadThemes() {
    try {
        const response = await fetch(`${API_BASE}/themes`);
        const data = await response.json();

        if (data.success && data.themes) {
            availableThemes = data.themes;
            
            console.log('📋 可用主题列表:', availableThemes.map(t => `${t.name}(${t.id})`).join(', '));

            // 默认选择第一个主题（默认主题）
            const defaultTheme = data.themes.find(t => t.is_default);
            if (defaultTheme) {
                selectedTheme = defaultTheme.id;
                console.log(`✅ 默认主题: ${defaultTheme.name} (${defaultTheme.id})`);
            }
        }
    } catch (error) {
        console.error('加载主题失败:', error);
    }
}

// 显示主题选择弹窗
function showThemeModal() {
    if (!currentExamId) {
        showError('请先选择试卷');
        return;
    }
    
    // 渲染主题列表到弹窗
    renderThemeModal();
    DOM.themeModal.style.display = 'flex';
}

// 隐藏主题选择弹窗
function hideThemeModal() {
    DOM.themeModal.style.display = 'none';
}

// 渲染主题选择弹窗内容
function renderThemeModal() {
    if (!availableThemes || availableThemes.length === 0) {
        DOM.themeGrid.innerHTML = '<div class="theme-error">暂无可用主题</div>';
        return;
    }

    let html = '';
    availableThemes.forEach(theme => {
        const isSelected = selectedTheme === theme.id;
        const selectedClass = isSelected ? 'selected' : '';

        html += `
            <div class="theme-card ${selectedClass}" data-theme-id="${theme.id}">
                <div class="theme-card-colors">
                    ${theme.preview_colors.map(color => `<div class="theme-card-color" style="background-color: ${color}"></div>`).join('')}
                </div>
                <div class="theme-card-name">${theme.name}</div>
                <div class="theme-card-desc">${theme.description}</div>
                ${theme.is_default ? '<div class="theme-card-badge">默认</div>' : ''}
            </div>
        `;
    });

    DOM.themeGrid.innerHTML = html;

    // 绑定点击事件
    DOM.themeGrid.querySelectorAll('.theme-card').forEach(card => {
        card.addEventListener('click', () => {
            const themeId = card.dataset.themeId;
            selectThemeInModal(themeId);
        });
    });
}

// 在弹窗中选择主题
function selectThemeInModal(themeId) {
    selectedTheme = themeId;

    // 更新UI选中状态
    DOM.themeGrid.querySelectorAll('.theme-card').forEach(card => {
        if (card.dataset.themeId === themeId) {
            card.classList.add('selected');
        } else {
            card.classList.remove('selected');
        }
    });

    const theme = availableThemes.find(t => t.id === themeId);
    if (theme) {
        console.log(`🎨 用户选择主题: ${theme.name} (${themeId})`);
    }
}

// 确认主题选择并下载
async function handleConfirmTheme() {
    if (!selectedTheme) {
        showError('请先选择一个主题');
        return;
    }
    
    if (!currentExamId) {
        showError('请先选择试卷');
        return;
    }
    
    const theme = availableThemes.find(t => t.id === selectedTheme);
    const themeName = theme ? theme.name : '所选主题';
    
    console.log(`📥 准备生成PPT - 试卷ID: ${currentExamId}, 主题: ${selectedTheme} (${themeName})`);
    
    hideThemeModal();
    
    try {
        showProgress('生成PPT', 60, `正在使用${themeName}生成PPT...`);
        
        // 使用选中的主题重新生成PPT
        const pptResult = await generatePPT(currentExamId);
        currentPptId = pptResult.ppt_id;
        
        showProgress('完成', 100, `成功生成 ${pptResult.slide_count} 页PPT`);
        
        setTimeout(() => {
            hideProgress();
            handleDownload();
            
            // 刷新历史列表，显示最新的PPT信息
            loadExamHistory();
        }, 800);
    } catch (error) {
        showError('生成失败: ' + error.message);
    }
}

// ==========================================
// 试卷历史管理
// ==========================================
async function loadExamHistory() {
    try {
        const response = await fetch(`${API_BASE}/exams`);
        const data = await response.json();
        
        if (data.success && data.exams && data.exams.length > 0) {
            DOM.examList.innerHTML = '';
            DOM.totalExams.textContent = data.exams.length;
            
            data.exams.forEach(exam => {
                const examEl = createExamItem(exam);
                DOM.examList.appendChild(examEl);
            });
        } else {
            DOM.examList.innerHTML = '<div class="loading-text">暂无历史试卷</div>';
            DOM.totalExams.textContent = '0';
        }
    } catch (error) {
        console.error('加载历史失败:', error);
        DOM.examList.innerHTML = '<div class="loading-text">加载失败</div>';
    }
}

function createExamItem(exam) {
    const wrapper = document.createElement('div');
    wrapper.className = 'exam-wrapper';
    wrapper.dataset.examId = exam.id;
    
    const hasQuestions = exam.statistics && exam.statistics.question_count > 0;
    const hasPPT = exam.ppt && exam.ppt.status === 'completed';
    
    let actionHTML = '';
    if (!hasQuestions) {
        actionHTML = `<button class="exam-btn exam-btn-parse" onclick="handleParseExam(${exam.id})">🤖 AI解析</button>`;
    } else if (!hasPPT) {
        actionHTML = `<button class="exam-btn exam-btn-generate" onclick="handleGenerateExamPPT(${exam.id})">🚀 生成PPT</button>`;
    } else {
        actionHTML = `<div class="exam-badge">✅ 已完成</div>`;
    }
    
    wrapper.innerHTML = `
        <div class="exam-item">
            <div class="exam-icon">📝</div>
            <div class="exam-info">
                <div class="exam-title">${exam.title || '未命名试卷'}</div>
                <div class="exam-meta">
                    <span>${exam.statistics ? exam.statistics.section_count : 0} 大题</span>
                    <span>${exam.statistics ? exam.statistics.question_count : 0} 小题</span>
                </div>
            </div>
            <div class="exam-action">${actionHTML}</div>
        </div>
        <div class="exam-questions" id="questions-${exam.id}"></div>
    `;
    
    // 点击试卷项展开题目列表
    const examItem = wrapper.querySelector('.exam-item');
    examItem.addEventListener('click', (e) => {
        if (!e.target.classList.contains('exam-btn')) {
            toggleExamQuestions(exam.id);
        }
    });
    
    return wrapper;
}

// 切换试卷题目列表的展开/收起
async function toggleExamQuestions(examId) {
    const questionsDiv = document.getElementById(`questions-${examId}`);
    const allExamItems = document.querySelectorAll('.exam-item');
    const allQuestionsDiv = document.querySelectorAll('.exam-questions');
    
    // 如果点击的是当前已展开的试卷，则收起
    if (questionsDiv.classList.contains('show') && currentExamId === examId) {
        questionsDiv.classList.remove('show');
        allExamItems.forEach(item => item.classList.remove('active'));
        currentExamId = null;
        currentExamData = null;
        showView('welcome');
        DOM.pageTitle.textContent = '准备开始讲题';
        return;
    }
    
    // 收起所有其他试卷的题目列表
    allQuestionsDiv.forEach(div => div.classList.remove('show'));
    allExamItems.forEach(item => item.classList.remove('active'));
    
    // 加载并展开当前试卷的题目
    try {
        currentExamId = examId;
        
        const response = await fetch(`${API_BASE}/exam/${examId}`);
        const data = await response.json();
        
        if (data.success) {
            currentExamData = data;
            // 构建线性题目索引
            navList = [];
            data.sections.forEach((section, sIdx) => {
                section.questions.forEach((q, qIdx) => {
                    navList.push({ sIdx, qIdx });
                });
            });
            currentNavPos = -1;
            
            // 在侧边栏展开题目列表
            let questionsHTML = '';
            data.sections.forEach((section, sIdx) => {
                section.questions.forEach((question, qIdx) => {
                    questionsHTML += `<div class="exam-question-item" data-section="${sIdx}" data-question="${qIdx}">题目 ${question.number || question.full_number}</div>`;
                });
            });
            questionsDiv.innerHTML = questionsHTML;
            questionsDiv.classList.add('show');
            
            // 高亮当前试卷
            const currentExamItem = document.querySelector(`[data-exam-id="${examId}"] .exam-item`);
            if (currentExamItem) {
                currentExamItem.classList.add('active');
            }
            
            // 绑定题目点击事件
            questionsDiv.querySelectorAll('.exam-question-item').forEach(item => {
                item.addEventListener('click', (e) => {
                    e.stopPropagation();
                    const sIdx = parseInt(item.dataset.section);
                    const qIdx = parseInt(item.dataset.question);
                    showQuestion(sIdx, qIdx);
                    
                    // 高亮选中的题目
                    questionsDiv.querySelectorAll('.exam-question-item').forEach(q => q.classList.remove('active'));
                    item.classList.add('active');
                });
            });
            
            // 更新右侧内容
            DOM.pageTitle.textContent = data.exam.title || '试卷预览';
            showView('preview');
            showStats(data);
            
            // 自动显示第一题
            if (data.sections.length > 0 && data.sections[0].questions.length > 0) {
                showQuestion(0, 0);
                const firstQuestionItem = questionsDiv.querySelector('.exam-question-item');
                if (firstQuestionItem) {
                    firstQuestionItem.classList.add('active');
                }
            }
            
            // 显示下载按钮
            if (data.exam.ppt) {
                currentPptId = data.exam.ppt.id;
                DOM.downloadBtn.style.display = 'inline-flex';
            } else {
                DOM.downloadBtn.style.display = 'none';
            }
        }
    } catch (error) {
        showError('加载失败: ' + error.message);
    }
}

// ==========================================
// 解析和生成
// ==========================================
async function handleAIParse() {
    if (!selectedFile && !currentExamId) {
        showError('请先选择文件');
        return;
    }
    
    try {
        showProgress('AI智能解析', 40, '正在识别题目结构...');
        
        const parseResult = await parseExam(currentExamId);
        
        showProgress('生成PPT', 80, '正在生成PPT页面...');
        
        const pptResult = await generatePPT(currentExamId);
        currentPptId = pptResult.ppt_id;
        
        showProgress('完成', 100, `成功生成 ${pptResult.slide_count} 页PPT`);
        
        setTimeout(() => {
            // 刷新历史列表
            loadExamHistory();
            // 展开当前试卷的题目列表
            setTimeout(() => {
                toggleExamQuestions(currentExamId);
            }, 300);
        }, 1000);
        
    } catch (error) {
        showError('处理失败: ' + error.message);
    }
}

async function handleGenerate() {
    await handleAIParse();
}

// 处理试卷解析（从列表）
window.handleParseExam = async function(examId) {
    currentExamId = examId;
    await handleAIParse();
};

// 处理PPT生成（从列表）
window.handleGenerateExamPPT = async function(examId) {
    currentExamId = examId;
    
    try {
        showProgress('生成PPT', 60, '正在生成PPT页面...');
        
        const pptResult = await generatePPT(examId);
        currentPptId = pptResult.ppt_id;
        
        showProgress('完成', 100, `成功生成 ${pptResult.slide_count} 页PPT`);
        
        setTimeout(() => {
            // 刷新历史列表
            loadExamHistory();
            // 展开当前试卷的题目列表
            setTimeout(() => {
                toggleExamQuestions(examId);
            }, 300);
        }, 1000);
        
    } catch (error) {
        showError('生成失败: ' + error.message);
    }
};

async function handleDownload() {
    if (!currentPptId) {
        showError('没有可下载的PPT');
        return;
    }
    
    window.location.href = `${API_BASE}/download/${currentPptId}`;
    console.log('✅ 开始下载PPT');
}

// ==========================================
// API调用
// ==========================================
async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData
    });
    
    const data = await response.json();
    if (!data.success) {
        throw new Error(data.message || '上传失败');
    }
    
    console.log('✅ 上传成功, ID:', data.exam_id);
    return data.exam_id;
}

async function parseExam(examId) {
    const response = await fetch(`${API_BASE}/parse/${examId}`, {
        method: 'POST'
    });
    
    const data = await response.json();
    if (!data.success) {
        throw new Error(data.message || '解析失败');
    }
    
    console.log('✅ 解析完成');
    return data;
}

async function generatePPT(examId) {
    console.log(`🚀 发送生成PPT请求 - 试卷ID: ${examId}, 主题ID: ${selectedTheme}`);
    
    const response = await fetch(`${API_BASE}/generate/${examId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            theme: selectedTheme
        })
    });

    const data = await response.json();
    if (!data.success) {
        throw new Error(data.message || '生成失败');
    }

    console.log('✅ PPT生成完成, ID:', data.ppt_id);
    return data;
}

// ==========================================
// UI显示控制
// ==========================================
function showView(viewName) {
    DOM.welcomeView.style.display = 'none';
    DOM.progressView.style.display = 'none';
    DOM.previewView.style.display = 'none';
    
    if (viewName === 'welcome') {
        DOM.welcomeView.style.display = 'flex';
    } else if (viewName === 'progress') {
        DOM.progressView.style.display = 'flex';
    } else if (viewName === 'preview') {
        DOM.previewView.style.display = 'flex';
    }
}

function showProgress(title, percent, text) {
    showView('progress');
    DOM.progressTitle.textContent = title;
    DOM.progressBar.style.width = percent + '%';
    DOM.progressPercent.textContent = percent + '%';
    DOM.progressText.textContent = text;
}

function hideProgress() {
    DOM.progressView.style.display = 'none';
}

function showStats(data) {
    const stats = data.exam.statistics || {
        section_count: data.sections.length,
        question_count: data.sections.reduce((sum, s) => sum + s.questions.length, 0)
    };
    
    let html = `
        <div class="stat-card">
            <div class="stat-number">${stats.section_count}</div>
            <div class="stat-label">大题数量</div>
        </div>
        <div class="stat-card">
            <div class="stat-number">${stats.question_count}</div>
            <div class="stat-label">讲评单元</div>
        </div>
    `;
    
    if (data.exam.ppt) {
        html += `
            <div class="stat-card">
                <div class="stat-number">${data.exam.ppt.slide_count}</div>
                <div class="stat-label">PPT页数</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">${(data.exam.ppt.file_size / 1024 / 1024).toFixed(2)} MB</div>
                <div class="stat-label">文件大小</div>
            </div>
        `;
    }
    
    DOM.statsBar.innerHTML = html;
}

function showQuestion(sectionIdx, questionIdx) {
    if (!currentExamData) return;
    
    const section = currentExamData.sections[sectionIdx];
    const question = section.questions[questionIdx];
    // 更新当前线性位置
    const pos = navList.findIndex(it => it.sIdx === sectionIdx && it.qIdx === questionIdx);
    if (pos !== -1) currentNavPos = pos;
    
    // 高亮选中项
    document.querySelectorAll('.question-item').forEach((item, idx) => {
        let currentIdx = 0;
        for (let i = 0; i < currentExamData.sections.length; i++) {
            for (let j = 0; j < currentExamData.sections[i].questions.length; j++) {
                if (i === sectionIdx && j === questionIdx && idx === currentIdx) {
                    item.classList.add('active');
                } else if (idx === currentIdx) {
                    item.classList.remove('active');
                }
                currentIdx++;
            }
        }
    });
    
    // 构建内容HTML
    let html = '<div class="question-content">';
    
    // 标题 - 包含导航和下载按钮
    const navInfo = currentNavPos !== -1 ? `${currentNavPos + 1}/${navList.length}` : '';
    html += `
        <div class="question-header">
            <div class="question-title-row">
                <div class="question-title-group">
                    <div class="question-title">${section.title || '未命名'} > 题${question.number || question.full_number}</div>
                    ${navInfo ? `<span class="question-nav-info">${navInfo}</span>` : ''}
                </div>
                <div class="question-actions">
                    <button class="btn btn-ghost btn-nav" id="qPrevBtn" title="上一题">←</button>
                    <button class="btn btn-ghost btn-nav" id="qNextBtn" title="下一题">→</button>
                    <button class="btn btn-download btn-compact" id="qDownloadBtn">
                        <span class="btn-icon">📥</span>
                        <span>下载PPT</span>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // 大题背景（优先显示在最上方）
    if (section.background_text || (section.background_images && section.background_images.length > 0)) {
        html += '<div class="background-section" style="border-left-color: var(--text-muted)">';
        html += '<div class="background-label" style="color: var(--text-muted)">【大题背景】</div>';
        if (section.background_text) {
            html += `<div class="background-text">${escapeHtml(section.background_text)}</div>`;
        }
        if (section.background_images && section.background_images.length > 0) {
            const secEx = section.background_images_ex || [];
            section.background_images.forEach((imgPath) => {
                const encodedPath = btoa(unescape(encodeURIComponent(imgPath)));
                const cacheBust = `&ts=${Date.now()}`;
                let label = '';
                const found = secEx.find(it => it.path === imgPath);
                if (found && found.label) label = found.label;
                if (!label) label = resolveFigureLabel(imgPath, {});
                html += `<div class="background-image"><img src="${API_BASE}/image?path=${encodedPath}${cacheBust}" alt="大题背景图片"><div class="figure-label">${label}</div></div>`;
            });
        }
        html += '</div>';
    }

    // 题组（scoped）背景紧随大题背景之后
    const scopedText = (question.scoped_background_text || '').trim();
    const sectionText = (section.background_text || '').trim();
    const showScopedText = scopedText && scopedText !== sectionText; // 若与大题背景相同则不再显示
    const showScopedImages = question.scoped_background_images && question.scoped_background_images.length > 0;
    if (showScopedText || showScopedImages) {
        html += '<div class="background-section">';
        html += '<div class="background-label">背景：</div>';
        if (showScopedText) {
            html += `<div class="background-text">${escapeHtml(scopedText)}</div>`;
        }
        if (showScopedImages) {
            const scopedEx = question.scoped_background_images_ex || [];
            question.scoped_background_images.forEach((imgPath, idx) => {
                const encodedPath = btoa(unescape(encodeURIComponent(imgPath)));
                const cacheBust = `&ts=${Date.now()}`;
                let label = '';
                const found = scopedEx.find(it => it.path === imgPath);
                if (found && found.label) label = found.label;
                if (!label) label = resolveFigureLabel(imgPath, question);
                html += `<div class="background-image"><img src="${API_BASE}/image?path=${encodedPath}${cacheBust}" alt="背景图片"><div class="figure-label">${label}</div></div>`;
            });
        }
        html += '</div>';
    }

    // 主图占位（显示在背景信息下方，避免与背景重复）
    html += '<div id="__main_figure"></div>';

    // 题干 + 选项（紧凑）
    html += '<div class="dense-sep"></div>';
    // 题目元信息：仅在有值时展示，避免出现（?分）（未知）
    const metaParts = [];
    if (question.score) { metaParts.push(`（${question.score}）`); }
    if (question.question_type) { metaParts.push(`（${question.question_type}）`); }
    if (metaParts.length > 0) {
        html += `<div class="question-meta">${metaParts.join('')}</div>`;
    }
    html += `<div class="dense-stem">${escapeHtml(question.content)}</div>`;
    // 选项占位（真实选项在后面插入）
    html += '<div id="__opts_placeholder"></div>';

    // 将内容渲染到页面
    DOM.contentDisplay.innerHTML = html;

    // 渲染主图：仅当它未在背景块中出现时显示，且放在背景下面
    const mainFigHost = document.getElementById('__main_figure');
    const scopedImgs = (question.scoped_background_images || []);
    const sectionImgs = (section.background_images || []);
    const bgSet = new Set([ ...scopedImgs, ...sectionImgs ]);
    const questionImgs = (question.images || []);
    const questionImgsEx = (question.images_ex || []);
    const mainImg = questionImgs.length > 0 ? questionImgs[0] : null;
    if (mainFigHost && mainImg && !bgSet.has(mainImg)) {
        const encoded = btoa(unescape(encodeURIComponent(mainImg)));
        let label = '';
        const found = (questionImgsEx || []).find(it => it.path === mainImg);
        if (found && found.label) label = found.label;
        if (!label) label = resolveFigureLabel(mainImg, question);
        mainFigHost.outerHTML = `<div class="question-images"><div class="background-image"><img src="${API_BASE}/image?path=${encoded}" alt="题目图片"><div class="figure-label">${label}</div></div></div>`;
    } else if (mainFigHost) {
        // 若无主图或主图与背景重复，则不显示该占位
        mainFigHost.remove();
    }

    // 渲染左列两列选项
    const optsHost = document.getElementById('__opts_placeholder');
    if (optsHost && question.options && question.options.length > 0) {
        let optsHtml = '<div class="options-list dense-opts">';
        question.options.forEach(opt => { optsHtml += `<div class="option-item">${escapeHtml(opt)}</div>`; });
        optsHtml += '</div>';
        optsHost.outerHTML = optsHtml;
    }
    
    // 结束容器（question-content）
    html += '</div>';
}

// 上/下一题导航
function navigateQuestion(delta) {
    if (!currentExamData || navList.length === 0) return;
    if (currentNavPos === -1) currentNavPos = 0;
    currentNavPos = (currentNavPos + delta + navList.length) % navList.length;
    const { sIdx, qIdx } = navList[currentNavPos];
    showQuestion(sIdx, qIdx);
}

// 生成图表标注：表/图 + 序号（按当前题内顺序）
function makeFigureLabel(path, idx) {
    const name = (path || '').toLowerCase();
    const isTable = name.includes('table');
    return (isTable ? '表' : '图') + (idx + 1);
}

// 根据原试卷的语义编号推断（从文件名中抓取 _N 或显式“图N/表N”片段）
function resolveFigureLabel(path, question) {
    const base = (path || '').toLowerCase();
    // 1) 文件名含有 '图' 或 '表' + 数字
    const zhMatch = /([图表])(\d+)/.exec(path);
    if (zhMatch) return zhMatch[1] + zhMatch[2];
    // 2) 表格文件：table_XXX -> 表序号
    if (base.includes('table_')) {
        const m = /table_(\d+)/.exec(base);
        if (m) return '表' + m[1];
        return '表1';
    }
    // 3) 图片文件：img_xxx_12.png -> 图12
    const numMatch = /_(\d+)\.(png|jpg|jpeg|gif|webp)$/.exec(base);
    if (numMatch) return '图' + numMatch[1];
    // 4) 兜底：按顺序
    const idx = (question.images || []).indexOf(path);
    return (idx >= 0) ? ('图' + (idx + 1)) : '图1';
}

// 注释：原downloadAllQuestionsPPT函数已删除
// 现在统一使用后端生成的PPT，通过handleDownload()下载

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showError(message) {
    alert('❌ ' + message);
    console.error('错误:', message);
    hideProgress();
}

// 应用加载完成
