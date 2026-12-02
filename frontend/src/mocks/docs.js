/* ================= Viewer documents (static mock content) =================
   Injected via v-html; inline onclick handlers resolve to window globals
   registered in bridge.js (same contract as the pre-Vue single-file page). */

export const DOCS = {
  clientmeta: {
    label: "case.yaml", badge: "md", crumb: ["mitchell-v-sunrise", "case.yaml"],
    html: `<div class="md-doc">
      <p class="dim" style="font:400 11px var(--mono)"># 由 Law Work 自动管理 — 请勿手动编辑。</p>
      <h1>case.yaml</h1>
      <pre style="font:400 12px var(--mono); line-height:1.6">schema: 1
name: Mitchell v. Sunrise Realty
type: Contract
stage: filed
amount: 680000
court: Haidian District Court
parties:
  - name: Sarah Mitchell
    kind: Individual
    role: client
  - name: Sunrise Realty Co., Ltd.
    kind: Company
    role: opposing
created: 2026-07-15</pre>
      <div class="ai-note"><span class="who">系统</span> · 来自新建案件表单的结构化事实。自由文本笔记在 <b>ai/profile.ai</b>。</div>
    </div>`,
  },
  profile: {
    label: "profile.ai", badge: "ai", crumb: ["mitchell-v-sunrise", "ai", "profile.ai"],
    html: `<div class="md-doc">
      <h1>Mitchell v. Sunrise Realty</h1>
      <p class="dim" style="font:400 11px var(--mono)">生成于 2026-07-28 14:32 · 版本 aa70555 · 由档案助手维护</p>
      <h2>案件</h2>
      <div class="kv">
        <div class="k">类型</div><div class="v">合同纠纷 · 海淀区人民法院</div>
        <div class="k">诉讼请求</div><div class="v">¥680,000 · 违反购房合同</div>
        <div class="k">阶段</div><div class="v">已立案 — 等待被告答辩（截止 08/12）</div>
      </div>
      <h2>当事人</h2>
      <div class="kv">
        <div class="k">委托人</div><div class="v">Sarah Mitchell · 个人</div>
        <div class="k">对方当事人</div><div class="v">Sunrise Realty Co., Ltd. · 公司</div>
      </div>
      <h2>在案文件</h2>
      <pre style="font:400 11px var(--mono); line-height:1.6">证据材料/   contract-2025-11.pdf, transfer-receipt-2026-06.pdf
财产线索/     property-deed.pdf
法律文书/ complaint-draft.pdf</pre>
      <h2>待办事项</h2>
      <div class="checklist">
        <div class="check"><span class="box"></span> 定金的公证副本 <span class="tag-req need">需补充</span></div>
        <div class="check"><span class="box"></span> 证人证言 — 已签署 <span class="tag-req need">需补充</span></div>
        <div class="check"><span class="box"></span> 旭日置业的工商登记记录 <span class="tag-req wait">已索取 07/22</span></div>
      </div>
      <h2>背景</h2>
      <p>07/15 — 委托人希望尽快推进；合同之诉的诉讼时效（3 年）至 2028-11 届满，因此并不急迫。关键风险：定金收据是截图 — 需要银行原始记录才能质证。</p>
    </div>`,
  },
  receipt: {
    label: "transfer-receipt-2026-06.pdf", badge: "pdf", crumb: ["mitchell-v-sunrise", "证据材料", "transfer-receipt-2026-06.pdf"],
    html: `<div class="pdf-wrap">
      <div class="pdf-chrome"><span>PDF · 第 1 / 1 页 · 100%</span><span>已提取 ✓ · 转账 ¥680,000.00</span></div>
      <div class="pdf-page">
        <div class="ph-head"><b>银行转账回单</b><span>电子凭证</span></div>
        <table>
          <tr><th>付款人</th><th>日期</th><th>凭证号</th></tr>
          <tr><td>MITCHELL, SARAH</td><td>2026/06/14</td><td>20260614-008732</td></tr>
        </table>
        <table>
          <tr><th>项目</th><th>账户</th><th>金额</th></tr>
          <tr><td>收款人</td><td>SUNRISE REALTY CO., LTD. · 6222 0210 **** 4409</td><td>—</td></tr>
          <tr><td>用途</td><td>定金 — 滨江花园 1203 室</td><td>—</td></tr>
          <tr class="sum"><td>转账金额</td><td></td><td>¥680,000.00</td></tr>
        </table>
        <div class="fine">本文档仅为 UI 演示生成的模拟文件，并非真实银行回单。</div>
      </div>
    </div>`,
  },
  missing: {
    label: "missing-docs.ai", badge: "ai", crumb: ["mitchell-v-sunrise", "ai", "missing-docs.ai"],
    html: `<div class="md-doc">
      <h1>缺失文档 <span class="stage docs">3 项待办</span></h1>
      <p class="dim" style="font:400 11px var(--mono)">由 AI 生成 · 7 月 28 日 10:42 · 对比文件夹内容与合同纠纷证据清单</p>
      <h2>证据 — 定金</h2>
      <div class="checklist">
        <div class="check done"><span class="box">✓</span> 购房合同（已签署，2025-11）</div>
        <div class="check"><span class="box"></span> 定金的公证副本 <span class="tag-req need">需补充</span></div>
        <div class="check"><span class="box"></span> 用于质证的银行原始记录 <span class="tag-req need">需补充</span></div>
      </div>
      <h2>当事人与主体资格</h2>
      <div class="checklist">
        <div class="check done"><span class="box">✓</span> 委托人身份证件（Sarah Mitchell）</div>
        <div class="check"><span class="box"></span> 旭日置业的工商登记记录 <span class="tag-req wait">已索取 07/22</span></div>
      </div>
      <h2>证人</h2>
      <div class="checklist">
        <div class="check done"><span class="box">✓</span> 联系方式清单（2 名证人）</div>
        <div class="check"><span class="box"></span> 证人证言 — 已签署 <span class="tag-req need">需补充</span></div>
      </div>
      <div class="ai-note"><span class="who">AI</span> · 索要 3 项缺失材料的邮件草稿已就绪 → <b>ai/request-email-draft.ai</b></div>
    </div>`,
  },
  review: {
    label: "evidence-review.ai", badge: "ai", crumb: ["mitchell-v-sunrise", "ai", "evidence-review.ai"],
    html: `<div class="md-doc">
      <h1>证据审查 <span class="stage active">草稿</span></h1>
      <p class="dim" style="font:400 11px var(--mono)">由 AI 生成 · 7 月 28 日 10:47 · 来源：证据材料/ 和 财产线索/ 中的 4 份文件</p>
      <h2>诉请构成要件</h2>
      <table class="mtable">
        <tr><th>要件</th><th>证据</th><th>依据</th><th>证明力</th></tr>
        <tr><td>合同有效</td><td>contract-2025-11.pdf</td><td>双方已签署 ✓</td><td>强</td></tr>
        <tr><td>已付款</td><td>transfer-receipt-2026-06.pdf</td><td>06/14 支付 ¥680,000 ✓ 与合同一致</td><td>强</td></tr>
        <tr><td>违约</td><td>催告函 + 回复</td><td>交房期限 03/31 已过，无回应</td><td>良好</td></tr>
      </table>
      <h2>立案准备</h2>
      <table class="mtable">
        <tr><th>项目</th><th>状态</th><th>核查</th></tr>
        <tr><td>诉讼时效（3 年）</td><td>至 2028-11 届满</td><td><span class="ok">OK</span></td></tr>
        <tr><td>管辖</td><td>海淀区人民法院 · 合同履行地</td><td><span class="ok">OK</span></td></tr>
        <tr><td>诉讼费估算</td><td>按 ¥680,000 计为 ¥10,600</td><td><span class="ok">OK — 已通知委托人</span></td></tr>
      </table>
      <h2>风险提示</h2>
      <table class="mtable">
        <tr><td><span class="bad">▲</span> 定金收据为截图</td><td colspan="3">需要银行原始记录 — 庭审质证存在风险</td></tr>
        <tr><td><span class="bad">▲</span> 证人证言未签署</td><td colspan="3">可采性风险 — 开庭前请补充签名</td></tr>
      </table>
      <div class="ai-note"><span class="who">AI</span> · 已与 <b>guides/court-rules/limitation-periods.pdf</b> 交叉核对：确认合同之诉的诉讼时效为 3 年。</div>
    </div>`,
  },
  guide: {
    label: "limitation-periods.pdf", badge: "pdf", crumb: ["guides", "court-rules", "limitation-periods.pdf"],
    html: `<div class="pdf-wrap">
      <div class="pdf-chrome"><span>PDF · 第 3 / 24 页 · 100%</span><span>已索引 ✓ · AI 可检索</span></div>
      <div class="pdf-page">
        <div class="ph-head"><b>诉讼时效 — 民事案件</b><span>自 2026 年 1 月施行</span></div>
        <table>
          <tr><th>案件类型</th><th>期间</th><th>起算</th><th>备注</th></tr>
          <tr><td>合同违约</td><td>3 年</td><td>违约或到期之日</td><td>最常见</td></tr>
          <tr><td>财产损害</td><td>2 年</td><td>知道损害之日</td><td>—</td></tr>
          <tr><td>人身伤害</td><td>1 年</td><td>受伤或发现之日</td><td>例外：持续损害</td></tr>
        </table>
        <table>
          <tr><th>时效中断事由</th><th></th></tr>
          <tr><td>起诉 / 送达</td><td>期间重新起算</td></tr>
          <tr><td>书面承认债务</td><td>期间重新起算</td></tr>
        </table>
        <div class="fine">本文档仅为 UI 演示内容，不构成实际法律意见。</div>
      </div>
    </div>`,
  },
  // case-analysis skill 产出（cases/<slug>/analysis/case-graph.json）。
  // 演示数据：与 demo 案件 case.yaml 一致，渲染在 CaseGraph 关系图视图。
  casegraph: {
    label: "case-graph.json", badge: "json",
    crumb: ["mitchell-v-sunrise", "analysis", "case-graph.json"],
    pane: "casegraph",
    graph: {
      schema: 1,
      case: "Mitchell 诉 Sunrise Realty 购房合同纠纷",
      parties: [
        { id: "P1", name: "Sarah Mitchell", role: "plaintiff", kind: "individual" },
        { id: "P2", name: "Sunrise Realty Co.", role: "defendant", kind: "company" },
      ],
      claims: [
        { id: "C1", type: "payment", description: "返还购房款", amount: 680000, legal_basis: "《民法典》第 577 条", party: "P1", against: "P2" },
        { id: "C2", type: "payment", description: "支付违约金", amount: 50000, legal_basis: "《民法典》第 585 条", party: "P1", against: "P2" },
      ],
      relations: [
        { id: "R1", from: "P1", to: "P2", type: "contract", description: "2025-11 签订购房合同", start: "2025-11-20", end: null },
      ],
      events: [
        { id: "E1", date: "2025-11-20", title: "签订购房合同", parties: ["P1", "P2"] },
        { id: "E2", date: "2026-06-14", title: "支付购房款 68 万", parties: ["P1"] },
        { id: "E3", date: "2026-07-15", title: "发函催告交房", parties: ["P1"] },
      ],
      evidence: [
        { id: "V1", name: "contract-2025-11.pdf", form: "document", proves: ["C1"] },
        { id: "V2", name: "transfer-receipt-2026-06.pdf", form: "document", proves: ["C1"] },
        { id: "V3", name: "demand-letter-0714.png", form: "document", proves: ["C2"] },
      ],
      issues: [
        { id: "I1", title: "逾期交房是否构成根本违约", claims: ["C2"], summary: "原告主张解除合同返还房款，被告认为逾期属工期顺延" },
      ],
      limitation: [
        { claim: "C1", period_years: 3, basis: "《民法典》第 188 条", start: "2026-07-01", expiry: "2029-07-01", interruptions: [], verdict: "in-time" },
        { claim: "C2", period_years: 3, basis: "《民法典》第 188 条", start: "2026-07-01", expiry: "2029-07-01", interruptions: [], verdict: "in-time" },
      ],
      fees: [
        { claim: "C1", case_type: "property", amount: 680000, fee: 10600, halved: false, breakdown: "1% × 680000 + 3800" },
        { claim: "C2", case_type: "property", amount: 50000, fee: 1050, halved: false, breakdown: "2.5% × 50000 − 200" },
      ],
    },
  },
};
