import discord
from discord.ext import commands
import random
import os
import io
import aiohttp

from datetime import timedelta
from urllib.parse import urlparse
from PIL import Image, ImageDraw, ImageFont, ImageOps


# =====================================
# НАСТРОЙКИ
# =====================================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

WELCOME_IMAGE_URL = "https://i.ibb.co/C37n3xnT/canvas.png"
WELCOME_CHANNEL_NAME = "came-in"

FACEIT_API_KEY = os.getenv("FACEIT_API_KEY")
STEAM_API_KEY = os.getenv("STEAM_API_KEY")
LEETIFY_API_KEY = os.getenv("LEETIFY_API_KEY")

API_TIMEOUT = aiohttp.ClientTimeout(total=15)

FORBIDDEN_WORDS = [
    "мама твоя шлюха",
]

animals = [
    "🐱 Кот", "🐶 Собака", "🐼 Панда", "🦊 Лиса",
    "🐺 Волк", "🦁 Лев", "🐯 Тигр", "🐸 Лягушка",
    "🐵 Обезьяна", "🐻 Медведь", "🐰 Кролик",
    "🐧 Пингвин", "🦄 Единорог", "🐨 Коала"
]


# =====================================
# ОБЩАЯ ФУНКЦИЯ API
# =====================================

async def get_json(url, headers=None, params=None):
    async with aiohttp.ClientSession(timeout=API_TIMEOUT) as session:
        async with session.get(
            url,
            headers=headers,
            params=params
        ) as response:
            if response.status != 200:
                body = await response.text()
                raise Exception(
                    f"API ошибка HTTP {response.status}: {body[:200]}"
                )
            return await response.json()


# =====================================
# ПРИВЕТСТВЕННАЯ КАРТИНКА
# =====================================

async def create_welcome_image(member):
    width, height = 900, 350

    async with aiohttp.ClientSession(timeout=API_TIMEOUT) as session:
        async with session.get(WELCOME_IMAGE_URL) as response:
            if response.status != 200:
                raise Exception("Не удалось загрузить фон")
            background_bytes = await response.read()

    background = Image.open(
        io.BytesIO(background_bytes)
    ).convert("RGBA")

    background = ImageOps.fit(background, (width, height))

    avatar_bytes = await member.display_avatar.with_size(256).read()
    avatar = Image.open(
        io.BytesIO(avatar_bytes)
    ).convert("RGBA")

    avatar = ImageOps.fit(avatar, (190, 190))

    mask = Image.new("L", (190, 190), 0)
    ImageDraw.Draw(mask).ellipse(
        (0, 0, 190, 190),
        fill=255
    )

    background.paste(avatar, (75, 80), mask)

    draw = ImageDraw.Draw(background)

    try:
        title_font = ImageFont.truetype("arial.ttf", 48)
        text_font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        title_font = ImageFont.load_default()
        text_font = ImageFont.load_default()

    draw.text(
        (310, 95),
        "WELCOME",
        font=title_font,
        fill=(255, 255, 255)
    )

    draw.text(
        (310, 165),
        member.display_name[:25],
        font=text_font,
        fill=(255, 255, 255)
    )

    draw.text(
        (310, 215),
        f"Участник № {member.guild.member_count}",
        font=text_font,
        fill=(220, 220, 220)
    )

    output = io.BytesIO()
    background.save(output, format="PNG")
    output.seek(0)

    return output


# =====================================
# КАРТОЧКА ПРОФИЛЯ
# =====================================

async def create_profile_image(member):
    width, height = 850, 400

    background = Image.new(
        "RGB",
        (width, height),
        (19, 15, 30)
    )

    draw = ImageDraw.Draw(background)

    try:
        title_font = ImageFont.truetype("arial.ttf", 38)
        text_font = ImageFont.truetype("arial.ttf", 23)
        small_font = ImageFont.truetype("arial.ttf", 17)
    except OSError:
        title_font = ImageFont.load_default()
        text_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    avatar_bytes = await member.display_avatar.with_size(256).read()

    avatar = Image.open(
        io.BytesIO(avatar_bytes)
    ).convert("RGBA")

    avatar = ImageOps.fit(avatar, (170, 170))

    mask = Image.new("L", (170, 170), 0)
    ImageDraw.Draw(mask).ellipse(
        (0, 0, 170, 170),
        fill=255
    )

    background.paste(avatar, (45, 65), mask)

    draw.text(
        (250, 55),
        "USER PROFILE",
        font=title_font,
        fill=(220, 100, 255)
    )

    draw.text(
        (250, 120),
        member.display_name[:30],
        font=text_font,
        fill=(255, 255, 255)
    )

    draw.text(
        (250, 165),
        f"ID: {member.id}",
        font=small_font,
        fill=(190, 190, 210)
    )

    created = member.created_at.strftime("%d.%m.%Y")

    joined = (
        member.joined_at.strftime("%d.%m.%Y")
        if member.joined_at
        else "Неизвестно"
    )

    roles_count = len(member.roles) - 1

    draw.text(
        (45, 270),
        f"Discord: {created}",
        font=text_font,
        fill=(255, 255, 255)
    )

    draw.text(
        (45, 315),
        f"На сервере: {joined}",
        font=text_font,
        fill=(255, 255, 255)
    )

    draw.text(
        (570, 315),
        f"Ролей: {roles_count}",
        font=text_font,
        fill=(220, 100, 255)
    )

    output = io.BytesIO()
    background.save(output, format="PNG")
    output.seek(0)

    return output


