// ==============================================================
// static/js/app.js
// ==============================================================
// WHY THIS FILE EXISTS:
//   All JavaScript for the chat interface.
//   Handles: sending messages, creating sessions, uploading
//   resumes, rendering AI responses (with markdown).
//
// KEY FUNCTIONS:
//   sendMessage()      → POST /api/chat/message → display response
//   createNewSession() → POST /api/sessions     → reload with new session
//   uploadResume()     → POST /api/resume/upload
//   loadSession()      → navigate to /?session_id=N
// ==============================================================

// USER_ID is set in base.html from the Jinja2 template
// All API calls use this ID to identify the current user

// ── Session Management ───────────────────────────────────────

/**
 * Creates a new chat session and navigates to it.
 * Called when user clicks "New Chat" button.
 */
async function createNewSession() {
    try {
        const response = await fetch('/api/sessions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: USER_ID,
                title: 'New Conversation'
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Failed to create session');
        }

        const session = await response.json();
        // Navigate to the chat page with the new session
        window.location.href = `/?session_id=${session.id}`;

    } catch (error) {
        console.error('Create session error:', error);
        alert('Failed to create new chat: ' + error.message);
    }
}

/**
 * Navigates to a specific session.
 * Called when user clicks a session in the sidebar.
 */
function loadSession(sessionId) {
    window.location.href = `/?session_id=${sessionId}`;
}

// ── Chat Functionality ───────────────────────────────────────

/**
 * Main function: sends a message and displays the response.
 *
 * FLOW:
 *   1. Get text from input
 *   2. If no session, create one first
 *   3. Display user message immediately (optimistic UI)
 *   4. Show typing indicator
 *   5. POST to /api/chat/message
 *   6. Display AI response with markdown rendering
 *   7. Hide typing indicator
 */
async function sendMessage() {
    const input = document.getElementById('messageInput');
    const messageText = input.value.trim();

    if (!messageText) return;  // Don't send empty messages

    // Make sure we have a session
    if (!currentSessionId) {
        // Create a new session first, then send
        try {
            const sessionRes = await fetch('/api/sessions', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: USER_ID, title: 'New Conversation' })
            });
            const session = await sessionRes.json();
            currentSessionId = session.id;

            // Update URL without page reload
            window.history.pushState({}, '', `/?session_id=${currentSessionId}`);

            // Clear the welcome screen
            const welcomeScreen = document.querySelector('.welcome-screen');
            if (welcomeScreen) welcomeScreen.remove();

        } catch (e) {
            alert('Failed to start conversation: ' + e.message);
            return;
        }
    }

    // Clear input
    input.value = '';
    input.style.height = 'auto';

    // Disable send button while processing
    const sendBtn = document.getElementById('sendButton');
    sendBtn.disabled = true;

    // Step 1: Display user message immediately (optimistic UI)
    appendMessage('user', messageText);
    scrollToBottom();

    // Step 2: Show typing indicator
    showTypingIndicator();

    try {
        // Step 3: Send to API
        const response = await fetch('/api/chat/message', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: USER_ID,
                session_id: currentSessionId,
                message: messageText
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Failed to get response');
        }

        const data = await response.json();

        // Step 4: Display AI response
        hideTypingIndicator();
        appendMessage('assistant', data.ai_response.content, true);  // true = render markdown
        scrollToBottom();

        // Update session title in sidebar if it changed
        updateSidebarSession(currentSessionId);

    } catch (error) {
        hideTypingIndicator();
        appendMessage('assistant', `❌ Error: ${error.message}. Please try again.`, false);
        console.error('Chat error:', error);
    } finally {
        sendBtn.disabled = false;
    }
}

/**
 * Sends a pre-written quick message from the welcome screen.
 * Creates a session if needed and sends the message.
 */
async function sendQuickMessage(text) {
    // If we don't have a session, create one
    if (!currentSessionId) {
        try {
            const sessionRes = await fetch('/api/sessions', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: USER_ID, title: 'New Conversation' })
            });
            const session = await sessionRes.json();
            currentSessionId = session.id;
            window.history.pushState({}, '', `/?session_id=${currentSessionId}`);

            const welcomeScreen = document.querySelector('.welcome-screen');
            if (welcomeScreen) welcomeScreen.remove();
        } catch (e) {
            alert('Could not start chat: ' + e.message);
            return;
        }
    }

    document.getElementById('messageInput').value = text;
    await sendMessage();
}

// ── Message Rendering ────────────────────────────────────────

/**
 * Appends a message bubble to the chat window.
 *
 * @param {string} role - 'user' or 'assistant'
 * @param {string} content - Message text
 * @param {boolean} renderMarkdown - If true, parse markdown
 */
