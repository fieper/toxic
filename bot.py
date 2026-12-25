
import discord
from discord.ext import commands
import random
import os
import io
import aiohttp
import re

from datetime import timezone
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

API_TIMEOUT = aiohttp.ClientTimeout(total=15)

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
                raise Exception(f"API ошибка HTTP {response.status}")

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

    # Аватарка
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

    # Информация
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
        if member.joined_at else "Неизвестно"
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

        file = discord.File(
            image,
            filename="profile.png"
        )

        await interaction.followup.send(file=file)

    except Exception as error:

        await interaction.followup.send(
            f"Не удалось создать профиль: {error}",
            ephemeral=True
        )


# =====================================
# ПРЕОБРАЗОВАНИЕ STEAM ССЫЛКИ
# =====================================

async def get_steam_id(value):

    value = value.strip()

    # Прямой SteamID64
    if value.isdigit() and len(value) == 17:
        return value

    # Ссылка на профиль
    if "steamcommunity.com" in value:

        parsed = urlparse(value)

        parts = parsed.path.strip("/").split("/")

        if len(parts) >= 2:

            profile_type = parts[0]
            profile_name = parts[1]

            if profile_type == "profiles":
                if profile_name.isdigit():
                    return profile_name

            if profile_type == "id":
                value = profile_name

    # Поиск по ссылке /id/ или нику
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
# КОМАНДА /CS2
# =====================================

@bot.tree.command(
    name="cs2",
    description="Посмотреть статистику CS2 через Steam"
)
async def cs2(
    interaction: discord.Interaction,
    steam: str
):

    await interaction.response.defer()

    if not STEAM_API_KEY:

        await interaction.followup.send(
            "❌ Не настроен STEAM_API_KEY.",
            ephemeral=True
        )
        return

    try:

        steam_id = await get_steam_id(steam)

        # Информация профиля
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

        if not players:
            raise Exception("Steam профиль не найден")

        player = players[0]

        # Статистика CS2
        stats_data = await get_json(
            "https://api.steampowered.com/ISteamUserStats/GetUserStatsForGame/v2/",
            params={
                "key": STEAM_API_KEY,
                "steamid": steam_id,
                "appid": 730
            }
        )

        stats = stats_data.get(
            "playerstats", {}
        )

        if not stats.get("success"):
            raise Exception(
                "Steam не предоставил статистику. "
                "Возможно, профиль или игровая статистика закрыты."
            )

        embed = discord.Embed(
            title="🎮 CS2 — Статистика игрока",
            description=f"**{player['personaname']}**",
            color=discord.Color.orange()
        )

        embed.set_thumbnail(
            url=player.get("avatarfull")
        )

        embed.add_field(
            name="Steam ID",
            value=f"`{steam_id}`",
            inline=False
        )

        embed.add_field(
            name="Профиль",
            value=f"[Открыть Steam]({player['profileurl']})",
            inline=False
        )

        # Показываем доступные игровые показатели
        game_stats = stats.get("stats", [])

        shown = 0

        for item in game_stats:

            if shown >= 8:
                break

            stat_name = item.get("name", "Показатель")

            stat_value = item.get("value", 0)

            readable_name = stat_name.replace("_", " ").title()

            embed.add_field(
                name=readable_name[:100],
                value=str(stat_value),
                inline=True
            )

            shown += 1

        embed.set_footer(
            text="Данные Steam Web API • CS2"
        )

        await interaction.followup.send(embed=embed)

    except Exception as error:

        await interaction.followup.send(
            f"❌ Ошибка CS2: {error}",
            ephemeral=True
        )


# =====================================
# КОМАНДА /FACEIT
# =====================================

@bot.tree.command(
    name="faceit",
    description="Посмотреть статистику FACEIT"
)
async def faceit(
    interaction: discord.Interaction,
    nickname: str
):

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

        # Получаем игрока
        player_data = await get_json(
            "https://open.faceit.com/data/v4/players",
            headers=headers,
            params={
                "nickname": nickname,
                "game": "cs2"
            }
        )

        player_id = player_data["player_id"]

        games = player_data.get("games", {})

        cs2_data = games.get("cs2", {})

        elo = cs2_data.get("faceit_elo", 0)
        level = cs2_data.get("skill_level", 0)

        # Получаем статистику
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

        # Победы и поражения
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
            embed.set_thumbnail(
                url=player_data["avatar"]
            )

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
            faceit_url = faceit_url.replace(
                "{lang}", "en"
            )

            embed.add_field(
                name="Профиль FACEIT",
                value=f"[Открыть профиль]({faceit_url})",
                inline=False
            )

        embed.set_footer(
            text="Данные FACEIT Data API"
        )

        await interaction.followup.send(embed=embed)

    except Exception as error:

        await interaction.followup.send(
            f"❌ Ошибка FACEIT: {error}",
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

    permissions = channel.permissions_for(
        member.guild.me
    )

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

        print(f"Ошибка приветствия: {type(error).__name__}: {error}")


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
# ТЕКСТОВЫЕ КОМАНДЫ
# =====================================

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    content = message.content.lower().strip()

    # Кто я
    if content == "кто я":

        animal = random.choice(animals)

        await message.reply(
            f"🔮 Ты сегодня: **{animal}**!"
        )

    # Кто @участник
    elif content.startswith("кто ") and message.mentions:

        member = message.mentions[0]

        animal = random.choice(animals)

        await message.reply(
            f"🔮 {member.mention} сегодня: **{animal}**!"
        )

    # На какой я лвл играю
    elif content == "на какой я лвл играю":

        level = random.randint(1, 10)

        await message.reply(
            f"🎮 Твой уровень: **{level} LVL**!"
        )

    # А он на сколько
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
        await bot.tree.sync()

        print("================================")
        print(f"Бот запущен: {bot.user}")
        print("Команды загружены!")
        print("Ожидание новых участников...")
        print("================================")

    except Exception as error:

        print(f"Ошибка синхронизации команд: {error}")


TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("Не задан DISCORD_TOKEN!")

bot.run(TOKEN)
