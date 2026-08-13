#!/usr/bin/env python
# -*- coding: utf-8 -*-

__all__ = (
    "create_opgg_client",
    "create_league_tool_map", 
    "create_valorant_tool_map"
)

from .MCPClient import MCPClient, HTTPConfiguration
from .MCPToolMap import MCPToolMap

_LOL_TOOL_NAMES = (
    "lol_get_champion_analysis",
    "lol_get_champion_synergies",
    "lol_get_lane_matchup_guide",
    "lol_list_champion_details",
    "lol_list_lane_meta_champions",
)

_VAL_TOOL_NAMES = (
    "valorant_list_agent_compositions_for_map",
    "valorant_list_agent_statistics",
    "valorant_list_agents",
    "valorant_list_maps",
)


def create_opgg_client() -> MCPClient:
    return MCPClient(
        config = MCPClient.Configuration.HTTP(
            HTTPConfiguration("https://mcp-api.op.gg/mcp")
        ),
        name="OPGG",
    )


async def create_league_tool_map(client: MCPClient) -> MCPToolMap:
    return await MCPToolMap.from_clients(client, _LOL_TOOL_NAMES)


async def create_valorant_tool_map(client: MCPClient) -> MCPToolMap:
    return await MCPToolMap.from_clients(client, _VAL_TOOL_NAMES)