function appendMessage(role, content, renderMarkdown = false) {
    const container = document.getElementById('chatMessages');
    if (!container) return;

    const isUser = role === 'user';
    const avatarContent = isUser
        ? (typeof USER_ID !== 'undefined' ? 'U' : 'U')
        : '🤖';

    // Format time
    const now = new Date();
    const time = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    // Parse markdown for AI responses
    const renderedContent = renderMarkdown && typeof marked !== 'undefined'
        ? marked.parse(content)
        : escapeHtml(content).replace(/\n/g, '<br>');

    const messageHTML = `
        <div class="message ${role}">
            <div class="message-avatar">${avatarContent}</div>
            <div class="message-body">
                <div class="message-content">${renderedContent}</div>
                <div class="message-time">${time}</div>
            </div>
        </div>
    `;

    // Insert BEFORE the typing indicator (if visible)
    const typingIndicator = document.getElementById('typingIndicator');
    if (typingIndicator) {
        container.insertBefore(
            createElementFromHTML(messageHTML),
            typingIndicator
        );
    } else {
        container.insertAdjacentHTML('beforeend', messageHTML);
    }
}

/**
 * Creates a DOM element from an HTML string.
 */
function createElementFromHTML(htmlString) {
    const div = document.createElement('div');
    div.innerHTML = htmlString.trim();
    return div.firstChild;
}

/**
 * Escapes HTML special characters to prevent XSS.
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

// ── Typing Indicator ─────────────────────────────────────────

function showTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.style.display = 'block';
        scrollToBottom();
    }
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) indicator.style.display = 'none';
}

// ── Input Handling ───────────────────────────────────────────

/**
 * Handles keyboard shortcuts in the chat input.
 * Enter = send, Shift+Enter = new line
 */
function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();  // Prevent newline from being added
        sendMessage();
    }
}

/**
 * Auto-resizes the textarea as user types.
 * Grows up to a max height, then scrolls internally.
 */
function autoResize(textarea) {
    textarea.style.height = 'auto';
    const maxHeight = 160;
    const newHeight = Math.min(textarea.scrollHeight, maxHeight);
    textarea.style.height = newHeight + 'px';
}

// ── Resume Upload ────────────────────────────────────────────

/**
 * Handles resume file upload.
 * Shows progress bar during upload, then refreshes the page.
 *
 * @param {HTMLInputElement} input - The file input element
 */
async function uploadResume(input) {
    if (!input.files || !input.files[0]) return;

    const file = input.files[0];
    const progressDiv = document.getElementById('uploadProgress');
    const progressFill = document.getElementById('progressFill');
    const uploadStatus = document.getElementById('uploadStatus');

    // Show progress bar
    progressDiv.style.display = 'block';
    uploadStatus.textContent = `Uploading "${file.name}"...`;
    progressFill.style.width = '30%';

    // Build form data (multipart/form-data for file upload)
    const formData = new FormData();
    formData.append('user_id', USER_ID);
    formData.append('file', file);

    try {
        progressFill.style.width = '50%';
        uploadStatus.textContent = 'Processing resume with AI...';

        const response = await fetch('/api/resume/upload', {
            method: 'POST',
            body: formData  // NOTE: Don't set Content-Type header - browser does it with boundary
        });

        progressFill.style.width = '90%';

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Upload failed');
        }

        progressFill.style.width = '100%';
        uploadStatus.textContent = `✅ ${data.message}`;

        // Refresh page after 1.5 seconds to show updated resume status
        setTimeout(() => { window.location.reload(); }, 1500);

    } catch (error) {
        uploadStatus.textContent = `❌ Upload failed: ${error.message}`;
        progressFill.style.width = '0%';
        progressFill.style.background = 'var(--danger)';
        console.error('Upload error:', error);
    }

    // Clear file input so same file can be uploaded again
    input.value = '';
}

// ── Sidebar Utilities ────────────────────────────────────────

/**
 * Updates the sidebar session list after the first message
 * (to show the auto-generated title).
 */
async function updateSidebarSession(sessionId) {
    try {
        const response = await fetch(`/api/sessions?user_id=${USER_ID}`);
        const sessions = await response.json();

        const sessionsList = document.getElementById('sessionsList');
        if (!sessionsList) return;

        // Update the title in the sidebar
        const sessionItem = sessionsList.querySelector(
            `.session-item[onclick="loadSession(${sessionId})"]`
        );

        if (sessionItem) {
            const session = sessions.find(s => s.id === sessionId);
            if (session) {
                const titleEl = sessionItem.querySelector('.session-title');
                if (titleEl) {
                    titleEl.textContent = session.title.length > 40
                        ? session.title.substring(0, 40) + '...'
                        : session.title;
                }
            }
        }
    } catch (e) {
        // Non-critical, just log
        console.debug('Could not update sidebar:', e);
    }
}

// ── Scroll Utility ───────────────────────────────────────────

/**
 * Scrolls the chat messages area to the bottom.
 * Called after each new message.
 */
function scrollToBottom() {
    const container = document.getElementById('chatMessages');
    if (container) {
        setTimeout(() => {
            container.scrollTop = container.scrollHeight;
        }, 50);  // Small delay to let DOM update
    }
}

// ── Initialize Page ──────────────────────────────────────────

document.addEventListener('DOMContentLoaded', function () {
    // Auto-focus the chat input if on chat page
    const chatInput = document.getElementById('messageInput');
    if (chatInput) {
        chatInput.focus();
    }

    // Scroll to bottom of existing messages
    scrollToBottom();
});
