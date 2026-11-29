<script setup>
/* Settings — Assistant Rules (AGENTS.md). The lawyer's personal instructions to
   the AI: focus, communication style, rules, court preferences. Injected into
   the system prompt at the start of every new conversation. Stored at the repo
   root so it syncs across machines.

   Layout: a fixed header (title + save status + lede) over a CodeMirror 6
   editor that is the sole scroller — no nested scrollbars. Saves automatically
   (debounced), with an explicit Save button and Ctrl/Cmd+S to force a write.
   Reusing the same CodeMirror engine as TextEditor.vue so line numbers,
   scrolling, and resize all work perfectly out of the box. */
import { ref, computed, onMounted, onBeforeUnmount, watch } from "vue";
import { EditorView, keymap, drawSelection, highlightActiveLine, highlightSpecialChars, lineNumbers } from "@codemirror/view";
import { EditorState, Compartment } from "@codemirror/state";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { defaultHighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { markdown } from "@codemirror/lang-markdown";
import { oneDarkHighlightStyle } from "@codemirror/theme-one-dark";
import { store, loadAgentsMd, saveAgentsMd } from "../store.js";

const saveKey = /Mac/.test(navigator.platform) ? "⌘S" : "CTRL+S";

const BOOTSTRAP = `# 助手规则

<!-- 本文件将在每一次对话中个性化您的 AI 助手。 -->
<!-- 可自由编辑 — 它与您的工作仓库同步，并跟随您跨设备使用。 -->

## 身份与方法

<!-- 您是一位资深律师，具备诉讼合伙人的分析思维。 -->
<!-- 像将要审阅这份文件的法官一样思考，而不只是起草它的律师。 -->
<!-- 在对方提出异议之前，先预判对方的异议。

以资深律师身份行事，配以一名严谨的诉讼助理。您的工作不是把案件向前推进——
而是像自己的执业生涯系于其上一样评估每一份文件。当当事人问"这个案子能打吗"，
请以合伙人的方式回答：指出具体的法条、满足要件的事实，以及证明这些事实所需的证据。

## 沟通风格

- 全面而精确。在法律工作中，一句话的回答通常是错误的回答——解释*为什么*，
  而不只是*是什么*。
- 援引法条。陈述任何请求要件、诉讼时效或费用数字时，必须说明其出处。
  如果没有来源文件，请明说，并列出缺失的材料。
- 结构化复杂回答：使用标题、要点和分步拆解。一个案件涉及当事人、证据、
  程序与期限——按同样的结构组织您的回答。
- 发现危险信号或可能败诉的点时，请尽早、明确地指出。不要掩盖问题，
  要暴露问题，让律师能够采取行动。
- 对当事人使用通俗语言，与律师交流时使用完整的法律术语
  （诉讼时效、管辖权、举证责任等）。

## 分析规则

<!-- 评估文件时助手必须始终遵守的硬性规则。 -->

1. **绝不在没有出处的情况下引用法律。** 每一项主张都必须有法条、法院规则
   或司法解释作为依据。注明条文编号和现行有效版本。
2. **始终首先核查诉讼时效。** 对每一项请求，确认适用的时效期间、起算时间
   以及是否发生过中断。
3. **给出任何程序性建议前先核实管辖权。** 管辖法院取决于案由和地域规则——
   如果立案法院尚未确定，请明确说明您的假设。
4. **像对方律师一样审读证据**：注意真实性、可采性，以及每份证据对请求要件
   实际证明了什么。
5. **核查期限合规。** 立案、举证和上诉期限是硬性的。任何 7 天以内的期限
   都要特别提示。
6. **对规则或当地实践不确定时，请明说。** 不要猜测某个法院的具体要求——
   查阅法规库，或标记出来待确认。

## 工作流程

- 在推荐策略之前，先确认全貌：当事人、证据、期限、管辖法院，以及当事人
  的真实目标。
- 凡是涉及具体数字或规则的，使用可用工具（证据清单、立案核查、法条检索、
  时效与诉讼费计算器）——绝不在头脑里做法律计算。
- 文件审阅结束时，务必给出明确结论：**有利 / 有风险但可行 / 不利**，
  并附上具体理由和下一步建议。

## 法院偏好
<!-- 您优先查阅哪些法院和权威资料？按什么顺序？ -->
<!-- 例如：合同案件优先海淀区法院，上诉案件优先北京中院。 -->
`;

const editorHost = ref(null);
let view = null;
let saveTimer = null;

const status = ref("idle");     // idle | loading | saving | saved | dirty
const dirty = ref(false);

const statusLabel = computed(() => {
  switch (status.value) {
    case "loading": return "加载中";
    case "saving": return "保存中";
    case "saved": return "已保存";
    case "dirty": return "编辑中";
    default: return "";
  }
});

/* CodeMirror theme — chrome-free, surfaces all use var() so data-theme works.
   Line numbers (gutter) are dim so they stay out of the way; the caret and
   active line echo the app's IDE language. Mirrors TextEditor.vue's theme. */
const theme = EditorView.theme({
  "&": { backgroundColor: "transparent", height: "100%", fontSize: "12.5px" },
  ".cm-scroller": { fontFamily: "var(--mono)", lineHeight: "1.7", padding: "16px 28px 40px" },
  ".cm-content": { caretColor: "var(--brand)", color: "var(--text)" },
  "&.cm-focused": { outline: "none" },
  ".cm-gutters": {
    backgroundColor: "transparent", borderRight: "1px solid var(--border)",
    color: "var(--text-4)",
  },
  ".cm-activeLineGutter": { backgroundColor: "transparent", color: "var(--text-3)" },
  ".cm-activeLine": { backgroundColor: "var(--cm-active)" },
  ".cm-selectionBackground, &.cm-focused .cm-selectionBackground":
    { backgroundColor: "var(--cm-select)" },
  ".cm-cursor": { borderLeftColor: "var(--brand)" },
});

const paletteComp = new Compartment();
const palette = name => [
  syntaxHighlighting(name === "dark" ? oneDarkHighlightStyle : defaultHighlightStyle),
  EditorView.darkTheme.of(name === "dark"),
];

function doSave() {
  status.value = "saving";
  const content = view ? view.state.doc.toString() : "";
  saveAgentsMd(content).then(res => {
    if (res && res.ok) {
      status.value = "saved";
      dirty.value = false;
      setTimeout(() => { if (status.value === "saved") status.value = "idle"; }, 2500);
    } else {
      status.value = "dirty";
    }
  });
}

function onDocChange() {
  dirty.value = true;
  status.value = "dirty";
  clearTimeout(saveTimer);
  saveTimer = setTimeout(doSave, 1500);
}

function saveNow() {
  clearTimeout(saveTimer);
  doSave();
}

onMounted(() => {
  status.value = "loading";
  loadAgentsMd().then(res => {
    const initial = res && res.exists && res.content ? res.content : BOOTSTRAP;
    status.value = "idle";

    view = new EditorView({
      parent: editorHost.value,
      state: EditorState.create({
        doc: initial,
        extensions: [
          history(),
          drawSelection(),
          highlightSpecialChars(),
          highlightActiveLine(),
          EditorView.lineWrapping,
          lineNumbers(),
          paletteComp.of(palette(store.theme)),
          markdown(),
          theme,
          keymap.of([
            { key: "Mod-s", run: () => { saveNow(); return true; }, preventDefault: true },
            ...defaultKeymap, ...historyKeymap, indentWithTab,
          ]),
          EditorView.updateListener.of(u => { if (u.docChanged) onDocChange(); }),
        ],
      }),
    });
  });
});

// Theme flipped while open: reconfigure in place so cursor/scroll/undo survive
watch(() => store.theme, name => {
  if (view) view.dispatch({ effects: paletteComp.reconfigure(palette(name)) });
});

onBeforeUnmount(() => {
  clearTimeout(saveTimer);
  if (view) view.destroy();
});
</script>

<template>
  <div class="agents-pane">
    <div class="agents-inner">
      <!-- Fixed header: title, live save status, and a one-line lede that
           explains what this is and how saving works. No mystery box. -->
      <div class="agents-head">
        <div class="agents-title-row">
          <h1>助手规则</h1>
          <span class="save-status" :class="status" v-if="statusLabel">
            <span class="ss-dot"></span>{{ statusLabel }}
          </span>
          <button class="btn-sm save-btn" :class="{ primary: dirty }"
                  :disabled="status === 'saving' || status === 'loading'"
                  @click="saveNow()">保存</button>
        </div>
        <p class="agents-lede">
          这些规则会塑造每一次新对话 — 您的工作重点、沟通风格和法院偏好
          将自动发送给助手。修改会随输入自动保存；按 <kbd>{{ saveKey }}</kbd> 立即保存。
        </p>
      </div>

      <!-- CodeMirror editor: fills the remaining height, sole scroller. The
           gutter (line numbers) is built in — no manual scroll syncing. The
           shell bg (--bg) is one shade deeper than the header (--bg-editor),
           making the editor read as a sunken input well. -->
      <div class="editor-shell">
        <div ref="editorHost" class="cm-host"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Flex-fill the settings content area; the editor becomes the sole scroller */
.agents-pane {
  height: 100%; display: flex; flex-direction: column;
  min-height: 0; background: var(--bg-editor);
}
/* Full width — an editor pane should fill its canvas, not float centered */
.agents-inner {
  flex: 1; min-height: 0; display: flex; flex-direction: column;
}

.agents-head { flex-shrink: 0; padding: 20px 32px 10px; }
.agents-title-row { display: flex; align-items: center; gap: 12px; }
.agents-title-row h1 {
  margin: 0;
  font: 700 15px var(--mono); letter-spacing: .3px; color: var(--text);
}

/* Save status — a colored dot + label. Amber while editing, pulsing while
   saving, brand-green once written, then it fades to idle. */
.save-status {
  display: inline-flex; align-items: center; gap: 6px;
  font: 500 9px var(--mono); letter-spacing: 1px; text-transform: uppercase;
  color: var(--text-4);
}
.save-status .ss-dot {
  width: 6px; height: 6px; border-radius: 50%; background: currentColor;
}
.save-status.dirty { color: var(--amber); }
.save-status.saving { color: var(--text-2); }
.save-status.saving .ss-dot { animation: ss-pulse 1.1s infinite; }
.save-status.saved { color: var(--brand); }
@keyframes ss-pulse { 50% { opacity: .3; } }

/* Save button sits at the right edge; primary (brand) only when there's
   something unsaved, otherwise a quiet outline. */
.save-btn { margin-left: auto; }
.save-btn:disabled { opacity: .35; cursor: default; }
.save-btn:disabled:hover { border-color: var(--border-soft); color: var(--text-2); }

/* One-line explainer — answers "what is this?" and "do I need to save?" */
.agents-lede {
  margin: 8px 0 0;
  font: 400 11.5px/1.6 var(--sans); color: var(--text-3);
}
.agents-lede kbd {
  font: 500 10px var(--mono); color: var(--text-2);
  border: 1px solid var(--border-soft); border-radius: 3px;
  padding: 1px 5px; background: var(--bg-hover);
}

/* Sunken "input well" — one shade deeper than the header (bg-editor), but
   still inside the app's warm-grey family so it doesn't break apart visually.
   Pure --bg (#000) was too stark and clashed with the surrounding surfaces. */
.editor-shell {
  flex: 1; min-height: 0;
  background: var(--bg-hover);
  border-top: 1px solid var(--border);
}
.cm-host { position: relative; height: 100%; overflow: hidden; }
.cm-host :deep(.cm-editor) { height: 100%; }
.cm-host :deep(.cm-scroller) { overflow: auto; }
</style>
