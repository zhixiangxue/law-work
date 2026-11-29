/* ================= Mock data: cases =================
   Type/stage values stay English — they mirror the backend contract
   (workrepo.CASE_TYPE_LABELS / STAGES); the UI maps them to Chinese. */
export const CLIENTS = [
  { id: "sarah",  name: "米切尔 诉 旭日置业", type: "Contract", amount: "¥680,000", stage: "filed",   stageLbl: "已立案",  missing: 3, touched: "2 小时前",  court: "海淀区人民法院" },
  { id: "james",  name: "陈某 诉 光耀未来有限公司", type: "Labor",    amount: "¥1,150,000", stage: "retained", stageLbl: "已委托",  missing: 0, touched: "昨天", court: "浦东新区人民法院" },
  { id: "robert", name: "阿尔瓦雷斯 诉 橡树岭物业", type: "Property", amount: "¥412,000", stage: "hearing", stageLbl: "庭审中",  missing: 5, touched: "3 天前",  court: "朝阳区人民法院" },
  { id: "nina",   name: "彼得罗娃 诉 凯斯凯德物流", type: "Tort",     amount: "¥520,000", stage: "consultation", stageLbl: "咨询中", missing: 0, touched: "1 周前", court: "徐汇区人民法院" },
];

export const CLOSED = [
  { id: "tom", name: "贝克尔 诉 奥斯汀建筑", type: "Debt", amount: "¥495,000", stage: "closed", stageLbl: "已结案 06/30", missing: 0, touched: "6 月 30 日", court: "深圳市中级人民法院" },
  { id: "lisa", name: "王某 诉 丹佛租赁", type: "Contract", amount: "¥310,000", stage: "dismissed", stageLbl: "已驳回 05/12", missing: 0, touched: "5 月 12 日", court: "广州市中级人民法院" },
];

/* Case types the New Case form offers — mirrors workrepo.CASE_TYPE_LABELS */
export const CASE_TYPES = ["Contract", "Labor", "Family", "Debt", "Tort",
                           "Property", "Corporate", "Criminal", "Other"];

/* Party kinds — the role each party plays is separate (client vs opposing) */
export const PARTY_KINDS = ["Individual", "Company"];
