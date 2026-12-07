const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const {test} = require("node:test");
const vm = require("node:vm");

const script = readFileSync(path.join(__dirname, "../app/static/admin-actions.js"), "utf8");

for (const scenario of [
    {name: "关闭时段", page: "/admin?equipment_id=2", route: "/api/admin/slots/51/close",
        entity: "时段", status: 200, body: {data: {status: "CLOSED"}}, message: "时段 #51 已关闭。"},
    {name: "关闭时段冲突", page: "/admin?equipment_id=2", route: "/api/admin/slots/51/close",
        entity: "时段", status: 409, body: {error: {code: "SLOT_HAS_ACTIVE_BOOKING", message: "时段仍有有效预约"}},
        message: "时段仍有有效预约"},
    {name: "驳回预约", page: "/admin/bookings?equipment_id=2&status=PENDING", route: "/api/admin/bookings/51/reject",
        entity: "预约", status: 200, body: {data: {status: "REJECTED"}}, message: "预约 #51 已驳回。"},
]) {
    test(`${scenario.name}后刷新当前筛选`, async () => {
        const button = {disabled: true};
        const filterButton = {disabled: false};
        const companion = {disabled: false};
        const feedback = {textContent: "", focus() {}};
        const reload = {hidden: true};
        const requests = [];
        let submit, finishWrite, replacement;
        const pendingWrite = new Promise((resolve) => { finishWrite = resolve; });
        const results = {
            dataset: {entityLabel: scenario.entity, statusLabels: '{"CLOSED":"已关闭","REJECTED":"已驳回"}'},
            querySelectorAll() { return [button]; },
            addEventListener(_type, listener) { submit = listener; },
            replaceChildren(node) { replacement = node; },
        };
        const elements = {
            "admin-action-results": results,
            "admin-action-feedback": feedback,
            "admin-action-filter-submit": filterButton,
            "admin-action-reload": reload,
        };
        vm.runInNewContext(script, {
            document: {
                getElementById(id) { return elements[id]; },
                querySelector() { return {content: "test-csrf"}; },
                querySelectorAll() { return scenario.entity === "时段" ? [companion] : []; },
            },
            window: {location: {href: scenario.page}, setTimeout, clearTimeout},
            AbortController,
            DOMParser: class {
                parseFromString() { return {getElementById() { return {childNodes: ["最新安排"]}; }}; }
            },
            fetch(url, options) {
                requests.push(url);
                if (options.method === "POST") {
                    assert.equal(options.body, "{}");
                    assert.equal(options.headers["X-CSRF-Token"], "test-csrf");
                    return pendingWrite;
                }
                return Promise.resolve({ok: true, text: async () => "<html></html>"});
            },
        });

        const event = {
            target: {dataset: {actionId: "51"}, matches() { return true; }},
            preventDefault() {},
            submitter: {formAction: scenario.route},
        };
        assert.equal(button.disabled, false);
        const sent = submit(event);
        await submit(event);
        assert.deepEqual(requests, [scenario.route]);
        assert.equal(filterButton.disabled, true);
        assert.equal(companion.disabled, scenario.entity === "时段");

        finishWrite({ok: scenario.status === 200, status: scenario.status, json: async () => scenario.body});
        await sent;
        assert.deepEqual(requests, [scenario.route, scenario.page]);
        assert.equal(replacement, "最新安排");
        assert.equal(feedback.textContent, scenario.message);
        assert.equal(filterButton.disabled, false);
        assert.equal(companion.disabled, false);
        assert.equal(button.disabled, false);
    });
}
