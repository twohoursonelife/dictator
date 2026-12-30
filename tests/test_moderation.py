import asyncio
from collections.abc import Callable, Coroutine
from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from dictator.cogs.moderation import Admin
from dictator.settings import config


@pytest.mark.parametrize("has_results", [True, False])
def test_whowas_escapes_names_from_player_id(has_results):
    bot = MagicMock()
    bot.fetch_user = AsyncMock(return_value=r"*user_name*~`|\x")
    interaction = MagicMock(channel_id=config.MOD_LOG_CHANNEL_ID)
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()

    with patch("dictator.cogs.moderation.db_conn") as db_conn:
        cursor = db_conn.return_value.__enter__.return_value
        cursor.fetchone.return_value = ("Eve_Star*",)
        cursor.fetchall.return_value = (
            [(123, datetime(2026, 1, 1, tzinfo=UTC), "game_user", 1, 60)]
            if has_results
            else []
        )
        whowas = cast(Callable[..., Coroutine], Admin.whowas.callback)
        asyncio.run(whowas(Admin(bot), interaction, "42"))

    assert cursor.execute.call_args.args[1][0] == "Eve_Star*"
    embed = interaction.followup.send.call_args.kwargs["embed"]
    assert r"'Eve\_Star\*'" in embed.title
    assert embed.description == r"Found name 'Eve\_Star\*' from Player ID '42'"
    if has_results:
        assert embed.fields[0].value == r"game\_user"
        assert embed.fields[1].value == r"\*user\_name\*\~\`\|\\x"
        assert embed.fields[2].value == "<t:1767225600:R>"
