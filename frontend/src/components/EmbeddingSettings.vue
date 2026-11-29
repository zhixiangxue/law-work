<script setup>
/* Settings — Embedding. Key editing is inline: click Edit, paste the key,
   hit Save. Available models are shown as text — the Memory tab picks which
   model to use, this page just configures the provider. */
import { ref, onMounted } from "vue";
import { store, showToast,
         loadEmbeddingProviders,
         saveEmbeddingProvider } from "../store.js";

const EMBEDDERS = [
  { provider: "openai",  label: "OpenAI" },
  { provider: "bailian", label: "阿里云百炼" },
];

const embedProvs = () => store.memory.embedProviders || {};

const hasKey = (p) => {
  const ep = embedProvs()[p.provider];
  return ep ? ep.has_key : false;
};

const editing = ref("");
const editKey = ref("");
const editError = ref("");
const saving = ref(false);

function startEdit(e) {
  editing.value = e.provider;
  editKey.value = "";
  editError.value = "";
}

function cancelEdit() {
  editing.value = "";
  editKey.value = "";
  editError.value = "";
}

async function doSave(e) {
  if (!editKey.value.trim()) {
    editError.value = "请粘贴 API 密钥";
    return;
  }
  saving.value = true;
  editError.value = "";
  try {
    const res = await saveEmbeddingProvider(e.provider, editKey.value.trim());
    if (!res || res.error) {
      editError.value = (res && res.error) || "保存失败";
    } else {
      editing.value = "";
      showToast(`${e.label} 密钥已保存`);
      await loadEmbeddingProviders();
    }
  } finally { saving.value = false; }
}

onMounted(() => { loadEmbeddingProviders(); });
</script>

<template>
  <div id="doc-area">
    <div class="md-doc">
      <h1>向量化</h1>
      <p class="path-line">
        向量化把对话文本转换为可搜索的向量，由记忆模块选用其中一个提供商来完成这项工作。
      </p>

      <h2>提供商</h2>

      <div v-for="e in EMBEDDERS" :key="e.provider" class="prov"
           :class="{ editing: editing === e.provider }">
        <div class="prov-head">
          <span class="pname">{{ e.label }}</span>
          <span class="pstatus" :class="hasKey(e) ? 'ok' : 'err'">
            {{ hasKey(e) ? '已配置密钥' : '未配置密钥' }}
          </span>
          <span class="pactions">
            <button v-if="editing !== e.provider" class="btn-sm" @click="startEdit(e)">编辑</button>
            <template v-else>
              <button class="btn-sm primary" @click="doSave(e)" :disabled="saving">
                {{ saving ? "保存中…" : "保存" }}
              </button>
              <button class="btn-sm" @click="cancelEdit">取消</button>
            </template>
          </span>
        </div>
        <div class="prov-body">
          <!-- Key row -->
          <div class="pkey" v-if="editing !== e.provider">
            <template v-if="hasKey(e)">
              {{ (embedProvs()[e.provider] || {}).key_hint || "已配置密钥" }}
            </template>
            <template v-else>
              未配置 API 密钥 — 添加后即可使用该提供商。
            </template>
          </div>
          <div class="pkey edit-key" v-else>
            <input v-model="editKey" type="password" placeholder="sk-…" class="key-inp">
            <p v-if="editError" class="form-err">{{ editError }}</p>
          </div>
          <!-- Models list -->
          <div class="models-inline">
            <span v-for="m in (embedProvs()[e.provider] || {}).available_models || []" :key="m" class="mtag">{{ m }}</span>
          </div>
        </div>
      </div>

      <div v-if="!store.memory.embedActive" class="empty" style="margin-top: 16px">
        尚未选择向量化提供商。请到记忆选项卡中选择一个 — 一旦记忆已存储，
        该选择将被锁定，请谨慎选择。
      </div>
    </div>
  </div>
</template>

<style scoped>
.path-line { margin: 14px 0 4px; font: 400 11px var(--mono); color: var(--text-4); }
.path-line a { color: var(--brand); cursor: pointer; margin-left: 8px; }
.prov.editing { border-color: var(--brand); }
.pstatus.err { color: var(--amber); }
.edit-key { display: flex; flex-direction: column; gap: 6px; }
.edit-key .key-inp {
  padding: 5px 8px; background: var(--bg); border: 1px solid var(--border);
  color: var(--text); font: 400 11px var(--mono); outline: none; width: 100%;
  border-radius: 4px;
}
.edit-key .key-inp:focus { border-color: var(--brand); }
/* Models — inline tags, same look as LLM tab */
.models-inline { display: flex; flex-wrap: wrap; gap: 8px; padding: 10px 12px; }
.mtag {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 9px; border: 1px solid var(--border);
  font: 400 11px var(--mono); color: var(--text-2);
}
.form-err { margin: 0; font: 400 11px var(--mono); color: var(--red); }
.empty {
  border: 1px dashed var(--border-soft); padding: 16px;
  font: 400 11.5px/1.7 var(--mono); color: var(--text-4);
}
</style>
