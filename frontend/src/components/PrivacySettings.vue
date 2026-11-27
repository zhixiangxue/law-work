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
      showToast((res && res.error) || "could not change telemetry setting");
      return;
    }
    showToast(v ? "Usage sharing on" : "Usage sharing off — nothing leaves this machine");
  } catch (e) {
    enabled.value = prev;
  } finally { saving.value = false; }
}

onMounted(load);
</script>

<template>
  <div id="doc-area">
    <div class="md-doc">
      <h1>Privacy</h1>
      <p class="path-line">
        What Law Work may send to help improve the product — and the
        one switch that stops it.
      </p>

      <div class="trow">
        <label class="tswitch">
          <input type="checkbox" :checked="enabled" :disabled="!loaded || saving"
                 @change="setEnabled($event.target.checked)" />
          <span class="tlabel">Share usage data</span>
        </label>
        <p class="tnote">
          We collect anonymous action events (which features you use), the app
          version, and a hashed device ID. We never collect document contents,
          case data, chat text, or API keys — turning this off stops all of
          it immediately.
        </p>
      </div>

      <p class="tlegal">
        The full details live in the
        <a>Privacy Policy</a>
        ("Product improvement data" section).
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
