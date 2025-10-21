# server.py
"""
Simple MCP server that fetches Pokémon basics from PokeAPI by name.
- Transport: stdio (works with MCP Inspector / Claude Desktop)
- Tool: get_pokemon_info(name)
- Returns structured output via Pydantic model

Requirements:
  pip/uv: "mcp[cli]", requests, pydantic
"""

from typing import List, Dict
import requests
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP

# --- MCP server instance ---
mcp = FastMCP(
    name="PokéMCP",
    instructions=(
        "Expose a tool to fetch Pokémon basics (types, abilities, base stats, etc.) "
        "from PokeAPI by Pokémon name."
    ),
)

# --- Structured output model ---
class PokemonInfo(BaseModel):
    """Structured Pokémon info returned by the MCP tool."""
    id: int = Field(description="Pokémon numeric ID")
    name: str = Field(description="Pokémon name (lowercase)")
    height: int = Field(description="Height in decimeters (as per PokeAPI)")
    weight: int = Field(description="Weight in hectograms (as per PokeAPI)")
    base_experience: int = Field(description="Base experience yield")
    types: List[str] = Field(description="List of type names")
    abilities: List[str] = Field(description="List of ability names")
    base_stats: Dict[str, int] = Field(
        description="Base stats map (hp, attack, defense, special-attack, special-defense, speed)"
    )
    sprite_front_default: str | None = Field(
        default=None, description="URL to default front sprite"
    )

# --- Helper: fetch from PokeAPI ---
def _fetch_pokemon(name: str) -> dict:
    """
    Call PokeAPI and return the raw JSON for the given Pokémon.
    Raises ValueError with a clear message for common error scenarios.
    """
    if not name or not isinstance(name, str):
        raise ValueError("Parameter 'name' must be a non-empty string.")

    url = f"https://pokeapi.co/api/v2/pokemon/{name.lower().strip()}"
    try:
        resp = requests.get(url, timeout=10)
    except requests.RequestException as e:
        raise ValueError(f"PokeAPI request failed: {e}") from e

    if resp.status_code == 404:
        raise ValueError(f"Pokémon '{name}' not found.")
    if not resp.ok:
        raise ValueError(f"PokeAPI error {resp.status_code}: {resp.text[:200]}")

    return resp.json()

# --- Tool: get_pokemon_info ---
@mcp.tool()
def get_pokemon_info(name: str) -> PokemonInfo:
    """
    Fetch basic Pokémon data by name from PokeAPI.

    Args:
        name: Pokémon name (e.g., 'pikachu', 'charizard', 'mewtwo').

    Returns:
        PokemonInfo (structured output).
    """
    data = _fetch_pokemon(name)

    # Types
    types = [t["type"]["name"] for t in data.get("types", [])]

    # Abilities
    abilities = [a["ability"]["name"] for a in data.get("abilities", [])]

    # Base stats (map stat.name -> base_stat)
    stats_map = {
        s["stat"]["name"]: int(s["base_stat"])
        for s in data.get("stats", [])
        if "stat" in s and "name" in s["stat"]
    }

    sprite = None
    sprites = data.get("sprites") or {}
    if isinstance(sprites, dict):
        sprite = sprites.get("front_default")

    return PokemonInfo(
        id=int(data["id"]),
        name=str(data["name"]),
        height=int(data.get("height", 0)),
        weight=int(data.get("weight", 0)),
        base_experience=int(data.get("base_experience", 0)),
        types=types,
        abilities=abilities,
        base_stats=stats_map,
        sprite_front_default=sprite,
    )

# --- Entry point for direct execution (stdio) ---
def main():
    """
    Run with stdio transport. Suitable for:
    - uv run mcp dev server.py     (MCP Inspector/dev) 
    - uv run mcp install server.py (Claude Desktop)
    """
    mcp.run()  # defaults to stdio transport

if __name__ == "__main__":
    main()
