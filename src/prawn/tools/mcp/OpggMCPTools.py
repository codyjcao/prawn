#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = ("OpggMCPTools",)

from .MCPToolMap import MCPToolMap


class OpggMCPTools:
    """Static tool map"""
    lol_tool_map: MCPToolMap | None
    valorant_tool_map: MCPToolMap | None