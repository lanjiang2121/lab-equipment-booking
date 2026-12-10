"use strict";

const form = document.querySelector("#equipment-booking");
const fieldset = form.querySelector("fieldset");
const submitButton = form.querySelector("button[type=submit]");
const slots = document.querySelector("#bookable-slots");
const empty = document.querySelector("#bookable-slots-empty");
const feedback = document.querySelector("#booking-error");
const retryRefresh = document.querySelector("#retry-slot-refresh");
const statusText = document.querySelector("#booking-status span");
const myBookings = document.querySelector("#booking-status a");
const slotRow = slots.firstElementChild.cloneNode(true);
const requestTimeout = 15000;
const slotIdPattern = /^[1-9][0-9]*$/;
let conflictMessage = "";

const conflictMessages = new Map([
    ["SLOT_OCCUPIED", "时段已被占用。"],
    ["SLOT_CLOSED", "时段已关闭。"],
    ["SLOT_NOT_BOOKABLE", "时段已不可预约。"],
]);

function showAvailableSlots() {
    const hasSlots = slots.childElementCount > 0;
    slots.hidden = !hasSlots;
    empty.hidden = hasSlots;
    submitButton.hidden = !hasSlots;
}

function displayPeriod(utcPeriod) {
    const utcPlusEight = utcPeriod.map((value) => new Date(Date.parse(value) + 8 * 60 * 60 * 1000));
    if (utcPlusEight.some((value) => value.getUTCFullYear() > 9999)) {
        return utcPeriod;
    }
    return utcPlusEight.map((value) =>
        value.toISOString().slice(0, 19).replace("T", " ") + "+08:00"
    );
}

function renderSlot(slot) {
    const row = slotRow.cloneNode(true);
    row.dataset.slotId = slot.id;
    row.querySelector("input").value = slot.id;
    const utcPeriod = [slot.starts_at, slot.ends_at];
    const display = displayPeriod(utcPeriod);
    row.querySelectorAll("time").forEach((time, i) => {
        time.dateTime = utcPeriod[i];
        time.textContent = display[i];
    });
    return row;
}

async function responseError(response) {
    return (await response.json().catch(() => null))?.error;
}

async function refreshSlots() {
    feedback.textContent = conflictMessage;
    retryRefresh.hidden = true;
    slots.replaceChildren();
    submitButton.hidden = true;
    try {
        const response = await fetch(form.dataset.slotsUrl, {
            signal: AbortSignal.timeout(requestTimeout),
        });
        if (!response.ok) {
            const error = await responseError(response);
            throw new Error(error?.message || "请重试。");
        }

        // 匹配完整 JSON 字符串，避免把字符串内容误读成字段，再保留 id 的原始十进制值。
        const idTokens = /"id"\s*:\s*([1-9][0-9]*)(?=\s*[,}])|"(?:[^"\\]|\\.)*"/g;
        const payload = JSON.parse((await response.text()).replace(
            idTokens, (token, digits) => digits ? '"id":"' + digits + '"' : token
        ));
        for (const slot of payload.data.items.filter((item) => slotIdPattern.test(item.id))) {
            slots.append(renderSlot(slot));
        }
        showAvailableSlots();
        return slots.querySelector("input") ?? empty;
    } catch (error) {
        slots.replaceChildren();
        feedback.textContent += " 可约时段刷新失败。" +
            (error.name === "Error" ? error.message : "请重试。");
        empty.hidden = true;
        retryRefresh.hidden = false;
        return retryRefresh;
    }
}

retryRefresh.addEventListener("click", async () => {
    retryRefresh.disabled = true;
    const focusTarget = await refreshSlots();
    retryRefresh.disabled = false;
    focusTarget.focus();
});

form.addEventListener("change", () => {
    submitButton.disabled = fieldset.disabled || !form.querySelector("input[name=slot_id]:checked");
});

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const selected = form.querySelector("input[name=slot_id]:checked");
    if (fieldset.disabled || !selected || !slotIdPattern.test(selected.value)) {
        return;
    }

    feedback.textContent = "";
    statusText.textContent = "";
    myBookings.hidden = true;
    const token = document.querySelector('meta[name="csrf-token"]')?.content;
    if (!token) {
        feedback.textContent = "页面令牌已失效，请刷新。";
        return;
    }

    fieldset.disabled = true;
    submitButton.disabled = true;
    statusText.textContent = "正在提交预约…";
    let focusTarget;
    try {
        const response = await fetch(form.action, {
            method: "POST",
            signal: AbortSignal.timeout(requestTimeout),
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": token,
            },
            // 保留所选时段的整数编号，避免转成 JavaScript Number 时舍入。
            body: `{"slot_id":${selected.value}}`,
        });
        statusText.textContent = "";
        if (response.status === 201) {
            statusText.textContent = "预约已提交，待审批";
            myBookings.hidden = false;
            selected.closest("li").remove();
            showAvailableSlots();
            focusTarget = myBookings;
        } else {
            const error = await responseError(response);
            if (response.status === 409) {
                conflictMessage = conflictMessages.get(error?.code) ||
                    error?.message || "该时段暂不可预约。";
                focusTarget = await refreshSlots();
            } else {
                feedback.textContent = error?.message || "预约提交失败，请刷新页面后重试。";
            }
        }
    } catch {
        statusText.textContent = "";
        selected.checked = false;
        feedback.textContent = "无法确认预约结果，请重新登录或刷新后查看「我的预约」。";
    } finally {
        fieldset.disabled = false;
        submitButton.disabled = !form.querySelector("input[name=slot_id]:checked");
        focusTarget?.focus();
    }
});
