// Word2PPT 解析调试工具 - JavaScript逻辑

const API_BASE = 'http://localhost:5000/api';

let currentExamId = null;
let currentData = null;
let currentFilter = 'all';
let currentTab = 'detail';

// ============================================
// 初始化
// ============================================
document.addEventListener('DOMContentLoaded', () => {
    initEventListeners();
    loadExamList();
});

function initEventListeners() {
    // 筛选按钮
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            currentFilter = e.target.dataset.filter;
            renderParagraphs();
        });
    });

    // 标签页切换
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', (e) => {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            currentTab = e.target.dataset.tab;
            renderTabContent();
        });
    });
}

// ============================================
// 数据加载
// ============================================
async function loadExamList() {
    try {
        const response = await fetch(`${API_BASE}/exams`);
        const data = await response.json();

        const select = document.getElementById('examSelect');
        select.innerHTML = '<option value="">请选择试卷</option>';

        if (data.success && data.exams) {
            data.exams.forEach(exam => {
                const option = document.createElement('option');
                option.value = exam.id;
                option.textContent = `${exam.title} (${exam.uploaded_at})`;
                select.appendChild(option);
            });
        }
    } catch (error) {
        console.error('加载试卷列表失败:', error);
        alert('加载试卷列表失败，请检查后端服务是否运行');
    }
}

async function loadExam() {
    const examId = document.getElementById('examSelect').value;
    if (!examId) {
        alert('请选择试卷');
        return;
    }

    currentExamId = examId;
    showLoading();

    try {
        // 并行加载解析详情和问题诊断
        const [parseResponse, issuesResponse] = await Promise.all([
            fetch(`${API_BASE}/debug/parse/${examId}`),
            fetch(`${API_BASE}/debug/diagnose/${examId}`)
        ]);

        const parseData = await parseResponse.json();
        const issuesData = await issuesResponse.json();

        if (!parseData.success) {
            throw new Error(parseData.error);
        }

        currentData = {
            ...parseData,
            issues: issuesData.success ? issuesData.issues : []
        };

        // 更新统计信息
        updateStats(currentData.statistics);

        // 渲染段落列表
        renderParagraphs();

        // 渲染当前标签页
        renderTabContent();

    } catch (error) {
        console.error('加载试卷数据失败:', error);
        alert(`加载失败: ${error.message}`);
        hideLoading();
    }
}

function showLoading() {
    document.getElementById('paragraphsList').innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
        </div>
    `;
    document.getElementById('tabContent').innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
        </div>
    `;
}

function hideLoading() {
    // 加载完成后会自动替换内容，无需额外操作
}

