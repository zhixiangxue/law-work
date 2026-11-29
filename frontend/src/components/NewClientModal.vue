<script setup>
import { ref, computed, watch, nextTick } from "vue";
import { store, closeNewClient, createClient } from "../store.js";
import { CASE_TYPES, PARTY_KINDS } from "../mocks/clients.js";
import { slugify, zhCaseType, zhPartyKind } from "../utils.js";

const name = ref("");
const type = ref("Contract");
const amount = ref("");
const court = ref("");
const clientName = ref("");
const clientKind = ref("Individual");
const opposingName = ref("");
const opposingKind = ref("Individual");
const ddOpen = ref(""); // which dropdown is open: "" | "type" | "clientkind" | "opposingkind"
const nameEl = ref(null);

// One modal, two jobs: create (blank form) or edit (pre-filled from the
// snapshot's form-shaped `edit` block). The mode is whoever opened us.
const editing = computed(() => store.editingClient);

const note = computed(() => editing.value
  ? `保存至 cases/${editing.value.id}/case.yaml · 文件夹名保持 ${editing.value.id}/ 不变 · 自动备份`
  : `创建 ~/LawWork/cases/${slugify(name.value.trim()) || "new-case"}/ · case.yaml + 5 个文件目录 · 自动备份`);

function resetForm() {
  const f = (editing.value && editing.value.edit) || null;
  name.value = f ? f.name : "";
  type.value = (f && f.type) || "Contract";
  amount.value = f ? f.amount : "";
  court.value = f ? f.court : "";
  clientName.value = (f && f.client && f.client.name) || "";
  clientKind.value = (f && f.client && f.client.kind) || "Individual";
  opposingName.value = (f && f.opposing && f.opposing.name) || "";
  opposingKind.value = (f && f.opposing && f.opposing.kind) || "Individual";
  ddOpen.value = "";
}

watch(() => store.modalOpen, async open => {
  if (open) { resetForm(); await nextTick(); nameEl.value && nameEl.value.focus(); }
});

// Any outside click closes the dropdowns; a click on the dim area closes the modal
function overlayClick(e) {
  ddOpen.value = "";
  if (e.target === e.currentTarget) closeNewClient();
}

function toggleDd(which) {
  ddOpen.value = ddOpen.value === which ? "" : which;
}

function pickType(t) {
  type.value = t;
  ddOpen.value = "";
}

function pickClientKind(k) {
  clientKind.value = k;
  ddOpen.value = "";
}

function pickOpposingKind(k) {
  opposingKind.value = k;
  ddOpen.value = "";
}

function submit() {
  createClient({ name: name.value, type: type.value, amount: amount.value,
                 court: court.value,
                 client: clientName.value.trim() ? { name: clientName.value, kind: clientKind.value } : null,
                 opposing: opposingName.value.trim() ? { name: opposingName.value, kind: opposingKind.value } : null });
}
</script>

<template>
  <div id="modal-overlay" v-show="store.modalOpen" @click="overlayClick">
    <div id="modal">
      <div class="m-head"><span>{{ editing ? "编辑案件" : "新建案件" }}</span><span class="x" @click="closeNewClient()">✕</span></div>
      <div class="add-form">
        <div class="full"><label>案件名称</label><input ref="nameEl" v-model="name" placeholder="张三 诉 海天置业有限公司"></div>
        <div><label>案件类型</label>
          <div class="dd">
            <button class="dd-btn" @click.stop="toggleDd('type')"><span>{{ zhCaseType(type) }}</span><span class="arr">▼</span></button>
            <div class="dd-menu" v-show="ddOpen === 'type'">
              <div v-for="t in CASE_TYPES" :key="t" class="dd-item" @click="pickType(t)">{{ zhCaseType(t) }}</div>
            </div>
          </div>
        </div>
        <div><label>标的额</label><input v-model="amount" placeholder="¥500,000"></div>
        <div class="full"><label>法院</label><input v-model="court" placeholder="北京市海淀区人民法院"></div>
        <div class="sec">当事人</div>
        <div class="row">
          <div class="grow"><label>姓名</label><input v-model="clientName" placeholder="张三"></div>
          <div class="fixed"><label>类型</label>
            <div class="dd">
              <button class="dd-btn" @click.stop="toggleDd('clientkind')"><span>{{ zhPartyKind(clientKind) }}</span><span class="arr">▼</span></button>
              <div class="dd-menu" v-show="ddOpen === 'clientkind'">
                <div v-for="k in PARTY_KINDS" :key="k" class="dd-item" @click="pickClientKind(k)">{{ zhPartyKind(k) }}</div>
              </div>
            </div>
          </div>
        </div>
        <!-- Opposing party is optional at intake — some cases start one-sided -->
        <div class="sec sep">对方当事人</div>
        <div class="row">
          <div class="grow"><label>姓名</label><input v-model="opposingName" placeholder="海天置业有限公司"></div>
          <div class="fixed"><label>类型</label>
            <div class="dd">
              <button class="dd-btn" @click.stop="toggleDd('opposingkind')"><span>{{ zhPartyKind(opposingKind) }}</span><span class="arr">▼</span></button>
              <div class="dd-menu" v-show="ddOpen === 'opposingkind'">
                <div v-for="k in PARTY_KINDS" :key="k" class="dd-item" @click="pickOpposingKind(k)">{{ zhPartyKind(k) }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div class="m-note">{{ note }}</div>
      <div class="m-foot">
        <button class="btn-sm" @click="closeNewClient()">取消</button>
        <button class="btn-sm primary" @click="submit()">{{ editing ? "保存修改" : "创建案件" }}</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
#modal-overlay {
  position: fixed; inset: 0; background: var(--scrim); z-index: 200;
  display: flex; align-items: center; justify-content: center;
}
#modal { width: 470px; background: var(--bg-panel); border: 1px solid var(--border-soft); }
#modal .m-head {
  padding: 12px 16px; border-bottom: 1px solid var(--border);
  font: 700 10px var(--mono); letter-spacing: 2px; text-transform: uppercase;
  display: flex; justify-content: space-between; align-items: center;
}
#modal .m-head .x { cursor: pointer; color: var(--text-4); font-size: 12px; }
#modal .m-head .x:hover { color: var(--red); }
/* Reuse add-form field styles, strip its box chrome inside the modal */
#modal .add-form { border: none; background: none; margin: 0; padding: 16px; }
/* Group headings and one-line name + kind rows */
#modal .add-form .sec {
  grid-column: 1 / -1;
  font: 700 9px var(--mono); letter-spacing: 2px; text-transform: uppercase;
  color: var(--text-4); margin-top: 4px;
}
#modal .add-form .sec.sep { border-top: 1px solid var(--border); padding-top: 12px; }
#modal .add-form .row { grid-column: 1 / -1; display: flex; gap: 8px; }
#modal .add-form .row .grow { flex: 1; min-width: 0; }
#modal .add-form .row .fixed { width: 130px; flex: none; }
#modal .m-note {
  padding: 10px 16px; border-top: 1px solid var(--border);
  font: 400 10px var(--mono); color: var(--text-4); line-height: 1.6;
}
#modal .m-foot {
  padding: 12px 16px; border-top: 1px solid var(--border);
  display: flex; gap: 8px; justify-content: flex-end;
}
</style>
