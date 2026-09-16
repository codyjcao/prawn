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
    "lol_get_summoner_profile",
    "lol_get_summoner_game_detail",
)

_VAL_TOOL_NAMES = (
    "valorant_list_agent_compositions_for_map",
    "valorant_list_agent_statistics",
    "valorant_list_agents",
    "valorant_list_maps",
    "valorant_list_player_matches"
)

# OPGG's own tool descriptions tell callers to pass a map's display name
# (e.g. "ascent", "bind") for `map_id`, but the server only accepts the
# map's UUID and returns INTERNAL_ERROR for display names - so we override
# the description here to route callers through valorant_list_maps first.
_VAL_MAP_ID_DESCRIPTION = (
    "Valorant map UUID - NOT the map's display name (e.g. \"ascent\" or "
    "\"bind\" will fail). Call valorant_list_maps first and use the "
    "`map_id` field from its results."
)

_VAL_ARGUMENT_DESCRIPTION_OVERRIDES = {
    "valorant_list_agent_compositions_for_map": {
        "map_id": _VAL_MAP_ID_DESCRIPTION
    },
    "valorant_list_agent_statistics": {
        "map_id": _VAL_MAP_ID_DESCRIPTION
    },
}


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
    return await MCPToolMap.from_clients(
        client,
        _VAL_TOOL_NAMES,
        argument_description_overrides=_VAL_ARGUMENT_DESCRIPTION_OVERRIDES,
    )