<script setup>
/* Settings — Privacy. The always-visible off switch for product-improvement
   telemetry. Consent itself travels with sign-in (login-page agreement
   line); this pane only carries the toggle and the plain-language summary,
   worded to match the login-page consent line. */
import { ref, onMounted } from "vue";
import { showToast } from "../store.js";

const enabled = ref(true);
const loaded = ref(false);
const saving = ref(false);

async function load() {
  if (!window.pywebview?.api?.get_telemetry_config) return;
  try {
    const res = await window.pywebview.api.get_telemetry_config();
    if (res && !res.error) enabled.value = !!res.enabled;
  } catch (e) { /* pane keeps the optimistic default */ }
  loaded.value = true;
}

async function setEnabled(v) {
  if (saving.value || !window.pywebview?.api?.set_telemetry_enabled) return;
  saving.value = true;
  const prev = enabled.value;
  enabled.value = v;                       // optimistic — the switch must feel instant
  try {
    const res = await window.pywebview.api.set_telemetry_enabled(v);
    if (!res || res.error) {
      enabled.value = prev;
      showToast((res && res.error) || "无法更改隐私设置");
      return;
    }
    showToast(v ? "已开启使用数据共享" : "已关闭使用数据共享 — 本机数据不会外传");
  } catch (e) {
    enabled.value = prev;
  } finally { saving.value = false; }
}

onMounted(load);
</script>

<template>
  <div id="doc-area">
    <div class="md-doc">
      <h1>隐私</h1>
      <p class="path-line">
        Law Work 可能发送哪些数据以改进产品 — 以及关闭这一切的开关。
      </p>

      <div class="trow">
        <label class="tswitch">
          <input type="checkbox" :checked="enabled" :disabled="!loaded || saving"
                 @change="setEnabled($event.target.checked)" />
          <span class="tlabel">共享使用数据</span>
        </label>
        <p class="tnote">
          我们收集匿名的操作事件（您使用了哪些功能）、应用版本和设备 ID
          哈希。我们从不收集文档内容、案件数据、聊天文本或 API 密钥 —
          关闭此开关即可立即停止全部收集。
        </p>
      </div>

      <p class="tlegal">
        完整说明见
        <a>隐私政策</a>
        （“产品改进数据”一节）。
      </p>
    </div>
  </div>
</template>

<style scoped>
.path-line { margin: 14px 0 4px; font: 400 11px var(--mono); color: var(--text-4); }
.trow { margin-top: 18px; border: 1px solid var(--border); padding: 16px 18px; }
.tswitch { display: inline-flex; align-items: center; gap: 9px; cursor: pointer; }
.tswitch input { accent-color: var(--brand); width: 14px; height: 14px; cursor: pointer; }
.tswitch input:disabled { cursor: default; opacity: .5; }
.tlabel { font: 700 12px var(--mono); letter-spacing: 1px; color: var(--text); text-transform: uppercase; }
.tnote { margin: 10px 0 0; font: 400 11.5px/1.8 var(--mono); color: var(--text-3); }
.tlegal { margin-top: 14px; font: 400 11px/1.7 var(--mono); color: var(--text-4); }
/* Link-styled but inert — no external legal pages exist yet */
.tlegal a { color: var(--brand); text-decoration: underline; text-underline-offset: 2px; cursor: default; }
</style>
