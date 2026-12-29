def build_shell_html(title: str = "SPack App") -> str:
    """Return a lightweight Thin Shell HTML with Virtual DOM, SPA router, script hydrator, and WS client."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{title}</title>
    <style>
        *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, Inter, sans-serif;
            -webkit-font-smoothing: antialiased;
            background: #09090b;
            color: #fafafa;
        }}
        a {{ color: inherit; text-decoration: none; }}
        button {{ font-family: inherit; }}
        @keyframes spack-spin {{
            to {{ transform: rotate(360deg); }}
        }}
        .spack-loader {{
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 14px;
            color: #94a3b8;
            font-size: 15px;
        }}
        .spack-spinner {{
            width: 36px;
            height: 36px;
            border: 3px solid rgba(148, 163, 184, 0.2);
            border-top-color: #38bdf8;
            border-radius: 50%;
            animation: spack-spin 0.8s linear infinite;
        }}
        #spack-translating {{
            position: fixed;
            top: 16px;
            right: 16px;
            z-index: 9999;
            display: none;
            align-items: center;
            gap: 8px;
            padding: 8px 14px;
            border-radius: 9999px;
            background: rgba(15, 23, 42, 0.92);
            border: 1px solid rgba(56, 189, 248, 0.4);
            color: #e0f2fe;
            font-size: 13px;
            backdrop-filter: blur(8px);
        }}
        .spack-mini-spinner {{
            width: 14px;
            height: 14px;
            border: 2px solid rgba(148, 163, 184, 0.3);
            border-top-color: #38bdf8;
            border-radius: 50%;
            animation: spack-spin 0.7s linear infinite;
        }}
        select[data-spack-lang]:hover,
        select[data-spack-lang]:focus {{
            border-color: #22d3ee !important;
            box-shadow: 0 0 12px rgba(34, 211, 238, 0.25) !important;
        }}
        select[data-spack-lang] option {{
            background: #0f172a;
            color: #f8fafc;
        }}
    </style>
</head>
<body style="background:#09090b;color:#fafafa;font-family:system-ui,-apple-system,sans-serif;margin:0">
    <div id="spack-translating">
        <div class="spack-mini-spinner"></div>
        <span>Translating...</span>
    </div>
    <div id="app">
        <div class="spack-loader">
            <div class="spack-spinner"></div>
            <div>Loading...</div>
        </div>
    </div>
    <script>
        (function () {{
            const proto = location.protocol === "https:" ? "wss" : "ws";
            let ws;

            function getNodeKey(node) {{
                if (!node || node.nodeType !== Node.ELEMENT_NODE) return null;
                return node.getAttribute("key") || node.id || null;
            }}

            function syncAttrs(oldEl, newEl) {{
                const oldAttrs = Array.from(oldEl.attributes);
                const newAttrs = Array.from(newEl.attributes);
                for (const attr of oldAttrs) {{
                    if (!newEl.hasAttribute(attr.name)) {{
                        oldEl.removeAttribute(attr.name);
                    }}
                }}
                for (const attr of newAttrs) {{
                    if (oldEl.getAttribute(attr.name) !== attr.value) {{
                        oldEl.setAttribute(attr.name, attr.value);
                    }}
                }}
            }}

            function morphNode(oldNode, newNode) {{
                if (oldNode.nodeType !== newNode.nodeType || oldNode.nodeName !== newNode.nodeName) {{
                    oldNode.replaceWith(newNode.cloneNode(true));
                    return;
                }}
                if (oldNode.nodeType === Node.TEXT_NODE) {{
                    if (oldNode.nodeValue !== newNode.nodeValue) {{
                        oldNode.nodeValue = newNode.nodeValue;
                    }}
                    return;
                }}
                if (oldNode.nodeType === Node.COMMENT_NODE) {{
                    if (oldNode.textContent !== newNode.textContent) {{
                        oldNode.textContent = newNode.textContent;
                    }}
                    return;
                }}
                if (oldNode.nodeType !== Node.ELEMENT_NODE) {{
                    return;
                }}
                const isFocusedInput =
                    (oldNode.tagName === "INPUT" || oldNode.tagName === "TEXTAREA") &&
                    document.activeElement === oldNode;

                syncAttrs(oldNode, newNode);

                if (isFocusedInput) {{
                    return;
                }}
                if ((oldNode.tagName === "INPUT" || oldNode.tagName === "TEXTAREA") && oldNode.value !== newNode.value) {{
                    oldNode.value = newNode.value;
                }}
                morphChildren(oldNode, newNode);
            }}

            function morphChildren(oldParent, newParent) {{
                const oldChildren = Array.from(oldParent.childNodes);
                const newChildren = Array.from(newParent.childNodes);
                const keyedOld = new Map();
                for (const child of oldChildren) {{
                    const k = getNodeKey(child);
                    if (k) keyedOld.set(k, child);
                }}

                let cursor = oldParent.firstChild;
                for (const newChild of newChildren) {{
                    const k = getNodeKey(newChild);
                    let match = k ? keyedOld.get(k) : null;
                    if (match) {{
                        keyedOld.delete(k);
                        if (match !== cursor) {{
                            oldParent.insertBefore(match, cursor);
                        }}
                        morphNode(match, newChild);
                        cursor = match.nextSibling;
                    }} else if (cursor && !getNodeKey(cursor)) {{
                        const next = cursor.nextSibling;
                        morphNode(cursor, newChild);
                        cursor = next;
                    }} else {{
                        oldParent.insertBefore(newChild.cloneNode(true), cursor);
                    }}
                }}

                while (cursor) {{
                    const next = cursor.nextSibling;
                    oldParent.removeChild(cursor);
                    cursor = next;
                }}
                for (const unused of keyedOld.values()) {{
                    if (unused.parentNode === oldParent) {{
                        oldParent.removeChild(unused);
                    }}
                }}
            }}

            function morph(target, newHtml) {{
                if (!target) return;
                const active = document.activeElement;
                const hasFocusedField =
                    active &&
                    target.contains(active) &&
                    (active.tagName === "INPUT" || active.tagName === "TEXTAREA");
                if (!hasFocusedField) {{
                    target.innerHTML = newHtml || "";
                    window.showTranslating(false);
                    return;
                }}
                const parser = new DOMParser();
                const doc = parser.parseFromString(`<body style="background:#09090b;color:#fafafa;font-family:system-ui,-apple-system,sans-serif;margin:0">${{newHtml || ""}}</body>`, "text/html");
                morphChildren(target, doc.body);
                window.showTranslating(false);
            }}

            async function runScripts(container) {{
                if (!container) return;
                const scripts = Array.from(container.querySelectorAll("script"));
                for (const oldScript of scripts) {{
                    const newScript = document.createElement("script");
                    for (const attr of Array.from(oldScript.attributes)) {{
                        newScript.setAttribute(attr.name, attr.value);
                    }}
                    if (oldScript.src) {{
                        await new Promise((resolve) => {{
                            newScript.addEventListener("load", resolve, {{ once: true }});
                            newScript.addEventListener("error", resolve, {{ once: true }});
                            oldScript.replaceWith(newScript);
                        }});
                    }} else {{
                        newScript.textContent = oldScript.textContent;
                        oldScript.replaceWith(newScript);
                    }}
                }}
            }}

            function getTgInitData() {{
                try {{
                    return (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initData) || "";
                }} catch (_e) {{
                    return "";
                }}
            }}

            function sendNav(path) {{
                if (ws && ws.readyState === WebSocket.OPEN) {{
                    const currentLang = localStorage.getItem("spack_lang") || navigator.language || "en";
                    ws.send(JSON.stringify({{
                        req_id: Date.now().toString(),
                        action: "GET",
                        path: path || location.pathname,
                        lang: currentLang,
                        headers: {{ lang: currentLang }},
                        init_data: getTgInitData(),
                        spack_sid: getSid(),
                        spack_token: getToken(),
                        spack_exp: getTokenExp(),
                    }}));
                }}
            }}

            window.showTranslating = (show = true) => {{
                const badge = document.getElementById("spack-translating");
                if (badge) badge.style.display = show ? "flex" : "none";
            }};

            window.hideTranslating = () => window.showTranslating(false);

            window.navigate = (path) => {{
                const target = path || "/";
                if (location.pathname !== target) {{
                    history.pushState({{}}, "", target);
                }}
                sendNav(target);
            }};

            function connect() {{
                ws = new WebSocket(`${{proto}}://${{location.host}}/ws`);

                ws.addEventListener("open", () => {{
                    sendNav(location.pathname);
                }});

                ws.addEventListener("message", async (event) => {{
                    try {{
                        const msg = JSON.parse(event.data);
                        if (msg.type === "set_cookie" && msg.name === "spack_sid" && msg.value) {{
                            setSid(msg.value);
                            return;
                        }}
                        if (msg.type === "set_token" && msg.token) {{
                            setToken(msg.token, msg.expires_at);
                            return;
                        }}
                        if (msg.type === "set_lang" && msg.lang) {{
                            try {{
                                localStorage.setItem("spack_lang", String(msg.lang));
                            }} catch (_e) {{}}
                            sendNav(location.pathname);
                            return;
                        }}
                        if (msg.set_lang) {{
                            try {{
                                localStorage.setItem("spack_lang", String(msg.set_lang));
                            }} catch (_e) {{}}
                            sendNav(location.pathname);
                        }}
                        if (msg.type === "set_localstorage" && msg.items && typeof msg.items === "object") {{
                            try {{
                                for (const [k, v] of Object.entries(msg.items)) {{
                                    localStorage.setItem(k, String(v));
                                }}
                            }} catch (_e) {{}}
                            return;
                        }}
                        if (msg.req_id && pending.has(msg.req_id)) {{
                            const handler = pending.get(msg.req_id);
                            pending.delete(msg.req_id);
                            if (msg.ok === false) handler.reject(new Error(msg.error || "WS error"));
                            else handler.resolve(msg.data !== undefined ? msg.data : msg);
                            if (msg.type === "render" || msg.type === "patch" || msg.type === "redirect") {{
                                // continue to apply UI update
                            }} else {{
                                return;
                            }}
                        }}
                        if (msg.type === "redirect" && msg.path) {{
                            if (location.pathname !== msg.path) {{
                                history.pushState({{}}, "", msg.path);
                            }}
                            sendNav(msg.path);
                            return;
                        }}
                        if (msg.type === "render") {{
                            if (msg.title) document.title = msg.title;
                            const app = document.getElementById("app");
                            if (app) {{
                                const html = msg.html || msg.data || "";
                                morph(app, html);
                                const savedLang = getLang();
                                if (savedLang) {{
                                    const langSelect = app.querySelector("select[data-spack-lang]");
                                    if (langSelect) langSelect.value = savedLang;
                                }}
                                await runScripts(app);
                            }}
                            window.showTranslating(false);
                        }} else if (msg.type === "patch" && msg.id) {{
                            const el = document.getElementById(msg.id);
                            if (el) morph(el, msg.html || "");
                            window.showTranslating(false);
                        }} else if (msg.type === "js" && typeof msg.code === "string") {{
                            new Function(msg.code)();
                        }}
                    }} catch (_err) {{
                        console.log("SPack WS:", event.data);
                    }}
                }});

                ws.addEventListener("close", () => {{
                    setTimeout(connect, 1500);
                }});
            }}

            const pending = new Map();
            let reqCounter = 0;

            function getSid() {{
                try {{
                    return localStorage.getItem("spack_sid") || null;
                }} catch (_e) {{
                    return null;
                }}
            }}

            function setSid(sid) {{
                try {{
                    localStorage.setItem("spack_sid", sid);
                }} catch (_e) {{}}
                document.cookie = `spack_sid=${{sid}}; path=/; SameSite=Lax`;
            }}

            function getToken() {{
                try {{
                    return localStorage.getItem("spack_token") || null;
                }} catch (_e) {{
                    return null;
                }}
            }}

            function getTokenExp() {{
                try {{
                    const raw = localStorage.getItem("spack_exp");
                    return raw ? Number(raw) : 0;
                }} catch (_e) {{
                    return 0;
                }}
            }}

            function setToken(token, expiresAt) {{
                try {{
                    localStorage.setItem("spack_token", token);
                    if (expiresAt !== undefined && expiresAt !== null) {{
                        localStorage.setItem("spack_exp", String(expiresAt));
                    }}
                }} catch (_e) {{}}
            }}

            function getLang() {{
                try {{
                    return localStorage.getItem("spack_lang") || null;
                }} catch (_e) {{
                    return null;
                }}
            }}

            function sendRequest(payload) {{
                return new Promise((resolve, reject) => {{
                    if (!ws || ws.readyState !== WebSocket.OPEN) {{
                        reject(new Error("WebSocket is not connected"));
                        return;
                    }}
                    const reqId = `r_${{++reqCounter}}`;
                    pending.set(reqId, {{ resolve, reject }});
                    const currentLang = localStorage.getItem("spack_lang") || navigator.language || "en";
                    ws.send(JSON.stringify({{
                        ...payload,
                        req_id: reqId,
                        lang: currentLang,
                        headers: {{ lang: currentLang }},
                        init_data: getTgInitData(),
                        spack_sid: getSid(),
                        spack_token: getToken(),
                        spack_exp: getTokenExp(),
                    }}));
                }});
            }}

            window.wsFetch = (action, path, body = {{}}) =>
                sendRequest({{ action: String(action || "GET").toUpperCase(), path, body }});

            window.spfbt = (fnToken, args = {{}}) => {{
                const payload = Object.assign({{}}, args || {{}});
                try {{
                    const active = document.activeElement;
                    const container =
                        (active && active.closest && (active.closest("form") || active.closest("[data-spack-form]"))) ||
                        document.querySelector("form") ||
                        document;
                    if (container) {{
                        const fields = container.querySelectorAll("input, textarea, select");
                        for (const el of fields) {{
                            const key = el.name || el.id;
                            if (!key || Object.prototype.hasOwnProperty.call(payload, key)) continue;
                            if (el.type === "checkbox") payload[key] = el.checked;
                            else payload[key] = el.value;
                        }}
                    }}
                }} catch (_e) {{}}
                return sendRequest({{ action: "SPFBT", fn: fnToken, args: payload }});
            }};

            window.wsSub = (room) =>
                sendRequest({{ action: "SUB", room }});

            window.rpc = (action, args = {{}}) => {{
                if (ws && ws.readyState === WebSocket.OPEN) {{
                    ws.send(JSON.stringify({{ type: "rpc", action, args }}));
                }}
            }};

            document.addEventListener("submit", (e) => {{
                const form = e.target;
                if (!form || form.tagName !== "FORM") return;
                const action = form.getAttribute("action");
                if (action && action.startsWith("/")) {{
                    e.preventDefault();
                    const payload = {{}};
                    for (const el of form.querySelectorAll("input, textarea, select")) {{
                        const key = el.name || el.id;
                        if (!key) continue;
                        payload[key] = el.type === "checkbox" ? el.checked : el.value;
                    }}
                    window.wsFetch(form.getAttribute("method") || "POST", action, payload);
                }}
            }});

            document.addEventListener("click", (e) => {{
                const link = e.target.closest("a");
                if (!link) return;
                const href = link.getAttribute("href");
                if (!href || !href.startsWith("/") || link.target === "_blank") return;
                e.preventDefault();
                window.navigate(href);
            }});

            window.addEventListener("popstate", () => {{
                sendNav(location.pathname);
            }});

            connect();
        }})();
    </script>
</body>
</html>
"""


THIN_SHELL_HTML = build_shell_html()