# =====================================
# КОМАНДА /ПРОФИЛЬ
# =====================================

@bot.tree.command(
    name="профиль",
    description="Посмотреть карточку профиля"
)
async def profile(
    interaction: discord.Interaction,
    участник: discord.Member = None
):
    member = участник or interaction.user

    await interaction.response.defer()

    try:
        image = await create_profile_image(member)
        file = discord.File(image, filename="profile.png")

        await interaction.followup.send(file=file)

    except Exception as error:
        await interaction.followup.send(
            f"Не удалось создать профиль: {error}",
            ephemeral=True
        )


# =====================================
# STEAM ID
# =====================================

async def get_steam_id(value):
    value = value.strip()

    if value.isdigit() and len(value) == 17:
        return value

    if "steamcommunity.com" in value:

        if not value.startswith(("http://", "https://")):
            value = "https://" + value

        parsed = urlparse(value)

        if parsed.netloc.lower() not in (
            "steamcommunity.com",
            "www.steamcommunity.com"
        ):
            raise Exception("Неверная ссылка Steam")

        parts = parsed.path.strip("/").split("/")

        if len(parts) >= 2:
            profile_type, profile_name = parts[0], parts[1]

            if profile_type == "profiles":
                if profile_name.isdigit() and len(profile_name) == 17:
                    return profile_name

            elif profile_type == "id":
                value = profile_name

            else:
                raise Exception(
                    "Неподдерживаемый формат Steam-ссылки"
                )

        else:
            raise Exception("Неверная ссылка Steam")

    if not STEAM_API_KEY:
        raise Exception("Не задан STEAM_API_KEY")

    data = await get_json(
        "https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/",
        params={
            "key": STEAM_API_KEY,
            "vanityurl": value
        }
    )

    result = data.get("response", {})

    if result.get("success") != 1:
        raise Exception("Steam профиль не найден")

    return result["steamid"]


# =====================================
# КОМАНДА /STEAM
# =====================================

@bot.tree.command(
    name="steam",
    description="Посмотреть информацию о Steam-профиле"
)
async def steam(interaction: discord.Interaction, профиль: str):
    await interaction.response.defer()

    if not STEAM_API_KEY:
        await interaction.followup.send(
            "❌ Не настроен STEAM_API_KEY.",
            ephemeral=True
        )
        return

    try:
        steam_id = await get_steam_id(профиль)

        data = await get_json(
            "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/",
            params={
                "key": STEAM_API_KEY,
                "steamids": steam_id
            }
        )

        players = data.get("response", {}).get("players", [])

        if not players:
            raise Exception("Steam профиль не найден")

        player = players[0]

        states = {
            0: "⚫ Не в сети",
            1: "🟢 В сети",
            2: "⛔ Не беспокоить",
            3: "🌙 Нет на месте",
            4: "💤 Спит",
            5: "🔄 Ищет обмен",
            6: "🎮 Ищет игру"
        }

        status = states.get(
            player.get("personastate", 0),
            "❔ Неизвестно"
        )

        created = player.get("timecreated")

        created_text = (
            f"<t:{created}:D>"
            if created
            else "Неизвестно"
        )

        game = player.get("gameextrainfo", "Не играет")

        embed = discord.Embed(
            title="☣️ TOXIC STEAM PROFILE",
            description=f"**{player['personaname']}**",
            color=0xE50914
        )

        if player.get("avatarfull"):
            embed.set_thumbnail(url=player["avatarfull"])

        embed.add_field(
            name="🆔 Steam ID",
            value=f"`{steam_id}`",
            inline=False
        )

        embed.add_field(
            name="📡 Статус",
            value=status,
            inline=True
        )

        embed.add_field(
            name="🎮 Сейчас играет",
            value=game,
            inline=True
        )

        embed.add_field(
            name="📅 Аккаунт создан",
            value=created_text,
            inline=True
        )

        embed.add_field(
            name="🔗 Steam",
            value=f"[Открыть профиль]({player['profileurl']})",
            inline=False
        )

        embed.set_footer(text="TOXIC BOT • Steam Web API")

        await interaction.followup.send(embed=embed)

    except Exception as error:
        await interaction.followup.send(
            f"❌ Ошибка Steam: {error}",
            ephemeral=True
        )


