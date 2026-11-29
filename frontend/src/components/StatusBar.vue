<script setup>
import { computed } from "vue";
import { store, syncNow, modelLabel, openIndexing, isKbPlan } from "../store.js";

/* Organizer label — only visible when running or recently done */
function organizerLabel() {
  const o = store.organizer;
  if (!o.running && !o.done) return null;
  if (o.running) return `整理器 · 正在整理 ${o.done}/${o.total} 个文件…`;
  if (o.done) return `整理器 · 完成 — ${o.total} 个文件`;
  return null;
}

/* Clerk label — only visible when actually processing (skip scanning so the
   bar stays quiet during the settle window and only pulses when work starts). */
function clerkLabel() {
  const c = store.clerk;
  if (c.state === "idle" || c.state === "scanning") return null;
  const client = c.client ? ` · ${c.client}` : "";
  if (c.state === "processing") return `档案员${client} · ${c.phase || "处理中"}…`;
  if (c.state === "done") return `档案员${client} · 已是最新`;
  if (c.state === "error") return `档案员${client} · 失败`;
  return null;
}

/* Knowledge chip — present only on plans with KB rights (Free has no
   indexing pipeline to report on), three honest faces:
   working → PROCESSING n (amber pulse) · problems → n FAILED (red, calm)
   · quiet  → KNOWLEDGE · n (the library size, nothing more).
   Every number here is an INDEXING number, so the click lands on the
   Indexing Status tab; the data dashboard keeps its own activity-bar door. */
const kbOn = computed(() => isKbPlan());
const knowledge = computed(() => {
  const k = store.knowledge;
  if (k.processing > 0)
    return { cls: "busy", label: `索引中 ${k.processing}` };
  if (k.failed > 0)
    return { cls: "failed", label: `${k.failed} 失败` };
  return { cls: "ok", label: `知识库 · ${k.total}` };
});
</script>

<template>
  <div id="statusbar">
    <span class="ctx">{{ store.sbCtx }}</span>
    <span class="warn">{{ store.sbWarn }}</span>
    <!-- Agent activity: organizer (green) and clerk (amber) share one slot -->
    <span v-if="organizerLabel()" class="agent-status organizer"
          :class="{ running: store.organizer.running }">{{ organizerLabel() }}</span>
    <span v-else-if="clerkLabel()" class="agent-status clerk"
          :class="{ running: store.clerk.state === 'scanning' || store.clerk.state === 'processing',
                    done: store.clerk.state === 'done',
                    err: store.clerk.state === 'error' }">{{ clerkLabel() }}</span>
    <span class="right">
      <!-- Two honest states, no ambiguity: demo book (browser dev) vs a
           workspace that failed to load. The error outlives the toast. -->
      <span v-if="store.demo" class="demo-flag"
            data-tip="浏览器演示模式 — 所有内容均为演示数据">◆ 演示数据</span>
      <span v-else-if="!store.repo && store.bootError" class="demo-flag"
            :data-tip="'工作空间加载失败：' + store.bootError"
        >◆ 工作空间离线 · {{ store.bootError }}</span>
      <span>{{ store.sbRight }}</span>
      <span id="sb-sync" :class="store.sync.cls" @click="syncNow()"
            data-tip="自动备份 — 点击立即同步">{{ store.sync.label }}</span>
      <!-- Knowledge Base chip: the numbers are indexing numbers, so the
           click lands on the Indexing Status tab. Working pulses, problems
           show a count, and everything healthy is just a library size. -->
      <span v-if="kbOn" id="sb-knowledge" :class="knowledge.cls" @click="openIndexing()"
            :data-tip="knowledge.cls === 'failed'
              ? '部分文档需要处理 — 点击打开索引状态'
              : knowledge.cls === 'busy'
              ? '文档正在索引中 — 点击打开索引状态'
              : '索引流程 — 点击打开索引状态'">
        <span class="kb-dot"></span>{{ knowledge.label }}
      </span>
      <!-- Nothing in settings.yaml means nothing to talk to — say so here too -->
      <span>{{ (modelLabel(store.currentModel) || "未配置模型").toUpperCase() }}</span>
    </span>
  </div>
</template>

<style scoped>
#statusbar {
  height: 26px; background: var(--bg);
  border-top: 1px solid var(--border);
  display: flex; align-items: center;
  padding: 0 14px; gap: 18px;
  font: 500 10px var(--mono); letter-spacing: 1px; text-transform: uppercase;
  color: var(--text-3); flex-shrink: 0; user-select: none;
  /* One line, always — long contexts truncate, they never wrap the bar */
  white-space: nowrap; overflow: hidden;
}
/* Status text uses the softened --sb-* hues from global.css — full-strength
   brand/amber read as noise here; the tokens keep the hue, drop the shout.
   (color-mix() is off the table: WKWebView silently drops it.) */
#statusbar .ctx { color: var(--sb-brand); min-width: 0; overflow: hidden; text-overflow: ellipsis; }
/* Warnings give way first (shrink harder) — the client context is the anchor */
#statusbar .warn { color: var(--sb-amber); min-width: 0; overflow: hidden; text-overflow: ellipsis; flex-shrink: 4; }
#statusbar .right { margin-left: auto; display: flex; gap: 18px; flex-shrink: 0; }
/* Sync indicator — git under the hood, Dropbox language on the surface */
#sb-sync { cursor: pointer; }
#sb-sync.ok { color: var(--sb-brand); }
#sb-sync.busy { color: var(--sb-amber); animation: pulse 1.1s infinite; }
/* Offline: commits are safe locally, push owed — amber but calm (no pulse) */
#sb-sync.off { color: var(--sb-amber); }
/* Knowledge Base door — quiet green when healthy, amber pulse while work
   is in flight, solid red when something needs attention */
#sb-knowledge { cursor: pointer; display: inline-flex; align-items: center; gap: 5px; }
/* A real circle, not the "●" glyph — the glyph renders heavy and uneven in
   the mono face. (Whitelisted in global.css's square-corner reset.) */
.kb-dot { width: 5px; height: 5px; border-radius: 50%; background: currentColor; flex: none; }
#sb-knowledge.ok { color: var(--sb-brand); }
#sb-knowledge.busy { color: var(--sb-amber); animation: pulse 1.1s infinite; }
#sb-knowledge.failed { color: var(--red); }
.demo-flag {
  color: var(--sb-amber);
  /* Boot errors can be long — keep the bar intact */
  max-width: 420px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
/* ── Agent status (organizer / clerk) ── */
.agent-status {
  display: inline-flex; align-items: center; gap: 5px;
  min-width: 0; overflow: hidden; text-overflow: ellipsis;
}
.agent-status.organizer { color: var(--sb-brand); }
.agent-status.clerk { color: var(--sb-amber); }
.agent-status.running { animation: pulse 1.1s infinite; }
.agent-status.done { color: var(--sb-brand); }
.agent-status.err { color: var(--red); }
</style>
