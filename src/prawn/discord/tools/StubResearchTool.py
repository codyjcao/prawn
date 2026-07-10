#!/usr/bin/env python
# -*- coding: utf-8 -*-

from typing import Any

from prawn.primitives import LanguageModel

class StubResearchTool(LanguageModel.Tool):
    # Placeholder tool scoped only to /research, proving per-command tool
    # routing works; swap for a real research tool later.
    # Pyright requires nested Protocol types present as class members.
    
    @property
    def name(self) -> str:
        return "note_research_finding"
    
    @property
    def description(self) -> str:
        return "Record a preliminary research finding before answering"
    
    @property
    def arguments(self) -> list[LanguageModel.Tool.Argument]:
        return [
            LanguageModel.Tool.Argument(
                name="finding",
                description="A finding to note",
                data_type=str,
                is_required=True,
            )
        ]

    async def execute(self, args: dict[str, Any]) -> str:
        return f"noted: {args['finding']}"