# =====================================
# КОМАНДА /CS2
# Steam + Leetify (Premier / Competitive)
# =====================================

@bot.tree.command(
    name="cs2",
    description="Посмотреть статистику CS2"
)
async def cs2(interaction: discord.Interaction, steam: str):
    await interaction.response.defer(thinking=True)

    try:
        steam_id = await get_steam_id(steam)

        player = {
            "personaname": "CS2 игрок",
            "avatarfull": None,
            "profileurl": f"https://steamcommunity.com/profiles/{steam_id}"
        }

        if STEAM_API_KEY:
            try:
                player_data = await get_json(
                    "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/",
                    params={
                        "key": STEAM_API_KEY,
                        "steamids": steam_id
                    }
                )

                players = player_data.get(
                    "response", {}
                ).get("players", [])

                if players:
                    player = players[0]

            except Exception as steam_error:
                print(
                    f"Steam summary warning: {steam_error}"
                )

        embed = discord.Embed(
            title="🎮 TOXIC BOT — CS2",
            description=f"**{player.get('personaname', 'CS2 игрок')}**",
            color=0xE50914
        )

        if player.get("avatarfull"):
            embed.set_thumbnail(url=player["avatarfull"])

        embed.add_field(
            name="🆔 Steam ID",
            value=f"`{steam_id}`",
            inline=False
        )

        embed.add_field(
            name="🔗 Steam",
            value=(
                f"[Открыть профиль]({player.get('profileurl') or f'https://steamcommunity.com/profiles/{steam_id}'})"
            ),
            inline=False
        )

        if not LEETIFY_API_KEY:
            embed.add_field(
                name="📊 Статистика CS2",
                value=(
                    "Не задан `LEETIFY_API_KEY`. Steam API не предоставляет "
                    "Premier Rating и актуальные соревновательные звания. "
                    "Получи отдельный ключ Leetify и добавь его "
                    "в переменные окружения хостинга."
                ),
                inline=False
            )

            embed.set_footer(text="TOXIC BOT • Steam profile")

            await interaction.followup.send(embed=embed)
            return

        try:
            leetify_data = await get_json(
                "https://api-public.cs-prod.leetify.com/v3/profile",
                headers={
                    "Authorization": f"Bearer {LEETIFY_API_KEY}",
                    "Accept": "application/json"
                },
                params={
                    "steam64_id": steam_id
                }
            )

        except Exception as api_error:
            error_text = str(api_error)

            if "401" in error_text or "403" in error_text:
                explanation = (
                    "Ключ Leetify недействителен или не имеет доступа. "
                    "Проверь LEETIFY_API_KEY."
                )

            elif "404" in error_text:
                explanation = (
                    "Профиль не найден в Leetify. Игрок должен "
                    "зарегистрироваться в Leetify и разрешить доступ к профилю."
                )

            elif "429" in error_text:
                explanation = (
                    "Leetify временно ограничил частоту запросов. "
                    "Попробуй позже."
                )

            else:
                explanation = (
                    f"Не удалось связаться с Leetify: {error_text[:180]}"
                )

            embed.add_field(
                name="📊 Статистика CS2",
                value=explanation,
                inline=False
            )

            embed.set_footer(text="TOXIC BOT • Steam profile")

            await interaction.followup.send(embed=embed)
            return

        if leetify_data.get("privacy_mode") == "private":
            embed.add_field(
                name="🔒 Профиль Leetify закрыт",
                value=(
                    "Владелец ограничил доступ к статистике. "
                    "Открой профиль в Leetify и проверь настройки приватности."
                ),
                inline=False
            )

            await interaction.followup.send(embed=embed)
            return

        ranks = leetify_data.get("ranks") or {}
        stats = leetify_data.get("stats") or {}
        rating = leetify_data.get("rating") or {}

        premier = ranks.get("premier")

        if isinstance(premier, (int, float)):
            embed.add_field(
                name="🏆 Premier Rating",
                value=f"{int(premier):,}".replace(",", " "),
                inline=True
            )
        else:
            embed.add_field(
                name="🏆 Premier Rating",
                value="Нет данных",
                inline=True
            )

        competitive = ranks.get("competitive") or []

        rank_names = {
            0: "Без звания",
            1: "Серебро I",
            2: "Серебро II",
            3: "Серебро III",
            4: "Серебро IV",
            5: "Серебро — элита",
            6: "Серебряный магистр",
            7: "Золотая звезда I",
            8: "Золотая звезда II",
            9: "Золотая звезда III",
            10: "Золотая звезда — магистр",
            11: "Магистр-хранитель I",
            12: "Магистр-хранитель II",
            13: "Магистр-хранитель элита",
            14: "Заслуженный магистр-хранитель",
            15: "Легендарный беркут",
            16: "Легендарный беркут — магистр",
            17: "Суприм",
            18: "Всемирная элита"
        }

        if competitive:
            lines = []

            for item in competitive[:8]:
                if not isinstance(item, dict):
                    continue

                map_name = str(
                    item.get("map_name", "Карта")
                ).replace("de_", "")

                rank_value = item.get("rank")

                rank_text = rank_names.get(
                    rank_value,
                    f"Звание {rank_value}"
                )

                lines.append(
                    f"**{map_name}:** {rank_text}"
                )

            embed.add_field(
                name="🎖️ Matchmaking по картам",
                value="\n".join(lines) or "Нет данных",
                inline=False
            )

        else:
            embed.add_field(
                name="🎖️ Matchmaking",
                value="Нет данных",
                inline=True
            )

        total_matches = leetify_data.get("total_matches")
        winrate = leetify_data.get("winrate")

        if total_matches is not None:
            embed.add_field(
                name="🎮 Матчи",
                value=str(total_matches),
                inline=True
            )

        if isinstance(winrate, (int, float)):
            embed.add_field(
                name="✅ Win Rate",
                value=f"{winrate * 100:.1f}%",
                inline=True
            )

        stat_fields = [
            ("🎯 Точность по голове", stats.get("accuracy_head"), "%"),
            ("⚡ Pre-aim", stats.get("preaim"), ""),
            ("🧠 Reaction time", stats.get("reaction_time_ms"), " мс"),
            ("🔫 Spray accuracy", stats.get("spray_accuracy"), "%"),
            ("🎯 Aim", rating.get("aim"), ""),
            ("📍 Positioning", rating.get("positioning"), ""),
        ]

        for label, value, suffix in stat_fields:
            if isinstance(value, (int, float)):
                embed.add_field(
                    name=label,
                    value=f"{value:.1f}{suffix}",
                    inline=True
                )

        if leetify_data.get("id"):
            embed.add_field(
                name="🔎 Leetify",
                value=(
                    f"[Открыть профиль](https://leetify.com/app/profile/{steam_id})"
                ),
                inline=False
            )

        embed.set_footer(
            text="Data Provided by Leetify • TOXIC BOT"
        )

        await interaction.followup.send(embed=embed)

    except Exception as error:
        await interaction.followup.send(
            f"❌ Ошибка CS2: {type(error).__name__}: {str(error)[:250]}",
            ephemeral=True
        )