// ============================================
// 渲染段落列表
// ============================================
function renderParagraphs() {
    if (!currentData || !currentData.paragraphs) {
        return;
    }

    const container = document.getElementById('paragraphsList');

    // 筛选段落
    let paragraphs = currentData.paragraphs;
    if (currentFilter !== 'all') {
        if (currentFilter === 'question') {
            paragraphs = paragraphs.filter(p => p.type.includes('question'));
        } else if (currentFilter === 'background') {
            paragraphs = paragraphs.filter(p => p.type.includes('background'));
        } else {
            paragraphs = paragraphs.filter(p => p.type === currentFilter);
        }
    }

    if (paragraphs.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <p>无匹配的段落</p>
            </div>
        `;
        return;
    }

    // 渲染段落
    container.innerHTML = paragraphs.map(para => `
        <div class="paragraph-item" data-index="${para.index}" onclick="selectParagraph(${para.index})">
            <div class="paragraph-type type-${para.type}">
                ${getTypeLabel(para.type)}
            </div>
            <div class="paragraph-text">${escapeHtml(para.text)}</div>
            ${para.images && para.images.length > 0 ? `
                <div class="paragraph-images">
                    📷 ${para.images.length} 张图片: ${para.images.join(', ')}
                </div>
            ` : ''}
        </div>
    `).join('');
}

function getTypeLabel(type) {
    const labels = {
        'section': '大题标题',
        'question_level1': '一级题目',
        'question_level2': '二级题目',
        'option': '选项',
        'background': '大题背景',
        'scoped_background': '局部背景',
        'other': '其他'
    };
    return labels[type] || type;
}

// ============================================
// 段落选择
// ============================================
function selectParagraph(index) {
    // 更新选中状态
    document.querySelectorAll('.paragraph-item').forEach(item => {
        item.classList.remove('selected');
        if (parseInt(item.dataset.index) === index) {
            item.classList.add('selected');
        }
    });

    // 切换到详情标签页
    currentTab = 'detail';
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
        if (tab.dataset.tab === 'detail') {
            tab.classList.add('active');
        }
    });

    // 显示段落详情
    showParagraphDetail(index);
}

async function showParagraphDetail(index) {
    const para = currentData.paragraphs.find(p => p.index === index);
    if (!para) return;

    const content = document.getElementById('tabContent');

    content.innerHTML = `
        <div class="detail-section">
            <h3>基本信息</h3>
            <div class="detail-item">
                <span class="detail-label">段落索引:</span>
                <span class="detail-value">${para.index}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">段落类型:</span>
                <span class="detail-value">
                    <span class="paragraph-type type-${para.type}">
                        ${getTypeLabel(para.type)}
                    </span>
                </span>
            </div>
            <div class="detail-item">
                <span class="detail-label">样式:</span>
                <span class="detail-value">${para.style}</span>
            </div>
        </div>

        <div class="detail-section">
            <h3>段落文本</h3>
            <div class="code-block">${escapeHtml(para.text)}</div>
        </div>

        ${para.section_info ? `
            <div class="detail-section">
                <h3>大题信息</h3>
                <div class="detail-item">
                    <span class="detail-label">大题编号:</span>
                    <span class="detail-value">${para.section_info.number}</span>
                </div>
                <div class="detail-item">
                    <span class="detail-label">大题标题:</span>
                    <span class="detail-value">${para.section_info.title}</span>
                </div>
                ${para.section_info.score ? `
                    <div class="detail-item">
                        <span class="detail-label">分值:</span>
                        <span class="detail-value">${para.section_info.score}</span>
                    </div>
                ` : ''}
            </div>
        ` : ''}

        ${para.question_info ? `
            <div class="detail-section">
                <h3>题目信息</h3>
                <div class="detail-item">
                    <span class="detail-label">题号:</span>
                    <span class="detail-value">${para.question_info.id}</span>
                </div>
                ${para.question_info.type ? `
                    <div class="detail-item">
                        <span class="detail-label">题型:</span>
                        <span class="detail-value">${para.question_info.type}</span>
                    </div>
                ` : ''}
                ${para.question_info.score ? `
                    <div class="detail-item">
                        <span class="detail-label">分值:</span>
                        <span class="detail-value">${para.question_info.score}</span>
                    </div>
                ` : ''}
            </div>
        ` : ''}

        ${para.images && para.images.length > 0 ? `
            <div class="detail-section">
                <h3>包含图片 (${para.images.length})</h3>
                <div class="code-block">${para.images.join('\n')}</div>
            </div>
        ` : ''}

        ${para.parsed_content ? `
            <div class="detail-section">
                <h3>解析结果 (JSON)</h3>
                <div class="code-block">${JSON.stringify(para.parsed_content, null, 2)}</div>
            </div>
        ` : ''}
    `;
}

// ============================================
// 标签页渲染
// ============================================
function renderTabContent() {
    if (currentTab === 'detail') {
        // 详情页已通过selectParagraph显示
        if (!document.querySelector('.paragraph-item.selected')) {
            document.getElementById('tabContent').innerHTML = `
                <div class="empty-state">
                    <p>请点击左侧段落查看详情</p>
                </div>
            `;
        }
    } else if (currentTab === 'issues') {
        renderIssues();
    } else if (currentTab === 'result') {
        renderFinalResult();
    }
}

function renderIssues() {
    const content = document.getElementById('tabContent');

    if (!currentData || !currentData.issues || currentData.issues.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <svg viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M11,7H13V13H11V7M11,15H13V17H11V15Z"/>
                </svg>
                <p>未发现解析问题</p>
            </div>
        `;
        return;
    }

    content.innerHTML = `
        <div class="issue-list">
            ${currentData.issues.map(issue => `
                <div class="issue-item ${issue.severity}">
                    <div class="issue-header">
                        <div class="issue-type">${issue.section || '全局'}</div>
                        <div class="issue-severity severity-${issue.severity}">
                            ${issue.severity === 'error' ? '错误' : '警告'}
                        </div>
                    </div>
                    <div class="issue-message">${issue.message}</div>
                    <div class="issue-suggestion">
                        💡 ${issue.suggestion}
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

function renderFinalResult() {
    const content = document.getElementById('tabContent');

    if (!currentData || !currentData.final_result) {
        content.innerHTML = '<div class="empty-state"><p>无数据</p></div>';
        return;
    }

    const sections = currentData.final_result.sections;

    content.innerHTML = `
        <div class="detail-section">
            <h3>解析结果总览</h3>
            <div class="code-block">共识别 ${sections.length} 个大题，包含以下内容：</div>
        </div>

        ${sections.map((section, i) => `
            <div class="detail-section">
                <h3>大题 ${i + 1}: ${section.number}、${section.title}</h3>
                <div class="detail-item">
                    <span class="detail-label">题目数量:</span>
                    <span class="detail-value">${section.question_count}</span>
                </div>
            </div>
        `).join('')}

        <div class="detail-section">
            <h3>图表池 (${Object.keys(currentData.figure_pool || {}).length})</h3>
            <div class="code-block">${JSON.stringify(currentData.figure_pool, null, 2)}</div>
        </div>
    `;
}

// ============================================
// 统计信息更新
// ============================================
function updateStats(stats) {
    if (!stats) return;

    document.getElementById('statParagraphs').textContent = stats.total_paragraphs || 0;
    document.getElementById('statSections').textContent = stats.sections || 0;
    document.getElementById('statQuestions').textContent = stats.questions || 0;
    document.getElementById('statImages').textContent = stats.images || 0;
}

// ============================================
// 工具函数
// ============================================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
