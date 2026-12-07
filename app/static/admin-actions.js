const adminResults = document.getElementById("admin-action-results");
const adminFeedback = document.getElementById("admin-action-feedback");
const adminFilterButton = document.getElementById("admin-action-filter-submit");
const adminReload = document.getElementById("admin-action-reload");
const adminStatusLabels = JSON.parse(adminResults.dataset.statusLabels);
const adminCsrfToken = document.querySelector('meta[name="csrf-token"]').content;
const adminCompanionButtons = document.querySelectorAll("[data-admin-companion]");
let adminActionsReady = true;

function setAdminActionsDisabled(disabled) {
    for (const button of adminResults.querySelectorAll("form[data-action-id] button")) {
        button.disabled = disabled;
    }
}

setAdminActionsDisabled(false);

adminResults.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches("form[data-action-id]")) {
        return;
    }
    event.preventDefault();
    if (!adminActionsReady || adminResults.disabled || !event.submitter) {
        return;
    }

    adminActionsReady = false;
    setAdminActionsDisabled(true);
    adminFilterButton.disabled = true;
    const companionStates = Array.from(adminCompanionButtons, (button) => [button, button.disabled]);
    for (const [button] of companionStates) {
        button.disabled = true;
    }
    adminFeedback.textContent = `正在处理${adminResults.dataset.entityLabel}…`;
    adminReload.hidden = true;
    const operation = new AbortController();
    const timeout = window.setTimeout(() => operation.abort(), 15000);
    let outcome = "";
    try {
        const response = await fetch(event.submitter.formAction, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": adminCsrfToken,
            },
            body: "{}",
            signal: operation.signal,
        });
        if (response.status === 401) {
            window.location.assign(adminResults.dataset.loginUrl);
            return;
        }

        const result = await response.json();
        if (result.error?.code === "FORBIDDEN") {
            window.location.reload();
            return;
        }
        outcome = response.ok
            ? `${adminResults.dataset.entityLabel} #${form.dataset.actionId} ${adminStatusLabels[result.data.status]}。`
            : result.error.message;
        adminFeedback.textContent = outcome;
        if (result.error?.code === "CSRF_INVALID") {
            adminReload.hidden = false;
            return;
        }

        if (response.ok || response.status === 409) {
            const page = await fetch(window.location.href, { signal: operation.signal });
            if (page.redirected) {
                window.location.assign(page.url);
                return;
            }
            if (page.status === 403) {
                window.location.reload();
                return;
            }
            if (!page.ok) {
                throw new Error("无法读取最新安排");
            }
            const updatedPage = new DOMParser().parseFromString(await page.text(), "text/html");
            const updatedResults = updatedPage.getElementById("admin-action-results");
            if (!updatedResults) {
                throw new Error("响应缺少管理列表");
            }
            adminResults.replaceChildren(...updatedResults.childNodes);
        }
        adminActionsReady = true;
    } catch {
        adminFeedback.textContent = outcome || "暂时无法确认操作结果。";
        adminReload.hidden = false;
    } finally {
        window.clearTimeout(timeout);
        setAdminActionsDisabled(!adminActionsReady);
        adminFilterButton.disabled = false;
        for (const [button, disabled] of companionStates) {
            button.disabled = disabled;
        }
        if (adminFeedback.textContent) {
            adminFeedback.focus();
        }
    }
});