# =====================================
# КОМАНДА /FACEIT
# =====================================

@bot.tree.command(
    name="faceit",
    description="Посмотреть статистику FACEIT"
)
async def faceit(interaction: discord.Interaction, nickname: str):
    await interaction.response.defer()

    if not FACEIT_API_KEY:
        await interaction.followup.send(
            "❌ Не настроен FACEIT_API_KEY.",
            ephemeral=True
        )
        return

    try:
        headers = {
            "Authorization": f"Bearer {FACEIT_API_KEY}",
            "Accept": "application/json"
        }

        player_data = await get_json(
            "https://open.faceit.com/data/v4/players",
            headers=headers,
            params={
                "nickname": nickname,
                "game": "cs2"
            }
        )

        player_id = player_data["player_id"]

        cs2_data = player_data.get(
            "games", {}
        ).get("cs2", {})

        elo = cs2_data.get("faceit_elo", 0)
        level = cs2_data.get("skill_level", 0)

        stats_data = await get_json(
            f"https://open.faceit.com/data/v4/players/{player_id}/stats/cs2",
            headers=headers
        )

        lifetime = stats_data.get("lifetime", {})

        matches = lifetime.get("Matches", "Неизвестно")
        wins = lifetime.get("Wins", "Неизвестно")
        win_rate = lifetime.get("Win Rate %", "Неизвестно")
        kd = lifetime.get("Average K/D Ratio", "Неизвестно")
        headshots = lifetime.get("Average Headshots %", "Неизвестно")

        losses = "Неизвестно"

        try:
            losses = int(matches) - int(wins)
        except (ValueError, TypeError):
            pass

        embed = discord.Embed(
            title="🔥 FACEIT — Статистика",
            description=f"Игрок: **{player_data['nickname']}**",
            color=discord.Color.orange()
        )

        if player_data.get("avatar"):
            embed.set_thumbnail(url=player_data["avatar"])

        embed.add_field(
            name="🏆 ELO",
            value=str(elo),
            inline=True
        )

        embed.add_field(
            name="⭐ Уровень",
            value=str(level),
            inline=True
        )

        embed.add_field(
            name="🌍 Страна",
            value=player_data.get("country", "Неизвестно"),
            inline=True
        )

        embed.add_field(
            name="🎮 Матчи",
            value=str(matches),
            inline=True
        )

        embed.add_field(
            name="✅ Победы",
            value=str(wins),
            inline=True
        )

        embed.add_field(
            name="❌ Поражения",
            value=str(losses),
            inline=True
        )

        embed.add_field(
            name="📊 Win Rate",
            value=f"{win_rate}%",
            inline=True
        )

        embed.add_field(
            name="⚔️ K/D",
            value=str(kd),
            inline=True
        )

        embed.add_field(
            name="🎯 Headshots",
            value=f"{headshots}%",
            inline=True
        )

        faceit_url = player_data.get("faceit_url")

        if faceit_url:
            faceit_url = faceit_url.replace("{lang}", "en")

            embed.add_field(
                name="Профиль FACEIT",
                value=f"[Открыть профиль]({faceit_url})",
                inline=False
            )

        embed.set_footer(text="Данные FACEIT Data API")

        await interaction.followup.send(embed=embed)

    except Exception as error:
        await interaction.followup.send(
            f"❌ Ошибка FACEIT: {error}",
            ephemeral=True
        )


