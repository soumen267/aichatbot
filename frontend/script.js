marked.setOptions({
    breaks: true,
    gfm: true
});

let activeController = null;
let allEndpoints = [];
let endpointCatalog = [];
const sessionId = window.crypto?.randomUUID
    ? window.crypto.randomUUID()
    : "session-" + Date.now();
const API_BASE = window.location.port === "8000" ? "" : "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = 15000;
const STICKY_CATEGORY_ORDER = [
    "Credentials",
    "Products",
    "Billing Models and Offers",
    "Shipping and Fulfillment",
    "Campaigns",
    "Prospects",
    "Payments",
    "Orders",
    "Customers",
    "Members",
    "Documentation"
];
const STICKY_CATEGORY_KEYWORDS = [
    { name: "Credentials", patterns: ["validate_credentials"] },
    { name: "Products", patterns: ["product_", "billing_model_", "offer_"] },
    { name: "Shipping and Fulfillment", patterns: ["shipping_method_", "repost_to_fulfillment"] },
    { name: "Campaigns", patterns: ["campaign_"] },
    { name: "Prospects", patterns: ["prospect_", "new_prospect"] },
    { name: "Payments", patterns: ["authorize_payment", "gateway_", "payment_router_", "get_alternative_provider", "three_d_redirect", "coupon_validate"] },
    { name: "Orders", patterns: ["new_order", "new_upsell", "upsell_import", "order_", "skip_next_billing", "subscription_order_update"] },
    { name: "Customers", patterns: ["customer_"] },
    { name: "Members", patterns: ["member_"] },
    { name: "Documentation", patterns: ["code_definitions", "paypal_guide", "gratify", "3d_verify", "stickyio_traffic_attribution"] }
];

function getSelectedProvider() {
    return document.getElementById("providerSelect")?.value || "sticky";
}

function formatProviderLabel(provider) {
    if (provider === "konnective") {
        return "Konnective";
    }
    if (provider === "shopify") {
        return "Shopify";
    }
    return "Sticky";
}

function createTimedController() {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort("timeout"), REQUEST_TIMEOUT_MS);
    return { controller, timeoutId };
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function renderEndpoints(endpoints) {
    const list = document.getElementById("endpointList");
    const provider = getSelectedProvider();
    if (provider === "sticky") {
        renderStickyGroupedEndpoints(endpoints, list);
        return;
    }

    list.innerHTML = endpoints.map((endpoint) => `
        <button class="endpoint-item" onclick="useEndpoint('${escapeHtml(endpoint)}')">${formatEndpointLabel(endpoint)}</button>
    `).join("");
}

function getEndpointMeta(endpoint) {
    return endpointCatalog.find((item) => item.endpoint === endpoint) || null;
}

