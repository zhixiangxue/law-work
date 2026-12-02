"""case-analysis host tool: case directory in, case-graph.json out.

The market skill (law-skills/case-analysis) only produces the typed data
structure — the host owns persistence and rendering. This module wraps the
skill's reference host loop (its ``examples/host_example.py``) as a single
chak tool so the QA agent triggers a full case analysis in one call:

- ``analyze_case(case_dir, output_dir)`` runs a nested chak Conversation
  carrying the market ClaudeSkill plus the repo's read tools, all confined
  to the case directory;
- the typed CaseGraph is collected via chak structured output
  (``asend(..., returns=CaseGraph)``) and validated against the mirrored
  schema in agents/case_schema.py;
- the validated graph is written to ``case-graph.json``. No HTML artifact:
  the frontend CaseGraph.vue renders the JSON live when the lawyer opens
  the file.

The tool registers only when the skill is installed (market repo present,
.venv synced) — QA otherwise works without it.
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import date
from pathlib import Path

import chak
from chak.tools.native import NativeFunctionTool
from chak.tools.skills import ClaudeSkill, PyRunner

from skills_manager import scan_skills

from ..case_schema import CaseGraph
from .filesystem import FileSystem
from .pdf import Pdf
from .reader import Reader

logger = logging.getLogger(__name__)

SKILL_ID = "case-analysis"
GRAPH_FILENAME = "case-graph.json"

_SYSTEM_PROMPT = (
    "你是案件分析助手。激活 case-analysis skill，严格按 SKILL.md 的流程"
    "分析案卷目录（FileSystem 的 workdir）下的案卷：先列目录，再读取"
    "所有材料（PDF 用 pdf-* 工具，其余格式用 reader-read），调用确定性"
    "脚本计算时效与诉讼费，归纳争议焦点，最后给出结构化案件图谱与中文摘要。"
)


def _skill_venv_python(skill_dir: Path) -> Path:
    """The interpreter path for a skill's .venv (Windows vs Unix layout)."""
    if sys.platform == "win32":
        return skill_dir / ".venv" / "Scripts" / "python.exe"
    return skill_dir / ".venv" / "bin" / "python"


def build_case_analysis_tool(workdir: str | Path, model_uri: str,
                             api_key: str) -> NativeFunctionTool | None:
    """Return the chak tool for the case-analysis skill, or None when the
    skill is not installed (market repo missing or .venv not synced)."""
    workdir = Path(workdir).resolve()
    skill_info = next(
        (s for s in scan_skills() if s.id == SKILL_ID), None)
    if skill_info is None:
        logger.info("case-analysis skill not present in market — tool skipped")
        return None
    if not skill_info.installed:
        logger.info("case-analysis skill not installed — tool skipped")
        return None

    skill_dir = skill_info.dir
    venv_python = _skill_venv_python(skill_dir)
    if not venv_python.is_file():
        logger.info("case-analysis venv python missing — tool skipped")
        return None

    cases_root = workdir / "cases"

    def _resolve_under(root: Path, raw: str, what: str) -> Path:
        """Resolve a model-supplied path and confine it under `root`."""
        p = Path(raw).expanduser()
        if not p.is_absolute():
            p = workdir / p
        p = p.resolve()
        try:
            p.relative_to(root)
        except ValueError:
            raise ValueError(
                f"{what} 必须在 cases/ 目录下，收到：{raw}") from None
        return p

    async def analyze_case(case_dir: str, output_dir: str = "") -> str:
        """Analyze a case directory and write its case graph to case-graph.json.

        Runs the case-analysis workflow over the case folder (list, read all
        materials, compute limitation and court fees, extract the structured
        case graph) and persists the result as cases/<case>/analysis/case-graph.json.

        Args:
            case_dir: the case folder to analyze (absolute or repo-relative, must be under cases/)
            output_dir: where the graph lands; defaults to <case_dir>/analysis/
        """
        try:
            case_path = _resolve_under(cases_root, case_dir, "案卷目录")
            if not case_path.is_dir():
                raise ValueError(f"案卷目录不存在：{case_dir}")
            out_dir = (
                case_path / "analysis"
                if not output_dir
                else _resolve_under(cases_root, output_dir, "落盘目录")
            )

            logger.info("case analysis started: %s", case_path.name)
            skill = ClaudeSkill(
                str(skill_dir), runner=PyRunner(python=str(venv_python)))
            fs = FileSystem(case_path, base=case_path, mode="r")
            pdf = Pdf(case_path, base=case_path, mode="r")
            reader = Reader(
                case_path, base=case_path,
                vision=model_uri, vision_api_key=api_key,
            )
            conv = chak.Conversation(
                model_uri,
                api_key=api_key,
                system_prompt=_SYSTEM_PROMPT,
                tools=[skill, fs, pdf, reader],
            )
            conv.tool.loop.max(40)
            prompt = (
                f"请分析案卷目录（FileSystem 的 workdir）下的案卷：先列目录，"
                f"再读取所有材料，按 SKILL.md 流程分析并产出案件图谱。"
                f"今天按 {date.today().isoformat()} 计算时效。"
            )
            graph = await conv.asend(prompt, returns=CaseGraph, timeout=600)
            if graph is None:
                raise RuntimeError("结构化图谱提取失败（结构化输出为空）")

            # The host persists the graph the structured output just
            # validated — json is the only artifact, the frontend renders it.
            payload = graph.model_dump(by_alias=True, mode="json")
            out_dir.mkdir(parents=True, exist_ok=True)
            json_path = out_dir / GRAPH_FILENAME
            json_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            # Repo-relative path keeps the reply stable across devices.
            rel = json_path.relative_to(workdir).as_posix()
            logger.info("case analysis ok: %s", rel)
            stats = (
                f"当事人 {len(graph.parties)} · 诉请 {len(graph.claims)} · "
                f"事件 {len(graph.events)} · 证据 {len(graph.evidence)} · "
                f"焦点 {len(graph.issues)}"
            )
            return (
                f"案件图谱已生成：{rel}（{stats}）。\n"
                f"请向用户转述分析结论，并提示：点击文件树中的 "
                f"analysis/case-graph.json 即可查看交互式案情图谱。"
            )
        except Exception as exc:  # noqa: BLE001 — model relays and retries
            logger.warning("case analysis failed: %s", exc)
            return f"案件分析未完成：{exc}"

    return NativeFunctionTool(analyze_case)
