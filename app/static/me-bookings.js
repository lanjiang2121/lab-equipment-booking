"use strict";

const cancelError = document.querySelector("#cancel-error");
const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
const requestTimeout = 15000;

function report(message) {
    cancelError.textContent = message;
}

async function cancelBooking(button) {
    if (!csrfToken) {
        report("页面令牌已失效，请刷新后重试。");
        return;
    }
    button.disabled = true;
    report("");
    try {
        const response = await fetch(button.dataset.cancelUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken,
            },
            body: "{}",
            signal: AbortSignal.timeout(requestTimeout),
        });
        if (response.status === 200) {
            window.location.reload();
            return;
        }
        const payload = await response.json().catch(() => null);
        report(payload?.error?.message || "取消失败，请刷新后重试。");
        // 状态已变化或记录不存在时，重载页面以显示数据库中的真实状态。
        if (response.status === 409 || response.status === 404) {
            window.setTimeout(() => window.location.reload(), 1200);
        }
    } catch {
        report("无法确认取消结果，请刷新后查看「我的预约」。");
    } finally {
        button.disabled = false;
    }
}

document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-cancel-url]");
    if (button) {
        cancelBooking(button);
    }
});
