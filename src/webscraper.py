import logging
import requests
import re
from . import utils
from playwright.async_api import async_playwright
from urllib.parse import urlparse

BASE_URL = "https://boardgamearena.com"


async def get_current_table_ids(player_id: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        async with page.expect_response(
            lambda response: "tablemanager" in response.url
            and "tableinfos.html" in response.url
        ) as response_info:
            await page.goto(
                f"{BASE_URL}/playertables?player={player_id}",
                wait_until="networkidle",
            )

        payload = await (await response_info.value).json()
        await browser.close()

        if payload.get("status") != 1:
            return []

        return [
            {
                "game_id": game_id,
                "full_url": f"{BASE_URL}/{table['gameserver']}/{table['game_name']}?table={game_id}",
            }
            for game_id, table in payload["data"]["tables"].items()
            if table.get("status") in ("play", "asyncplay")
        ]


async def fetch_active_player(url):
    r = requests.get(url, timeout=30).text

    pattern = re.compile(r'"active_player":"(\d+)"')
    result = pattern.search(r)

    if result:
        active_player_value = result.group(1)
        return int(active_player_value)


async def check_if_game_ended(url):
    r = requests.get(url, timeout=30)
    # In-progress games stay on /{gameserver}/{game_name}.
    # Finished and abandoned games redirect to /table?table=...
    return urlparse(r.url).path == "/table"


async def get_game_info(url):
    r = requests.get(url, timeout=30).text

    game_name = re.search(r'completesetup\([^,]+,\s*"([^"]+)"', r)
    active_player_id_pattern = re.compile(r'"active_player":"(\d+)"')
    result_active_player_id = active_player_id_pattern.search(r)

    if game_name and result_active_player_id:
        gameTitle = game_name.group(1)
        converted_game_title = utils.convertHtmlEntitiesToCharacters(gameTitle)
        active_player_id = result_active_player_id.group(1)
        logging.info(
            f"Found game title: {converted_game_title} \nFound active player: {active_player_id}"
        )
        return converted_game_title, active_player_id
    else:
        logging.error(
            f"Failed to fetch game info:\nGame name: {game_name}\nActive Player ID: {result_active_player_id}"
        )