function normalizeEndpointSearchValue(value) {
    return value
        .toLowerCase()
        .replace(/\/api\//g, "")
        .replace(/[_-]+/g, " ")
        .replace(/\s+/g, " ")
        .trim();
}

function formatEndpointLabel(endpoint) {
    const meta = getEndpointMeta(endpoint);
    if (meta?.display_name) {
        return meta.display_name;
    }

    const label = normalizeEndpointSearchValue(endpoint)
        .replace(/\bstickyio\b/g, "Sticky.io")
        .replace(/\b3d\b/g, "3D")
        .replace(/\bapi\b/g, "API");

    return label.replace(/\b\w/g, (char) => char.toUpperCase());
}

function getStickyCategory(endpoint) {
    const cleanEndpoint = endpoint.replace("/api/", "");
    const meta = getEndpointMeta(endpoint);
    if (meta?.type === "documentation") {
        return "Documentation";
    }

    for (const category of STICKY_CATEGORY_KEYWORDS) {
        if (category.patterns.some((pattern) => cleanEndpoint.includes(pattern))) {
            return category.name;
        }
    }

    return "Documentation";
}

function renderStickyGroupedEndpoints(endpoints, list) {
    const grouped = new Map();
    STICKY_CATEGORY_ORDER.forEach((category) => grouped.set(category, []));

    endpoints.forEach((endpoint) => {
        const category = getStickyCategory(endpoint);
        if (!grouped.has(category)) {
            grouped.set(category, []);
        }
        grouped.get(category).push(endpoint);
    });

    const sections = [];
    grouped.forEach((items, category) => {
        if (!items.length) {
            return;
        }

        const buttons = items.map((endpoint) => `
            <button class="endpoint-item endpoint-item-child" onclick="useEndpoint('${escapeHtml(endpoint)}')">${formatEndpointLabel(endpoint)}</button>
        `).join("");

        sections.push(`
            <details class="endpoint-group" ${category === "Orders" ? "open" : ""}>
                <summary class="endpoint-group-title">${category}</summary>
                <div class="endpoint-group-items">${buttons}</div>
            </details>
        `);
    });

    list.innerHTML = sections.join("");
}

function filterEndpoints() {
    const search = normalizeEndpointSearchValue(
        document.getElementById("endpointSearch").value
    );
    const filtered = allEndpoints.filter((endpoint) =>
        normalizeEndpointSearchValue(endpoint).includes(search)
    );
    renderEndpoints(filtered);
}

function useEndpoint(endpoint) {
    const language = document.getElementById("languageSelect").value;
    const shortEndpoint = formatEndpointLabel(endpoint);
    const isDocumentation = getEndpointMeta(endpoint)?.type === "documentation";
    document.getElementById("userInput").value = isDocumentation
        ? `Show documentation for ${shortEndpoint}`
        : `Show ${shortEndpoint} API in ${language}`;
    document.getElementById("userInput").focus();
}

async function loadEndpoints() {
    const endpointList = document.getElementById("endpointList");
    endpointList.innerHTML = "<div>Loading endpoints...</div>";
    const provider = getSelectedProvider();

    try {
        const response = await fetch(`${API_BASE}/endpoints?provider=${encodeURIComponent(provider)}`);
        if (!response.ok) {
            throw new Error("Backend endpoint list failed");
        }

        const data = await response.json();
        endpointCatalog = data.catalog || [];
        allEndpoints = data.endpoints || endpointCatalog.map((item) => item.endpoint) || [];
        if (allEndpoints.length) {
            renderEndpoints(allEndpoints);
        } else {
            endpointList.innerHTML = `<div class="state-card">${provider.charAt(0).toUpperCase() + provider.slice(1)} endpoints are not configured yet.</div>`;
        }
    } catch (error) {
        if (provider !== "sticky") {
            endpointCatalog = [];
            allEndpoints = [];
            endpointList.innerHTML = `<div class="state-card">${provider.charAt(0).toUpperCase() + provider.slice(1)} endpoints are not configured yet.</div>`;
            return;
        }

        try {
            const fallbackResponse = await fetch("/app/data/endpoints.json");
            if (!fallbackResponse.ok) {
                throw new Error("Static endpoint file failed");
            }

            const fallbackData = await fallbackResponse.json();
            endpointCatalog = Object.entries(fallbackData || {}).map(([endpoint, meta]) => ({
                endpoint,
                display_name: meta.display_name || null,
                type: meta.type || null
            }));
            allEndpoints = Object.keys(fallbackData || {});
            renderEndpoints(allEndpoints);
        } catch (fallbackError) {
            endpointList.innerHTML = '<div class="state-card error">Unable to load endpoints right now.</div>';
        }
    }
}

function usePrompt(basePrompt) {
    const language = document.getElementById("languageSelect").value;
    const input = document.getElementById("userInput");

    if (basePrompt.toLowerCase().includes("field")) {
        input.value = basePrompt;
    } else {
        input.value = `${basePrompt} in ${language}`;
    }

    input.focus();
}

function handleProviderChange() {
    const provider = getSelectedProvider();
    const emptyState = document.getElementById("chatEmptyState");
    const sidebarHeader = document.querySelector(".sidebar-header");
    if (sidebarHeader) {
        sidebarHeader.textContent = `${formatProviderLabel(provider)} API Calls`;
    }
    if (emptyState) {
        emptyState.textContent = provider === "sticky"
            ? "Search or select a Sticky endpoint to view API examples and documentation."
            : provider === "konnective"
                ? "Search or select a Konnective endpoint to view API and documentation details."
                : "Shopify integration is not configured yet.";
    }
    loadEndpoints();
}

function setButtonState(isRunning) {
    const button = document.getElementById("actionButton");
    button.textContent = isRunning ? "Stop" : "Send";
    button.classList.toggle("stop", isRunning);
}

function isDocumentationAnswer(answer, responseType) {
    return responseType === "documentation" || (answer.startsWith("# ") && answer.includes("## "));
}

function clearEmptyState() {
    const emptyState = document.getElementById("chatEmptyState");
    if (emptyState) {
        emptyState.remove();
    }
}

function handleAction() {
    if (activeController) {
        activeController.abort();
        return;
    }

    sendMessage();
}

document.getElementById("userInput").addEventListener("keypress", function(e) {
    if (e.key === "Enter") handleAction();
});

async function sendMessage() {
    let input = document.getElementById("userInput");
    let chatBox = document.getElementById("chatBox");

    let userText = input.value;
    if (!userText || activeController) return;
    clearEmptyState();

    const language = document.getElementById("languageSelect").value;
    const lowerText = userText.toLowerCase();
    if (
        !lowerText.includes("php") &&
        !lowerText.includes("python") &&
        !lowerText.includes("node js") &&
        !lowerText.includes("nodejs") &&
        !lowerText.includes("javascript")
    ) {
        if (
            lowerText.includes("code") ||
            lowerText.includes("api") ||
            lowerText.includes("example")
        ) {
            userText = `${userText} in ${language}`;
        }
    }

    chatBox.innerHTML += `
        <div class="message user">
            <div class="bubble">${userText}</div>
        </div>
    `;

    input.value = "";

    let loaderId = "loader-" + Date.now();

    chatBox.innerHTML += `
        <div class="message bot" id="${loaderId}">
            <div class="bubble">
                <div class="loader">
                    <span></span><span></span><span></span>
                </div>
            </div>
        </div>
    `;

    chatBox.scrollTop = chatBox.scrollHeight;
    const { controller, timeoutId } = createTimedController();
    activeController = controller;
    setButtonState(true);

    try {
        let response = await fetch(`${API_BASE}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: userText,
                session_id: sessionId,
                provider: getSelectedProvider()
            }),
            signal: activeController.signal
        });

        let data = await response.json();
        document.getElementById(loaderId).remove();

        const answer = typeof data.content === "string"
            ? data.content
            : (typeof data.answer === "string" ? data.answer : String(data.answer ?? ""));
        const responseType = typeof data.type === "string" ? data.type : "";

        let renderedAnswer = marked.parse(answer);
        if (answer.includes("```")) {
            renderedAnswer = renderedAnswer.replace(
                /<pre><code[^>]*>([\s\S]*?)<\/code><\/pre>/g,
                '<div class="code-actions"><button class="copy-btn" onclick="copyCode(this)">Copy</button></div><pre><code>$1</code></pre>'
            );
        }

        if (isDocumentationAnswer(answer, responseType)) {
            renderedAnswer = `<div class="doc-card">${renderedAnswer}</div>`;
        }

        chatBox.innerHTML += `
            <div class="message bot">
                <div class="bubble">${renderedAnswer}</div>
            </div>
        `;

    } catch (error) {
        const loader = document.getElementById(loaderId);
        if (loader) loader.remove();

        if (error.name === "AbortError") {
            const isTimeout = activeController?.signal?.reason === "timeout";
            chatBox.innerHTML += `
                <div class="message bot">
                    <div class="bubble"><div class="state-card error">${isTimeout ? "Request timed out. Please check whether the backend is running." : "Request stopped."}</div></div>
                </div>
            `;
        } else {
            chatBox.innerHTML += `
                <div class="message bot">
                    <div class="bubble"><div class="state-card error">Unable to fetch a response. Please try again.</div></div>
                </div>
            `;
        }
    } finally {
        clearTimeout(timeoutId);
        activeController = null;
        setButtonState(false);
    }

    chatBox.scrollTop = chatBox.scrollHeight;
}

async function copyCode(button) {
    const pre = button.parentElement.nextElementSibling;
    const text = pre ? pre.innerText : "";
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
    setTimeout(() => {
        button.textContent = "Copy";
    }, 1200);
}

loadEndpoints();
