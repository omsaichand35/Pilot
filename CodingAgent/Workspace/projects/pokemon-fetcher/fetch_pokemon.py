import asyncio
import aiohttp


async def fetch_pokemon(session: aiohttp.ClientSession, name: str) -> dict:
    """Fetch a single Pokémon's data from PokéAPI."""
    url = f"https://pokeapi.co/api/v2/pokemon/{name.lower()}"
    async with session.get(url) as response:
        response.raise_for_status()
        data = await response.json()
        return {
            "name": data["name"],
            "base_experience": data["base_experience"]
        }


async def main() -> None:
    pokemon_names = ["pikachu", "charizard", "bulbasaur", "squirtle", "mewtwo"]
    
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_pokemon(session, name) for name in pokemon_names]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    
    pokemon_data = []
    for name, result in zip(pokemon_names, results):
        if isinstance(result, Exception):
            print(f"Error fetching {name}: {result}")
        else:
            pokemon_data.append(result)
    
    pokemon_data.sort(key=lambda p: p["base_experience"], reverse=True)
    
    print("Pokémon sorted by base experience (highest to lowest):")
    print("-" * 50)
    for pokemon in pokemon_data:
        print(f"{pokemon['name'].capitalize():<12} | Base Experience: {pokemon['base_experience']}")


if __name__ == "__main__":
    asyncio.run(main())
