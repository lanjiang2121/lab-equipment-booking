const bookingResults = document.getElementById("booking-results");
const bookingFeedback = document.getElementById("booking-action-feedback");
const bookingFilterButton = document.getElementById("booking-filter-submit");
const bookingReload = document.getElementById("booking-action-reload");
const bookingStatusLabels = JSON.parse(bookingResults.dataset.statusLabels);
const bookingCsrfToken = document.querySelector('meta[name="csrf-token"]').content;
let bookingActionsReady = true;

function setBookingActionsDisabled(disabled) {
    for (const button of bookingResults.querySelectorAll("form[data-booking-id] button")) {
        button.disabled = disabled;
    }
}

setBookingActionsDisabled(false);

bookingResults.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches("form[data-booking-id]")) {
        return;
    }
    event.preventDefault();
    if (!bookingActionsReady || !event.submitter) {
        return;
    }

    bookingActionsReady = false;
    setBookingActionsDisabled(true);
    bookingFilterButton.disabled = true;
    bookingFeedback.textContent = "正在处理预约…";
    bookingReload.hidden = true;
    const operation = new AbortController();
    const timeout = window.setTimeout(() => operation.abort(), 15000);
    let outcome = "";
    try {
        const response = await fetch(event.submitter.formAction, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": bookingCsrfToken,
            },
            body: "{}",
            signal: operation.signal,
        });
        if (response.status === 401) {
            window.location.assign(bookingResults.dataset.loginUrl);
            return;
        }

        const result = await response.json();
        if (result.error?.code === "FORBIDDEN") {
            window.location.reload();
            return;
        }
        outcome = response.ok
            ? `预约 #${form.dataset.bookingId} ${bookingStatusLabels[result.data.status]}。`
            : result.error.message;
        bookingFeedback.textContent = outcome;
        if (result.error?.code === "CSRF_INVALID") {
            bookingReload.hidden = false;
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
                throw new Error("无法读取最新预约安排");
            }
            const updatedPage = new DOMParser().parseFromString(await page.text(), "text/html");
            const updatedResults = updatedPage.getElementById("booking-results");
            if (!updatedResults) {
                throw new Error("响应缺少预约安排");
            }
            bookingResults.replaceChildren(...updatedResults.childNodes);
        }
        bookingActionsReady = true;
    } catch {
        bookingFeedback.textContent = outcome || "暂时无法确认操作结果。";
        bookingReload.hidden = false;
    } finally {
        window.clearTimeout(timeout);
        setBookingActionsDisabled(!bookingActionsReady);
        bookingFilterButton.disabled = false;
        if (bookingFeedback.textContent) {
            bookingFeedback.focus();
        }
    }
});
