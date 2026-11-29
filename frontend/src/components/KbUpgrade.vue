<script setup>
/* Free-plan upgrade board — shown by every knowledge-base pane (units,
   graph) when the session has no KB plan. Guidance only: the Plan tab
   owns every redemption/billing control, so this card never duplicates
   that UI, it just opens it. */
import { openPlan } from "../store.js";
</script>

<template>
  <div class="upgrade">
    <div class="up-card">
      <div class="up-t">个人知识库为专业版功能</div>
      <div class="up-m">
        免费版下您的法规库仅保存在本地 — 文档不会发送到数据库，
        助手也无法基于它们作答。设置中挂载的共享知识库仍可正常使用。
      </div>
      <div class="up-perks">
        <div>· 文档建立文档索引</div>
        <div>· 基于您的法规库构建知识图谱</div>
        <div>· 助手基于您自己的法规作答</div>
      </div>
      <button class="btn-sm primary up-btn" @click="openPlan()">升级</button>
    </div>
  </div>
</template>

<style scoped>
/* The whole pane is one quiet card, vertically centred so nothing
   competes with it */
.upgrade { flex: 1; min-height: 0; overflow-y: auto; display: flex;
           align-items: center; justify-content: center; padding: 24px 20px; }
.up-card { width: 100%; max-width: 520px; background: var(--bg-panel);
           border: 1px solid var(--border); padding: 26px 30px; }
.up-t { font-size: 14.5px; font-weight: 600; margin-bottom: 10px; }
.up-m { color: var(--text-4); font-size: 12px; line-height: 1.65; }
.up-perks { margin: 16px 0 20px; display: flex; flex-direction: column; gap: 6px;
            color: var(--text-2); font-size: 12px; }
.up-btn { align-self: flex-start; }
</style>
