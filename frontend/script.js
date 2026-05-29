// Global State
let sourceCodeContext = "";
let chatHistory = [];
let currentScale = 1;

// Base URL for API
const API_BASE = "/api";

// Initialize Mermaid
mermaid.initialize({
    startOnLoad: false,
    theme: 'default',
    flowchart: {
        curve: 'basis',
        rankSpacing: 60,
        nodeSpacing: 60
    }
});

// Configure Marked.js Options
marked.setOptions({
    breaks: true,
    gfm: true
});

// DOM Elements
const fileUpload = document.getElementById('file-upload');
const flowchartContainer = document.getElementById('flowchart-container');
const mermaidGraph = document.getElementById('mermaid-graph');
const emptyState = document.querySelector('.empty-state');
const loader = document.getElementById('loader');

const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const zoomInBtn = document.getElementById('zoom-in');
const zoomOutBtn = document.getElementById('zoom-out');
const resetZoomBtn = document.getElementById('reset-zoom');

// --- File Upload & Analysis ---

fileUpload.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (!file.name.endsWith('.py')) {
        alert("Please upload a Python (.py) file.");
        return;
    }

    loader.classList.remove('hidden');

    const formData = new FormData();
    formData.append("file", file);

    try {
        const response = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Analysis failed.");
        }

        // Store code context for chat
        sourceCodeContext = data.source_code;

        // Enable chat
        chatInput.disabled = false;
        sendBtn.disabled = false;

        // Clear chat history
        chatMessages.innerHTML = `
            <div class="message system-msg">
                <div class="msg-bubble">
                    <p>Successfully parsed <code>${data.filename}</code>. Showing dependency flowchart.</p>
                    <p>What would you like to know about this code?</p>
                </div>
            </div>
        `;
        chatHistory = [];

        // Generate and render flowchart
        await renderGraph(data.analysis.nodes, data.analysis.edges);

    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        loader.classList.add('hidden');
        fileUpload.value = ''; // Reset
    }
});

// --- Flowchart Generation ---

async function renderGraph(nodes, edges) {
    if ((!nodes || nodes.length === 0) && (!edges || edges.length === 0)) {
        emptyState.innerHTML = `<i class="fas fa-exclamation-circle fa-3x"></i><p>No functions or classes found to visualize.</p>`;
        emptyState.style.display = 'flex';
        mermaidGraph.style.display = 'none';
        return;
    }

    emptyState.style.display = 'none';
    mermaidGraph.style.display = 'block';

    // Reset Zoom
    currentScale = 1;
    mermaidGraph.style.transform = `scale(${currentScale})`;

    // Build Mermaid string
    let mermaidSrc = "graph TD;\n";

    // Adding nodes and subgraphs
    let subgraphs = {};
    let orphanNodes = [];

    nodes.forEach(node => {
        // Safe stringification for mermaid IDs and labels
        const safeId = node.id.replace(/[^a-zA-Z0-9]/g, '_');
        const label = `"${node.label}"`;

        if (node.type === 'class') {
            subgraphs[node.id] = { id: `sg_${safeId}`, label: label, children: [] };
        } else if (node.type === 'method' && node.parent) {
            if (!subgraphs[node.parent]) {
                subgraphs[node.parent] = { id: `sg_${node.parent.replace(/[^a-zA-Z0-9]/g, '_')}`, label: `"${node.parent}"`, children: [] };
            }
            subgraphs[node.parent].children.push(`    ${safeId}[${label}];\n`);
        } else {
            orphanNodes.push(`    ${safeId}[${label}];\n`);
        }
    });

    Object.values(subgraphs).forEach(sg => {
        mermaidSrc += `subgraph ${sg.id} [${sg.label}]\n`;
        sg.children.forEach(c => mermaidSrc += c);
        mermaidSrc += `end\n`;
    });

    orphanNodes.forEach(n => mermaidSrc += n);

    // Adding edges
    edges.forEach(edge => {
        const safeSource = edge.source.replace(/[^a-zA-Z0-9]/g, '_');
        const safeTarget = edge.target.replace(/[^a-zA-Z0-9]/g, '_');
        mermaidSrc += `${safeSource} --> ${safeTarget};\n`;
    });

    try {
        mermaidGraph.removeAttribute('data-processed');
        const { svg } = await mermaid.render('graphDiv', mermaidSrc);
        mermaidGraph.innerHTML = svg;
    } catch (e) {
        console.error("Mermaid parsing error:", e, mermaidSrc);
        mermaidGraph.innerHTML = `<p style="text-align:center;color:var(--text-secondary);margin-top:20px;">Could not render graph. Graph might be too complex or contain invalid syntax.</p>`;
    }
}

// --- Zoom Graph ---
function applyZoom() {
    // We scale the container for panning/zooming if needed, right now just rudimentary zoom
    mermaidGraph.style.transform = `scale(${currentScale})`;
}

zoomInBtn.onclick = () => {
    currentScale += 0.2;
    applyZoom();
};

zoomOutBtn.onclick = () => {
    currentScale = Math.max(0.2, currentScale - 0.2);
    applyZoom();
};

resetZoomBtn.onclick = () => {
    currentScale = 1;
    applyZoom();
};

// --- API Error Checking Utility ---
async function checkBackendAlive() {
    try {
        // Assume failure if error, we don't have a specific health endpoint but we can just skip it
    } catch (e) {
        console.warn("Backend might not be running.");
    }
}

// --- Chat Functionality ---

chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

sendBtn.addEventListener('click', sendMessage);

async function sendMessage() {
    const text = chatInput.value.trim();
    if (!text || !sourceCodeContext) return;

    // Add user message to UI
    addMessage("user", text);
    chatInput.value = '';

    // Prepare request
    const requestPayload = {
        source_code: sourceCodeContext,
        history: chatHistory,
        message: text
    };

    // Update frontend state
    chatHistory.push({ role: "user", content: text });

    // Show typing indicator
    const typingId = "msg-" + Date.now();
    addMessageHTML("bot", `<div class="typing-indicator" style="display:flex; align-items:center; gap:8px;">Analyzing code... <i class="fas fa-spinner fa-spin"></i></div>`, typingId);

    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestPayload)
        });

        const data = await response.json();
        const reply = data.reply || "No response received.";

        // Hide typing indicator
        const typingEl = document.getElementById(typingId);
        if (typingEl) typingEl.remove();

        // Add bot message
        addMessage("bot", reply);
        chatHistory.push({ role: "model", content: reply });

    } catch (error) {
        const typingEl = document.getElementById(typingId);
        if (typingEl) typingEl.remove();
        addMessage("bot", `**Error:** Request failed. Ensure the backend is running and \`GEMINI_API_KEY\` is set. Details: ${error.message}`);
    }
}

// Use marked to parse all bot responses from text
function addMessage(role, mdContent) {
    const htmlContent = role === "user" ? mdContent.replace(/\n/g, '<br>') : marked.parse(mdContent);
    addMessageHTML(role, htmlContent, "msg-" + Date.now());
}

function addMessageHTML(role, htmlContent, id) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}-msg`;
    msgDiv.id = id;

    msgDiv.innerHTML = `
        <div class="msg-bubble">
            ${htmlContent}
        </div>
    `;
    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}