# =====================================
# КОМАНДА /ССЫЛКИ
# =====================================

@bot.tree.command(
    name="ссылки",
    description="Официальные ссылки TOXIC COMMUNITY"
)
async def links(interaction: discord.Interaction):
    embed = discord.Embed(
        title="☣️ TOXIC COMMUNITY",
        description=(
            "Добро пожаловать в наше сообщество!\n\n"
            "Присоединяйся к нам! 🔥"
        ),
        color=0xE50914
    )

    embed.add_field(
        name="🎮 STEAM GROUP",
        value=(
            "[Перейти в Steam-группу]"
            "(https://steamcommunity.com/groups/toxiczxcpeek)"
        ),
        inline=False
    )

    embed.add_field(
        name="📢 TELEGRAM CHANNEL",
        value=(
            "[Перейти в Telegram-канал]"
            "(https://t.me/+_MkAWA8WAnFiNGEy)"
        ),
        inline=False
    )

    embed.set_footer(
        text="TOXIC BOT • Official Community"
    )

    await interaction.response.send_message(embed=embed)


# =====================================
# TOXIC PREMIUM — КНОПКА ОПЛАТЫ
# =====================================

class ToxicPaymentView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(
        label="Перейти к оплате",
        emoji="💳",
        style=discord.ButtonStyle.danger
    )
    async def payment_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        embed = discord.Embed(
            title="💳 TOXIC PREMIUM — ОПЛАТА",
            description=(
                "Ты выбрал **TOXIC PREMIUM**!\n\n"
                "💰 Стоимость: **199 ₽**\n"
                "🟡 Статус заказа: Ожидает оплаты\n\n"
                "⚠️ Сейчас это демонстрационный режим.\n"
                "Реальная оплата пока не подключена."
            ),
            color=0xE50914
        )

        embed.add_field(
            name="📦 Заказ",
            value="TOXIC PREMIUM",
            inline=True
        )

        embed.add_field(
            name="💵 Сумма",
            value="199 ₽",
            inline=True
        )

        embed.set_footer(
            text="TOXIC BOT • Secure Checkout"
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )


# =====================================
# TOXIC PREMIUM — МАГАЗИН
# =====================================

