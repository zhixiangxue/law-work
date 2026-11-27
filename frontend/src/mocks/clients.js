/* ================= Mock data: cases ================= */
export const CLIENTS = [
  { id: "sarah",  name: "Mitchell v. Sunrise Realty", type: "Contract", amount: "¥680,000", stage: "filed",   stageLbl: "Filed",        missing: 3, touched: "2h ago",  court: "Haidian District Court" },
  { id: "james",  name: "Chen v. Bright Futures Ltd.", type: "Labor",    amount: "¥1,150,000", stage: "retained", stageLbl: "Retained",  missing: 0, touched: "Yesterday", court: "Pudong New Area Court" },
  { id: "robert", name: "Alvarez v. Oak Ridge Property", type: "Property", amount: "¥412,000", stage: "hearing", stageLbl: "Hearing",  missing: 5, touched: "3d ago",  court: "Chaoyang District Court" },
  { id: "nina",   name: "Petrova v. Cascade Logistics", type: "Tort",     amount: "¥520,000", stage: "consultation", stageLbl: "Consultation", missing: 0, touched: "1w ago", court: "Xuhui District Court" },
];

export const CLOSED = [
  { id: "tom", name: "Becker v. Austin Builders", type: "Debt", amount: "¥495,000", stage: "closed", stageLbl: "Closed 06/30", missing: 0, touched: "Jun 30", court: "Shenzhen Intermediate Court" },
  { id: "lisa", name: "Wong v. Denver Leasing", type: "Contract", amount: "¥310,000", stage: "dismissed", stageLbl: "Dismissed 05/12", missing: 0, touched: "May 12", court: "Guangzhou Intermediate Court" },
];

/* Case types the New Case form offers — mirrors workrepo.CASE_TYPE_LABELS */
export const CASE_TYPES = ["Contract", "Labor", "Family", "Debt", "Tort",
                           "Property", "Corporate", "Criminal", "Other"];

/* Party kinds — the role each party plays is separate (client vs opposing) */
export const PARTY_KINDS = ["Individual", "Company"];