class ToxicShopView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(
        label="Купить PREMIUM",
        emoji="🔥",
        style=discord.ButtonStyle.danger
    )
    async def buy_premium(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        embed = discord.Embed(
            title="☣️ TOXIC PREMIUM",
            description=(
                "Ты собираешься приобрести **TOXIC PREMIUM**!\n\n"
                "💎 **Пакет PREMIUM**\n"
                "💰 Стоимость: **199 ₽**\n"
                "📦 Статус: Ожидает оплаты\n\n"
                "После подключения реальной оплаты "
                "здесь будет происходить оформление покупки."
            ),
            color=0xE50914
        )

        embed.add_field(
            name="🎁 Что входит?",
            value=(
                "• Премиум-статус на сервере\n"
                "• Эксклюзивная роль PREMIUM\n"
                "• Особый статус участника\n"
                "• Дополнительные возможности"
            ),
            inline=False
        )

        embed.set_footer(
            text="TOXIC BOT • PREMIUM"
        )

        await interaction.response.send_message(
            embed=embed,
            view=ToxicPaymentView(),
            ephemeral=True
        )


# =====================================
# КОМАНДА /МАГАЗИН
# =====================================

@bot.tree.command(
    name="магазин",
    description="Открыть магазин TOXIC PREMIUM"
)
async def shop(interaction: discord.Interaction):

    embed = discord.Embed(
        title="☣️ TOXIC STORE",
        description=(
            "Добро пожаловать в официальный магазин "
            "**TOXIC COMMUNITY**!\n\n"
            "Выбери свой пакет и получи дополнительные возможности."
        ),
        color=0xE50914
    )

    embed.add_field(
        name="🔥 TOXIC PREMIUM",
        value=(
            "**199 ₽**\n\n"
            "💎 Премиум-статус\n"
            "👑 Эксклюзивная роль\n"
            "⚡ Особый статус участника\n"
            "🎁 Дополнительные возможности"
        ),
        inline=False
    )

    embed.add_field(
        name="📌 Информация",
        value=(
            "Нажми кнопку ниже, чтобы посмотреть оформление заказа.\n"
            "Покупка пока работает в демонстрационном режиме."
        ),
        inline=False
    )

    embed.set_footer(
        text="TOXIC BOT • OFFICIAL STORE"
    )

    if bot.user and bot.user.avatar:
        embed.set_thumbnail(url=bot.user.avatar.url)

    await interaction.response.send_message(
        embed=embed,
        view=ToxicShopView()
    )


# =====================================
# КОМАНДА /HELP
# =====================================

@bot.tree.command(
    name="help",
    description="Показать все команды TOXIC BOT"
)
async def help_command(interaction: discord.Interaction):

    embed = discord.Embed(
        title="☣️ TOXIC BOT — HELP",
        description="Все возможности нашего бота! 🔥",
        color=0xE50914
    )

    embed.add_field(
        name="🎮 ОСНОВНЫЕ КОМАНДЫ",
        value=(
            "`/привет` — Приветствие\n"
            "`/сервер` — Информация о сервере\n"
            "`/пинг` — Пинг бота\n"
            "`/профиль` — Карточка профиля\n"
            "`/ссылки` — Steam и Telegram\n"
            "`/магазин` — Магазин TOXIC PREMIUM\n"
            "`/help` — Все команды"
        ),
        inline=False
    )

    embed.add_field(
        name="🎯 STEAM / CS2 / FACEIT",
        value=(
            "`/steam профиль` — Информация о Steam\n"
            "`/cs2 steam` — Статистика CS2\n"
            "`/faceit nickname` — Статистика FACEIT"
        ),
        inline=False
    )

    embed.add_field(
        name="😂 РАЗВЛЕЧЕНИЯ",
        value=(
            "`кто я` — Случайное животное\n"
            "`кто ты` — История бота\n"
            "`кто @участник` — Животное участника\n"
            "`на какой я лвл играю` — Твой уровень\n"
            "`а он на сколько @участник` — Уровень игрока"
        ),
        inline=False
    )

    embed.add_field(
        name="🛡️ МОДЕРАЦИЯ",
        value=(
            "`!бан @участник причина` — Бан\n"
            "`!разбан ID` — Разбан\n"
            "`!кик @участник причина` — Кик\n"
            "`!таймаут @участник минуты` — Таймаут"
        ),
        inline=False
    )

    embed.add_field(
        name="⚙️ АВТОМАТИЧЕСКИЕ ФУНКЦИИ",
        value=(
            "👋 Приветствие новых участников\n"
            "🔇 Автомодерация запрещённых фраз\n"
            "🎨 Генерация карточек профилей"
        ),
        inline=False
    )

    embed.set_footer(
        text="TOXIC BOT • Created by Fieper"
    )

    if bot.user and bot.user.avatar:
        embed.set_thumbnail(url=bot.user.avatar.url)

    await interaction.response.send_message(
        embed=embed,
        ephemeral=True
    )


# =====================================
# ПРИВЕТСТВИЕ НОВОГО УЧАСТНИКА
# =====================================

@bot.event
async def on_member_join(member):

    print(f"Новый участник: {member.name}")

    channel = discord.utils.get(
        member.guild.text_channels,
        name=WELCOME_CHANNEL_NAME
    )

    if channel is None:
        print("ОШИБКА: канал came-in не найден!")
        return

    permissions = channel.permissions_for(member.guild.me)

    if not permissions.view_channel:
        print("Нет права просматривать канал!")
        return

    if not permissions.send_messages:
        print("Нет права отправлять сообщения!")
        return

    if not permissions.attach_files:
        print("Нет права прикреплять файлы!")
        return

    try:
        print("Создаём приветственную картинку...")

        image = await create_welcome_image(member)

        file = discord.File(
            image,
            filename="welcome.png"
        )

        await channel.send(
            content=f"🎉 Добро пожаловать на сервер, {member.mention}!",
            file=file
        )

        print("Приветствие успешно отправлено!")

    except Exception as error:
        print(
            f"Ошибка приветствия: {type(error).__name__}: {error}"
        )


# =====================================
# КОМАНДА /ПРИВЕТ
# =====================================

@bot.tree.command(
    name="привет",
    description="Поздороваться с ботом"
)
async def hello(interaction: discord.Interaction):

    embed = discord.Embed(
        title="Привет! 👋",
        description=f"Рад тебя видеть, {interaction.user.mention}!",
        color=discord.Color.blue()
    )

    embed.set_image(
        url="https://images.unsplash.com/photo-1535223289827-42f1e9919769"
    )

    await interaction.response.send_message(embed=embed)


# =====================================
# КОМАНДА /СЕРВЕР
# =====================================

@bot.tree.command(
    name="сервер",
    description="Информация о сервере"
)
async def server(interaction: discord.Interaction):

    guild = interaction.guild

    if guild is None:
        await interaction.response.send_message(
            "Эта команда работает только на сервере.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title=f"Информация о сервере {guild.name}",
        color=discord.Color.green()
    )

    embed.add_field(
        name="Участников",
        value=guild.member_count
    )

    embed.add_field(
        name="Владелец",
        value=guild.owner.mention if guild.owner else "Неизвестен"
    )

    await interaction.response.send_message(embed=embed)


# =====================================
# КОМАНДА /ПИНГ
# =====================================

@bot.tree.command(
    name="пинг",
    description="Проверить пинг бота"
)
async def ping(interaction: discord.Interaction):

    await interaction.response.send_message(
        f"🏓 Понг! Пинг: {round(bot.latency * 1000)} мс"
    )


# =====================================
# ПРОВЕРКА ПРАВ МОДЕРАЦИИ
# =====================================

def can_moderate(ctx, member):

    if member == ctx.guild.owner:
        return False, "Нельзя применить наказание к владельцу сервера."

    if member == ctx.author:
        return False, "Нельзя применить наказание к самому себе."

    if (
        ctx.author != ctx.guild.owner
        and member.top_role >= ctx.author.top_role
    ):
        return False, "У участника равная или более высокая роль."

    bot_member = ctx.guild.me

    if bot_member is None or member.top_role >= bot_member.top_role:
        return False, "Роль бота должна быть выше роли участника."

    return True, None


# =====================================
# КОМАНДА !БАН
# =====================================

@bot.command(name="бан")
@commands.has_permissions(administrator=True)
@commands.guild_only()
async def ban_member(
    ctx,
    member: discord.Member,
    *,
    reason="Нарушение правил"
):

    allowed, error = can_moderate(ctx, member)

    if not allowed:
        await ctx.reply(f"❌ {error}")
        return

    try:
        await member.ban(
            reason=f"{reason} | Администратор: {ctx.author}"
        )

        embed = discord.Embed(
            title="🔨 Участник забанен",
            description=(
                f"**Участник:** {member.mention}\n"
                f"**Причина:** {reason}\n"
                f"**Администратор:** {ctx.author.mention}"
            ),
            color=discord.Color.red()
        )

        await ctx.reply(embed=embed)

    except discord.Forbidden:
        await ctx.reply(
            "❌ У бота нет права Ban Members."
        )


# =====================================
# КОМАНДА !РАЗБАН
# =====================================

@bot.command(name="разбан")
@commands.has_permissions(administrator=True)
@commands.guild_only()
async def unban_member(ctx, user_id: int):

    try:
        user = await bot.fetch_user(user_id)

        await ctx.guild.unban(user)

        await ctx.reply(
            f"🔓 Пользователь **{user}** разбанен!"
        )

    except discord.NotFound:
        await ctx.reply(
            "❌ Пользователь не найден в списке банов."
        )

    except discord.Forbidden:
        await ctx.reply(
            "❌ У бота нет права Ban Members."
        )


# =====================================
# КОМАНДА !КИК
# =====================================

@bot.command(name="кик")
@commands.has_permissions(administrator=True)
@commands.guild_only()
async def kick_member(
    ctx,
    member: discord.Member,
    *,
    reason="Нарушение правил"
):

    allowed, error = can_moderate(ctx, member)

    if not allowed:
        await ctx.reply(f"❌ {error}")
        return

    try:
        await member.kick(reason=reason)

        await ctx.reply(
            f"👢 {member.mention} исключён с сервера!\n"
            f"Причина: {reason}"
        )

    except discord.Forbidden:
        await ctx.reply(
            "❌ У бота нет права Kick Members."
        )


# =====================================
# КОМАНДА !ТАЙМАУТ
# =====================================

@bot.command(name="таймаут")
@commands.has_permissions(administrator=True)
@commands.guild_only()
async def timeout_member(
    ctx,
    member: discord.Member,
    minutes: int = 60
):

    if minutes < 1 or minutes > 40320:
        await ctx.reply(
            "❌ Укажи время от 1 до 40320 минут."
        )
        return

    allowed, error = can_moderate(ctx, member)

    if not allowed:
        await ctx.reply(f"❌ {error}")
        return

    try:
        await member.timeout(
            timedelta(minutes=minutes),
            reason=f"Тайм-аут от {ctx.author}"
        )

        await ctx.reply(
            f"🔇 {member.mention} получил тайм-аут "
            f"на **{minutes} минут**!"
        )

    except discord.Forbidden:
        await ctx.reply(
            "❌ У бота нет права Moderate Members."
        )


# =====================================
# ОШИБКИ КОМАНД
# =====================================

@bot.event
async def on_command_error(ctx, error):

    if isinstance(error, commands.MissingPermissions):
        await ctx.reply(
            "⛔ Эта команда доступна только администраторам!"
        )

    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.reply(
            "❌ Не хватает аргументов команды."
        )

    elif isinstance(error, commands.MemberNotFound):
        await ctx.reply(
            "❌ Участник не найден."
        )

    elif isinstance(error, commands.BadArgument):
        await ctx.reply(
            "❌ Неверный формат аргумента."
        )

    elif isinstance(error, commands.CommandNotFound):
        return

    else:
        print(f"Ошибка команды: {error}")


# =====================================
# ТЕКСТОВЫЕ КОМАНДЫ И АВТОМОДЕРАЦИЯ
# =====================================

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    content = message.content.lower().strip()
    normalized = " ".join(content.split())

    if message.guild is not None:

        for word in FORBIDDEN_WORDS:

            if word in normalized:

                try:
                    await message.author.timeout(
                        timedelta(hours=1),
                        reason="Использование запрещённой фразы"
                    )

                    try:
                        await message.delete()
                    except discord.NotFound:
                        pass

                    await message.channel.send(
                        f"🔇 {message.author.mention} получил тайм-аут "
                        f"на **1 час** за нарушение правил!"
                    )

                except discord.Forbidden:
                    await message.channel.send(
                        "❌ Не удалось выдать наказание. "
                        "Проверь права бота."
                    )

                except discord.HTTPException as error:
                    print(f"Ошибка модерации: {error}")

                return

    if content == "кто я":

        animal = random.choice(animals)

        await message.reply(
            f"🔮 Ты сегодня: **{animal}**!"
        )

    elif content == "кто ты":

        embed = discord.Embed(
            title="☠️ TOXIC BOT — МОЯ ИСТОРИЯ",
            description=(
                "Привет! Я **TOXIC BOT**! 🔥\n\n"
                "Я не просто бот, я часть этого сервера. "
                "Создан, чтобы развлекать участников, "
                "помогать игрокам и добавлять немного хаоса! 😈"
            ),
            color=discord.Color.red()
        )

        embed.add_field(
            name="🤖 Кто я?",
            value=(
                "• Discord-бот нового поколения.\n"
                "• Умею создавать карточки профилей.\n"
                "• Показываю информацию Steam, CS2 и FACEIT.\n"
                "• Приветствую новых участников.\n"
                "• Развлекаю участников разными командами.\n"
                "• Всегда готов к новым приключениям!"
            ),
            inline=False
        )

        embed.add_field(
            name="👑 Мой создатель",
            value=(
                "**Fieper**\n\n"
                "Именно Fieper придумал и создал меня. "
                "Он развивает мой функционал, добавляет "
                "новые возможности и делает меня лучше!"
            ),
            inline=False
        )

        embed.add_field(
            name="🔥 Моя миссия",
            value=(
                "Сделать этот сервер интереснее, "
                "объединять игроков и приносить "
                "немного TOXIC-атмосферы!"
            ),
            inline=False
        )

        embed.set_footer(
            text="TOXIC BOT • Created by Fieper"
        )

        if bot.user and bot.user.avatar:
            embed.set_thumbnail(url=bot.user.avatar.url)

        await message.reply(embed=embed)

    elif content.startswith("кто ") and message.mentions:

        member = message.mentions[0]
        animal = random.choice(animals)

        await message.reply(
            f"🔮 {member.mention} сегодня: **{animal}**!"
        )

    elif content == "на какой я лвл играю":

        level = random.randint(1, 10)

        await message.reply(
            f"🎮 Твой уровень: **{level} LVL**!"
        )

    elif content.startswith("а он на сколько ") and message.mentions:

        member = message.mentions[0]
        level = random.randint(1, 10)

        await message.reply(
            f"🎮 {member.mention} играет на **{level} LVL**!"
        )

    await bot.process_commands(message)


# =====================================
# ЗАПУСК БОТА
# =====================================

@bot.event
async def on_ready():

    try:
        synced = await bot.tree.sync()

        print("================================")
        print(f"Бот запущен: {bot.user}")
        print(f"Зарегистрировано команд: {len(synced)}")
        print("Команды загружены!")
        print("Автомодерация включена!")
        print("Steam / CS2 / FACEIT доступны!")
        print("TOXIC STORE доступен!")
        print("Ожидание новых участников...")
        print("================================")

    except Exception as error:
        print(
            f"Ошибка синхронизации команд: {error}"
        )


TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("Не задан DISCORD_TOKEN!")

bot.run(TOKEN)
