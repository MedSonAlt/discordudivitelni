import disnake
from disnake.ext import commands
import json
import random
import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────── Утилиты для работы с данными ───────────────────────────

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        default = {"games": [], "genres": [
            "Шутер", "Платформер", "Хоррор", "История",
            "Друзья", "Рогалик", "Выживание", "RPG",
            "Симулятор", "Гонки", "Стратегия", "Паркур",
            "PvP", "Тайкун", "Обби"
        ]}
        save_data(default)
        return default
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def load_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        default = {"admin_channel_id": None}
        save_config(default)
        return default
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(config: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)


# ─────────────────────────── Настройка бота ───────────────────────────

intents = disnake.Intents.default()
intents.message_content = True

bot = commands.InteractionBot(intents=intents)

GENRE_EMOJIS = {
    "шутер": "🔫", "платформер": "🏃", "хоррор": "👻",
    "история": "📖", "друзья": "👥", "рогалик": "🗡️",
    "выживание": "🏕️", "rpg": "⚔️", "симулятор": "🎛️",
    "гонки": "🏎️", "стратегия": "🧠", "паркур": "🤸",
    "pvp": "⚡", "тайкун": "🏭", "обби": "🧱"
}


# ─────────────────────────── Автокомплит ───────────────────────────

def genre_autocomplete(inter: disnake.ApplicationCommandInteraction, user_input: str):
    data = load_data()
    genres = data.get("genres", [])
    if not user_input:
        return genres[:25]
    return [g for g in genres if user_input.lower() in g.lower()][:25]


def game_name_autocomplete(inter: disnake.ApplicationCommandInteraction, user_input: str):
    data = load_data()
    games = data.get("games", [])
    names = [g["name"] for g in games]
    if not user_input:
        return names[:25]
    return [n for n in names if user_input.lower() in n.lower()][:25]


# ─────────────────────────── События ───────────────────────────

@bot.event
async def on_ready():
    print(f"┌──────────────────────────────────────┐")
    print(f"│  Бот {bot.user} запущен!")
    print(f"│  Серверов: {len(bot.guilds)}")
    print(f"└──────────────────────────────────────┘")


# ─────────────────────────── Вспомогательная функция эмбеда игры ───────────────────────────

def build_game_embed(game: dict, title_prefix: str = "🎮") -> disnake.Embed:
    embed = disnake.Embed(
        title=f"{title_prefix} {game['name']}",
        description=game.get("description", "Описание отсутствует"),
        color=disnake.Color.from_rgb(0, 162, 255)
    )

    genres_list = game.get("genres", [])
    if genres_list:
        genres_display = []
        for g in genres_list:
            emoji = GENRE_EMOJIS.get(g.lower().strip(), "🎯")
            genres_display.append(f"{emoji} {g}")
        embed.add_field(name="📂 Жанры", value=" • ".join(genres_display), inline=False)

    image_url = game.get("image", "")
    if image_url:
        embed.set_image(url=image_url)

    return embed


# ─────────────────────────── Кнопка "Ещё раз" ───────────────────────────

class RerollView(disnake.ui.View):
    def __init__(self, selected_genres: list, link: str = ""):
        super().__init__(timeout=120)
        self.selected_genres = selected_genres

        if link:
            self.add_item(disnake.ui.Button(
                label="🎮 Играть в Roblox",
                url=link,
                style=disnake.ButtonStyle.link
            ))

    @disnake.ui.button(label="🎲 Ещё раз!", style=disnake.ButtonStyle.blurple, row=1)
    async def reroll(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        data = load_data()
        games = data.get("games", [])

        if self.selected_genres:
            filtered = [
                game for game in games
                if any(sg in [gg.lower().strip() for gg in game.get("genres", [])]
                       for sg in self.selected_genres)
            ]
        else:
            filtered = games

        if not filtered:
            await inter.response.send_message("😕 Больше нет подходящих режимов!", ephemeral=True)
            return

        game = random.choice(filtered)
        embed = build_game_embed(game)
        embed.set_footer(
            text=f"Найдено подходящих режимов: {len(filtered)} | Используй кнопку для нового!",
            icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/b/bb/Roblox_logo_2022.svg/1200px-Roblox_logo_2022.svg.png"
        )

        new_view = RerollView(self.selected_genres, game.get("link", ""))
        await inter.response.edit_message(embed=embed, view=new_view)

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True


# ─────────────────────────── /удиви ───────────────────────────

@bot.slash_command(name="удиви", description="🎲 Получить рандомный Roblox режим!")
async def surprise(
    inter: disnake.ApplicationCommandInteraction,
    жанр1: str = commands.Param(default=None, description="Первый жанр", autocomplete=genre_autocomplete),
    жанр2: str = commands.Param(default=None, description="Второй жанр", autocomplete=genre_autocomplete),
    жанр3: str = commands.Param(default=None, description="Третий жанр", autocomplete=genre_autocomplete),
    жанр4: str = commands.Param(default=None, description="Четвёртый жанр", autocomplete=genre_autocomplete),
    жанр5: str = commands.Param(default=None, description="Пятый жанр", autocomplete=genre_autocomplete),
):
    data = load_data()
    games = data.get("games", [])

    if not games:
        embed = disnake.Embed(
            title="😿 Пусто!",
            description="В базе пока нет ни одного режима.",
            color=disnake.Color.red()
        )
        await inter.response.send_message(embed=embed, ephemeral=True)
        return

    selected_genres = [g.lower().strip() for g in [жанр1, жанр2, жанр3, жанр4, жанр5] if g is not None]

    if selected_genres:
        filtered = [
            game for game in games
            if any(sg in [gg.lower().strip() for gg in game.get("genres", [])]
                   for sg in selected_genres)
        ]
    else:
        filtered = games

    if not filtered:
        genre_text = ", ".join(f"**{g}**" for g in selected_genres)
        embed = disnake.Embed(
            title="😕 Ничего не найдено",
            description=f"Не нашлось режимов с жанрами: {genre_text}",
            color=disnake.Color.orange()
        )
        await inter.response.send_message(embed=embed, ephemeral=True)
        return

    game = random.choice(filtered)
    embed = build_game_embed(game)
    embed.set_footer(
        text=f"Найдено подходящих режимов: {len(filtered)} | Используй /удиви ещё раз для нового!",
        icon_url="https://upload.wikimedia.org/wikipedia/commons/thumb/b/bb/Roblox_logo_2022.svg/1200px-Roblox_logo_2022.svg.png"
    )

    view = RerollView(selected_genres, game.get("link", ""))
    await inter.response.send_message(embed=embed, view=view)


# ─────────────────────────── /добавить_режим (АДМИН) ───────────────────────────

@bot.slash_command(name="добавить_режим", description="➕ Добавить новый Roblox режим (только для админов)")
@commands.has_permissions(administrator=True)
async def add_game(
    inter: disnake.ApplicationCommandInteraction,
    название: str = commands.Param(description="Название режима"),
    описание: str = commands.Param(description="Описание режима"),
    жанры: str = commands.Param(description="Жанры через запятую (Шутер, Выживание, PvP)"),
    ссылка: str = commands.Param(description="Ссылка на режим (https://www.roblox.com/games/...)"),
    картинка: str = commands.Param(default=None, description="Ссылка на картинку (URL)"),
):
    data = load_data()

    if "roblox.com" not in ссылка.lower():
        embed = disnake.Embed(
            title="❌ Неверная ссылка",
            description="Ссылка должна вести на **Roblox**!\nПример: `https://www.roblox.com/games/123456/название`",
            color=disnake.Color.red()
        )
        await inter.response.send_message(embed=embed, ephemeral=True)
        return

    genres_parsed = [g.strip() for g in жанры.split(",") if g.strip()]

    new_game = {
        "name": название,
        "description": описание,
        "genres": genres_parsed,
        "image": картинка or "",
        "link": ссылка,
        "added_by": str(inter.author),
        "added_by_id": inter.author.id
    }

    data["games"].append(new_game)

    existing_genres_lower = [g.lower() for g in data.get("genres", [])]
    for g in genres_parsed:
        if g.lower() not in existing_genres_lower:
            data["genres"].append(g)
            existing_genres_lower.append(g.lower())

    save_data(data)

    embed = disnake.Embed(title="✅ Режим добавлен!", color=disnake.Color.green())
    embed.add_field(name="📛 Название", value=название, inline=False)
    embed.add_field(name="📝 Описание", value=описание[:200] + ("..." if len(описание) > 200 else ""), inline=False)
    embed.add_field(name="📂 Жанры", value=", ".join(genres_parsed), inline=False)
    embed.add_field(name="🔗 Ссылка", value=ссылка, inline=False)

    if картинка:
        embed.set_thumbnail(url=картинка)

    embed.set_footer(text=f"Добавил: {inter.author} | Всего режимов: {len(data['games'])}")
    await inter.response.send_message(embed=embed, ephemeral=True)


@add_game.error
async def add_game_error(inter: disnake.ApplicationCommandInteraction, error):
    if isinstance(error, commands.MissingPermissions):
        await inter.response.send_message(
            embed=disnake.Embed(title="🚫 Нет доступа", description="Только для администраторов!", color=disnake.Color.red()),
            ephemeral=True
        )
    else:
        raise error


# ─────────────────────────── /изменить_режим (АДМИН) ───────────────────────────

@bot.slash_command(name="изменить_режим", description="✏️ Изменить существующий режим (только для админов)")
@commands.has_permissions(administrator=True)
async def edit_game(
    inter: disnake.ApplicationCommandInteraction,
    название: str = commands.Param(description="Название режима для изменения", autocomplete=game_name_autocomplete),
    новое_название: str = commands.Param(default=None, description="Новое название (оставь пустым чтобы не менять)"),
    новое_описание: str = commands.Param(default=None, description="Новое описание (оставь пустым чтобы не менять)"),
    новые_жанры: str = commands.Param(default=None, description="Новые жанры через запятую (оставь пустым чтобы не менять)"),
    новая_ссылка: str = commands.Param(default=None, description="Новая ссылка на Roblox (оставь пустым чтобы не менять)"),
    новая_картинка: str = commands.Param(default=None, description="Новая картинка URL (оставь пустым чтобы не менять)"),
):
    data = load_data()
    games = data.get("games", [])

    found_index = None
    for i, game in enumerate(games):
        if game["name"].lower() == название.lower():
            found_index = i
            break

    if found_index is None:
        await inter.response.send_message(
            embed=disnake.Embed(
                title="❌ Не найдено",
                description=f"Режим **{название}** не найден в базе.",
                color=disnake.Color.red()
            ),
            ephemeral=True
        )
        return

    # Проверяем ссылку если указана
    if новая_ссылка and "roblox.com" not in новая_ссылка.lower():
        await inter.response.send_message(
            embed=disnake.Embed(
                title="❌ Неверная ссылка",
                description="Ссылка должна вести на **Roblox**!",
                color=disnake.Color.red()
            ),
            ephemeral=True
        )
        return

    old_game = games[found_index].copy()

    # Применяем изменения
    changes = []
    if новое_название:
        games[found_index]["name"] = новое_название
        changes.append(f"📛 Название: `{old_game['name']}` → `{новое_название}`")
    if новое_описание:
        games[found_index]["description"] = новое_описание
        changes.append(f"📝 Описание обновлено")
    if новые_жанры:
        genres_parsed = [g.strip() for g in новые_жанры.split(",") if g.strip()]
        games[found_index]["genres"] = genres_parsed
        changes.append(f"📂 Жанры: `{', '.join(genres_parsed)}`")

        # Добавляем новые жанры в систему
        existing_genres_lower = [g.lower() for g in data.get("genres", [])]
        for g in genres_parsed:
            if g.lower() not in existing_genres_lower:
                data["genres"].append(g)
                existing_genres_lower.append(g.lower())

    if новая_ссылка:
        games[found_index]["link"] = новая_ссылка
        changes.append(f"🔗 Ссылка обновлена")
    if новая_картинка:
        games[found_index]["image"] = новая_картинка
        changes.append(f"🖼️ Картинка обновлена")

    if not changes:
        await inter.response.send_message(
            embed=disnake.Embed(
                title="⚠️ Ничего не изменено",
                description="Вы не указали ни одного нового значения!",
                color=disnake.Color.yellow()
            ),
            ephemeral=True
        )
        return

    games[found_index]["edited_by"] = str(inter.author)
    data["games"] = games
    save_data(data)

    embed = disnake.Embed(
        title="✅ Режим изменён!",
        description=f"Режим **{old_game['name']}** успешно обновлён.",
        color=disnake.Color.green()
    )
    embed.add_field(name="📋 Изменения", value="\n".join(changes), inline=False)
    embed.set_footer(text=f"Изменил: {inter.author}")

    await inter.response.send_message(embed=embed, ephemeral=True)


@edit_game.error
async def edit_game_error(inter: disnake.ApplicationCommandInteraction, error):
    if isinstance(error, commands.MissingPermissions):
        await inter.response.send_message(
            embed=disnake.Embed(title="🚫 Нет доступа", description="Только для администраторов!", color=disnake.Color.red()),
            ephemeral=True
        )
    else:
        raise error


# ─────────────────────────── /удалить_режим (АДМИН) ───────────────────────────

@bot.slash_command(name="удалить_режим", description="🗑️ Удалить режим из базы (только для админов)")
@commands.has_permissions(administrator=True)
async def remove_game(
    inter: disnake.ApplicationCommandInteraction,
    название: str = commands.Param(description="Название режима для удаления", autocomplete=game_name_autocomplete),
):
    data = load_data()
    games = data.get("games", [])

    found_index = None
    for i, game in enumerate(games):
        if game["name"].lower() == название.lower():
            found_index = i
            break

    if found_index is None:
        await inter.response.send_message(
            embed=disnake.Embed(title="❌ Не найдено", description=f"Режим **{название}** не найден.", color=disnake.Color.red()),
            ephemeral=True
        )
        return

    removed = games.pop(found_index)
    data["games"] = games
    save_data(data)

    embed = disnake.Embed(
        title="🗑️ Режим удалён",
        description=f"Режим **{removed['name']}** успешно удалён из базы.",
        color=disnake.Color.orange()
    )
    embed.set_footer(text=f"Осталось режимов: {len(games)}")
    await inter.response.send_message(embed=embed, ephemeral=True)


@remove_game.error
async def remove_game_error(inter: disnake.ApplicationCommandInteraction, error):
    if isinstance(error, commands.MissingPermissions):
        await inter.response.send_message(
            embed=disnake.Embed(title="🚫 Нет доступа", description="Только для администраторов!", color=disnake.Color.red()),
            ephemeral=True
        )
    else:
        raise error


# ─────────────────────────── /установить_канал (АДМИН) ───────────────────────────

@bot.slash_command(name="установить_канал", description="⚙️ Установить канал для предложений игр (только для админов)")
@commands.has_permissions(administrator=True)
async def set_channel(
    inter: disnake.ApplicationCommandInteraction,
    канал: disnake.TextChannel = commands.Param(description="Закрытый канал для модерации предложений"),
):
    config = load_config()
    config["admin_channel_id"] = канал.id
    save_config(config)

    embed = disnake.Embed(
        title="✅ Канал установлен",
        description=f"Предложения игроков будут отправляться в {канал.mention}",
        color=disnake.Color.green()
    )
    await inter.response.send_message(embed=embed, ephemeral=True)


@set_channel.error
async def set_channel_error(inter: disnake.ApplicationCommandInteraction, error):
    if isinstance(error, commands.MissingPermissions):
        await inter.response.send_message(
            embed=disnake.Embed(title="🚫 Нет доступа", description="Только для администраторов!", color=disnake.Color.red()),
            ephemeral=True
        )
    else:
        raise error


# ─────────────────────────── Модальное окно для предложения ───────────────────────────

class SuggestModal(disnake.ui.Modal):
    def __init__(self):
        components = [
            disnake.ui.TextInput(
                label="Название режима",
                placeholder="Например: Doors, Arsenal, Brookhaven...",
                custom_id="name",
                style=disnake.TextInputStyle.short,
                max_length=100,
                required=True
            ),
            disnake.ui.TextInput(
                label="Описание режима",
                placeholder="Расскажи про режим, что интересного, как играть...",
                custom_id="description",
                style=disnake.TextInputStyle.paragraph,
                max_length=1000,
                required=True
            ),
            disnake.ui.TextInput(
                label="Жанры",
                placeholder="Через запятую: Хоррор, Друзья, Выживание...",
                custom_id="genres",
                style=disnake.TextInputStyle.short,
                max_length=200,
                required=True
            ),
            disnake.ui.TextInput(
                label="Ссылка на Roblox",
                placeholder="https://www.roblox.com/games/...",
                custom_id="link",
                style=disnake.TextInputStyle.short,
                max_length=300,
                required=True
            ),
            disnake.ui.TextInput(
                label="Ссылка на картинку (необязательно)",
                placeholder="https://example.com/image.png",
                custom_id="image",
                style=disnake.TextInputStyle.short,
                max_length=300,
                required=False
            ),
        ]
        super().__init__(title="🎮 Предложить режим", components=components, custom_id="suggest_modal")

    async def callback(self, inter: disnake.ModalInteraction):
        name = inter.text_values["name"].strip()
        description = inter.text_values["description"].strip()
        genres_raw = inter.text_values["genres"].strip()
        link = inter.text_values["link"].strip()
        image = inter.text_values["image"].strip()

        # Проверяем ссылку
        if "roblox.com" not in link.lower():
            await inter.response.send_message(
                embed=disnake.Embed(
                    title="❌ Неверная ссылка",
                    description="Ссылка должна вести на **Roblox**!\nПример: `https://www.roblox.com/games/123456/название`",
                    color=disnake.Color.red()
                ),
                ephemeral=True
            )
            return

        genres_parsed = [g.strip() for g in genres_raw.split(",") if g.strip()]

        # Строим эмбед предложения
        embed = disnake.Embed(
            title=f"🎮 {name}",
            description=description,
            color=disnake.Color.yellow()
        )

        if genres_parsed:
            genres_display = []
            for g in genres_parsed:
                emoji = GENRE_EMOJIS.get(g.lower().strip(), "🎯")
                genres_display.append(f"{emoji} {g}")
            embed.add_field(name="📂 Жанры", value=" • ".join(genres_display), inline=False)

        embed.add_field(name="🔗 Ссылка", value=link, inline=False)
        embed.add_field(name="👤 Предложил", value=f"{inter.author.mention} (`{inter.author}`)", inline=False)

        if image:
            embed.set_image(url=image)

        embed.set_footer(text=f"ID пользователя: {inter.author.id}")

        # Данные для кнопок передаём через view
        suggestion_data = {
            "name": name,
            "description": description,
            "genres": genres_parsed,
            "link": link,
            "image": image,
            "suggested_by": str(inter.author),
            "suggested_by_id": inter.author.id
        }

        # Отправляем в канал админов
        config = load_config()
        admin_channel_id = config.get("admin_channel_id")

        if not admin_channel_id:
            await inter.response.send_message(
                embed=disnake.Embed(
                    title="⚙️ Канал не настроен",
                    description="Администраторы ещё не настроили канал для предложений.\nСкажи им об этом!",
                    color=disnake.Color.orange()
                ),
                ephemeral=True
            )
            return

        admin_channel = bot.get_channel(admin_channel_id)
        if not admin_channel:
            await inter.response.send_message(
                embed=disnake.Embed(
                    title="❌ Ошибка",
                    description="Не удалось найти канал администраторов. Попроси их переустановить канал.",
                    color=disnake.Color.red()
                ),
                ephemeral=True
            )
            return

        view = ModerationView(suggestion_data)
        await admin_channel.send(
            content="📬 **Новое предложение режима!**",
            embed=embed,
            view=view
        )

        # Отвечаем пользователю
        await inter.response.send_message(
            embed=disnake.Embed(
                title="✅ Предложение отправлено!",
                description="Спасибо! Твоё предложение отправлено на проверку администраторам.\nЕсли режим понравится — он появится в боте!",
                color=disnake.Color.green()
            ),
            ephemeral=True
        )


# ─────────────────────────── Кнопки модерации ───────────────────────────

class ModerationView(disnake.ui.View):
    def __init__(self, suggestion_data: dict):
        super().__init__(timeout=None)
        self.suggestion_data = suggestion_data

        # Кнопка играть
        if suggestion_data.get("link"):
            self.add_item(disnake.ui.Button(
                label="🎮 Открыть в Roblox",
                url=suggestion_data["link"],
                style=disnake.ButtonStyle.link,
                row=0
            ))

    @disnake.ui.button(label="✅ Одобрить", style=disnake.ButtonStyle.success, emoji="✅", row=1)
    async def approve(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        data = load_data()

        new_game = {
            "name": self.suggestion_data["name"],
            "description": self.suggestion_data["description"],
            "genres": self.suggestion_data["genres"],
            "image": self.suggestion_data.get("image", ""),
            "link": self.suggestion_data.get("link", ""),
            "added_by": self.suggestion_data.get("suggested_by", "Неизвестно"),
            "added_by_id": self.suggestion_data.get("suggested_by_id", 0),
            "approved_by": str(inter.author)
        }

        data["games"].append(new_game)

        # Добавляем новые жанры
        existing_genres_lower = [g.lower() for g in data.get("genres", [])]
        for g in self.suggestion_data["genres"]:
            if g.lower() not in existing_genres_lower:
                data["genres"].append(g)
                existing_genres_lower.append(g.lower())

        save_data(data)

        # Обновляем эмбед — помечаем как одобренный
        original_embed = inter.message.embeds[0]
        approved_embed = disnake.Embed(
            title=original_embed.title,
            description=original_embed.description,
            color=disnake.Color.green()
        )
        for field in original_embed.fields:
            approved_embed.add_field(name=field.name, value=field.value, inline=field.inline)

        approved_embed.add_field(
            name="✅ Статус",
            value=f"**Одобрено** администратором {inter.author.mention}",
            inline=False
        )
        if original_embed.image:
            approved_embed.set_image(url=original_embed.image.url)
        approved_embed.set_footer(text=f"Одобрил: {inter.author} | Добавлено в базу!")

        # Отключаем кнопки
        for child in self.children:
            if isinstance(child, disnake.ui.Button) and not child.url:
                child.disabled = True

        await inter.response.edit_message(
            content="✅ **Предложение одобрено и добавлено в базу!**",
            embed=approved_embed,
            view=self
        )

        # Уведомляем пользователя если возможно
        try:
            suggested_by_id = self.suggestion_data.get("suggested_by_id")
            if suggested_by_id:
                user = await bot.fetch_user(suggested_by_id)
                notify_embed = disnake.Embed(
                    title="🎉 Твоё предложение одобрено!",
                    description=f"Режим **{self.suggestion_data['name']}** был одобрен и добавлен в бота!\nСпасибо за вклад! 🙌",
                    color=disnake.Color.green()
                )
                await user.send(embed=notify_embed)
        except Exception:
            pass

    @disnake.ui.button(label="❌ Отклонить", style=disnake.ButtonStyle.danger, emoji="❌", row=1)
    async def reject(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        # Показываем модалку для причины отклонения
        await inter.response.send_modal(RejectModal(self.suggestion_data, inter.message))


# ─────────────────────────── Модалка причины отклонения ───────────────────────────

class RejectModal(disnake.ui.Modal):
    def __init__(self, suggestion_data: dict, original_message: disnake.Message):
        self.suggestion_data = suggestion_data
        self.original_message = original_message
        components = [
            disnake.ui.TextInput(
                label="Причина отклонения",
                placeholder="Укажи причину (необязательно, но желательно)",
                custom_id="reason",
                style=disnake.TextInputStyle.paragraph,
                max_length=500,
                required=False
            )
        ]
        super().__init__(title="❌ Причина отклонения", components=components, custom_id="reject_modal")

    async def callback(self, inter: disnake.ModalInteraction):
        reason = inter.text_values["reason"].strip() or "Причина не указана"

        original_embed = self.original_message.embeds[0]
        rejected_embed = disnake.Embed(
            title=original_embed.title,
            description=original_embed.description,
            color=disnake.Color.red()
        )
        for field in original_embed.fields:
            rejected_embed.add_field(name=field.name, value=field.value, inline=field.inline)

        rejected_embed.add_field(
            name="❌ Статус",
            value=f"**Отклонено** администратором {inter.author.mention}\n**Причина:** {reason}",
            inline=False
        )
        if original_embed.image:
            rejected_embed.set_image(url=original_embed.image.url)
        rejected_embed.set_footer(text=f"Отклонил: {inter.author}")

        # Отключаем кнопки у оригинального сообщения
        disabled_view = disnake.ui.View()
        for child in self.original_message.components:
            for component in child.children:
                if isinstance(component, disnake.Button):
                    if component.url:
                        disabled_view.add_item(disnake.ui.Button(
                            label=component.label,
                            url=component.url,
                            style=disnake.ButtonStyle.link,
                            disabled=False
                        ))
                    else:
                        disabled_view.add_item(disnake.ui.Button(
                            label=component.label,
                            style=component.style,
                            disabled=True
                        ))

        await self.original_message.edit(
            content="❌ **Предложение отклонено.**",
            embed=rejected_embed,
            view=disabled_view
        )

        await inter.response.send_message(
            embed=disnake.Embed(
                title="✅ Готово",
                description="Предложение отклонено.",
                color=disnake.Color.green()
            ),
            ephemeral=True
        )

        # Уведомляем пользователя
        try:
            suggested_by_id = self.suggestion_data.get("suggested_by_id")
            if suggested_by_id:
                user = await bot.fetch_user(suggested_by_id)
                notify_embed = disnake.Embed(
                    title="😔 Твоё предложение отклонено",
                    description=f"Режим **{self.suggestion_data['name']}** не был добавлен.\n**Причина:** {reason}",
                    color=disnake.Color.red()
                )
                await user.send(embed=notify_embed)
        except Exception:
            pass


# ─────────────────────────── /предложить ───────────────────────────

@bot.slash_command(name="предложить", description="💡 Предложить новый Roblox режим для добавления в бота")
async def suggest(inter: disnake.ApplicationCommandInteraction):
    config = load_config()
    if not config.get("admin_channel_id"):
        await inter.response.send_message(
            embed=disnake.Embed(
                title="⚙️ Функция не настроена",
                description="Администраторы ещё не настроили систему предложений.\nСкажи им чтобы использовали `/установить_канал`!",
                color=disnake.Color.orange()
            ),
            ephemeral=True
        )
        return

    await inter.response.send_modal(SuggestModal())


# ─────────────────────────── /список_режимов ───────────────────────────

@bot.slash_command(name="список_режимов", description="📋 Показать все режимы в базе")
async def list_games(
    inter: disnake.ApplicationCommandInteraction,
    жанр: str = commands.Param(default=None, description="Фильтр по жанру", autocomplete=genre_autocomplete),
):
    data = load_data()
    games = data.get("games", [])

    if not games:
        await inter.response.send_message(
            embed=disnake.Embed(title="📋 Список режимов", description="База пуста!", color=disnake.Color.greyple()),
            ephemeral=True
        )
        return

    if жанр:
        games = [g for g in games if жанр.lower() in [gg.lower() for gg in g.get("genres", [])]]
        if not games:
            await inter.response.send_message(
                embed=disnake.Embed(title="📋 Список режимов", description=f"Нет режимов с жанром **{жанр}**.", color=disnake.Color.orange()),
                ephemeral=True
            )
            return

    pages = []
    per_page = 10
    for i in range(0, len(games), per_page):
        chunk = games[i:i + per_page]
        description_lines = []
        for j, game in enumerate(chunk, start=i + 1):
            genres_str = ", ".join(game.get("genres", [])) or "Без жанра"
            description_lines.append(f"**{j}.** {game['name']}\n┗ *{genres_str}*")

        embed = disnake.Embed(
            title="📋 Список режимов" + (f" (жанр: {жанр})" if жанр else ""),
            description="\n\n".join(description_lines),
            color=disnake.Color.blue()
        )
        embed.set_footer(text=f"Всего: {len(games)} | Страница {len(pages) + 1}/{(len(games) - 1) // per_page + 1}")
        pages.append(embed)

    if len(pages) == 1:
        await inter.response.send_message(embed=pages[0], ephemeral=True)
    else:
        view = PaginatorView(pages)
        await inter.response.send_message(embed=pages[0], view=view, ephemeral=True)


# ─────────────────────────── Пагинатор ───────────────────────────

class PaginatorView(disnake.ui.View):
    def __init__(self, pages: list):
        super().__init__(timeout=120)
        self.pages = pages
        self.current = 0

    @disnake.ui.button(label="◀️", style=disnake.ButtonStyle.secondary)
    async def prev_page(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        self.current = (self.current - 1) % len(self.pages)
        await inter.response.edit_message(embed=self.pages[self.current], view=self)

    @disnake.ui.button(label="▶️", style=disnake.ButtonStyle.secondary)
    async def next_page(self, button: disnake.ui.Button, inter: disnake.MessageInteraction):
        self.current = (self.current + 1) % len(self.pages)
        await inter.response.edit_message(embed=self.pages[self.current], view=self)


# ─────────────────────────── /добавить_жанр (АДМИН) ───────────────────────────

@bot.slash_command(name="добавить_жанр", description="🏷️ Добавить новый жанр в систему (только для админов)")
@commands.has_permissions(administrator=True)
async def add_genre(
    inter: disnake.ApplicationCommandInteraction,
    название: str = commands.Param(description="Название нового жанра"),
):
    data = load_data()
    genres = data.get("genres", [])

    if название.lower() in [g.lower() for g in genres]:
        await inter.response.send_message(
            embed=disnake.Embed(title="⚠️ Жанр уже существует", description=f"Жанр **{название}** уже есть!", color=disnake.Color.yellow()),
            ephemeral=True
        )
        return

    genres.append(название)
    data["genres"] = genres
    save_data(data)

    await inter.response.send_message(
        embed=disnake.Embed(
            title="✅ Жанр добавлен",
            description=f"Жанр **{название}** успешно добавлен!\nВсего жанров: {len(genres)}",
            color=disnake.Color.green()
        ),
        ephemeral=True
    )


@add_genre.error
async def add_genre_error(inter: disnake.ApplicationCommandInteraction, error):
    if isinstance(error, commands.MissingPermissions):
        await inter.response.send_message(
            embed=disnake.Embed(title="🚫 Нет доступа", description="Только для администраторов!", color=disnake.Color.red()),
            ephemeral=True
        )
    else:
        raise error


# ─────────────────────────── /жанры ───────────────────────────

@bot.slash_command(name="жанры", description="📂 Показать все доступные жанры")
async def list_genres(inter: disnake.ApplicationCommandInteraction):
    data = load_data()
    genres = data.get("genres", [])

    if not genres:
        await inter.response.send_message(
            embed=disnake.Embed(title="📂 Жанры", description="Список жанров пуст!", color=disnake.Color.greyple()),
            ephemeral=True
        )
        return

    games = data.get("games", [])
    genre_lines = []
    for g in sorted(genres):
        emoji = GENRE_EMOJIS.get(g.lower().strip(), "🎯")
        count = sum(1 for game in games if g.lower() in [gg.lower() for gg in game.get("genres", [])])
        genre_lines.append(f"{emoji} **{g}** — {count} режим(ов)")

    embed = disnake.Embed(title="📂 Доступные жанры", description="\n".join(genre_lines), color=disnake.Color.purple())
    embed.set_footer(text=f"Всего жанров: {len(genres)}")
    await inter.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────── /инфо_режим ───────────────────────────

@bot.slash_command(name="инфо_режим", description="🔍 Подробная информация о конкретном режиме")
async def game_info(
    inter: disnake.ApplicationCommandInteraction,
    название: str = commands.Param(description="Название режима", autocomplete=game_name_autocomplete),
):
    data = load_data()
    games = data.get("games", [])

    found = None
    for game in games:
        if game["name"].lower() == название.lower():
            found = game
            break

    if not found:
        await inter.response.send_message(
            embed=disnake.Embed(title="❌ Не найдено", description=f"Режим **{название}** не найден.", color=disnake.Color.red()),
            ephemeral=True
        )
        return

    embed = build_game_embed(found)

    if found.get("added_by"):
        embed.add_field(name="👤 Добавил", value=found["added_by"], inline=True)
    if found.get("approved_by"):
        embed.add_field(name="✅ Одобрил", value=found["approved_by"], inline=True)

    view = disnake.ui.View()
    link = found.get("link", "")
    if link:
        view.add_item(disnake.ui.Button(label="🎮 Играть в Roblox", url=link, style=disnake.ButtonStyle.link))

    await inter.response.send_message(embed=embed, view=view if link else disnake.utils.MISSING)


# ─────────────────────────── /помощь ───────────────────────────

@bot.slash_command(name="помощь", description="❓ Показать все команды бота")
async def help_command(inter: disnake.ApplicationCommandInteraction):
    embed = disnake.Embed(
        title="📖 Команды бота Roblox Рандомайзер",
        description="Вот все доступные команды:",
        color=disnake.Color.from_rgb(0, 162, 255)
    )
    embed.add_field(name="🎲 `/удиви`", value="Случайный режим с фильтрацией по жанрам (до 5)", inline=False)
    embed.add_field(name="💡 `/предложить`", value="Предложить режим на рассмотрение администраторам", inline=False)
    embed.add_field(name="📋 `/список_режимов`", value="Все режимы в базе с фильтром по жанру", inline=False)
    embed.add_field(name="🔍 `/инфо_режим`", value="Подробная информация о режиме", inline=False)
    embed.add_field(name="📂 `/жанры`", value="Все доступные жанры и количество режимов", inline=False)
    embed.add_field(
        name="🔧 Для администраторов",
        value="➕ `/добавить_режим` — добавить режим\n"
              "✏️ `/изменить_режим` — изменить режим\n"
              "🗑️ `/удалить_режим` — удалить режим\n"
              "🏷️ `/добавить_жанр` — добавить жанр\n"
              "⚙️ `/установить_канал` — канал для предложений",
        inline=False
    )
    embed.set_footer(text="🎮 Roblox Рандомайзер | Удивляй друзей новыми режимами!")
    await inter.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────── Запуск ───────────────────────────

token = os.getenv("BOT_TOKEN")
if not token:
    print("❌ ОШИБКА: Токен не найден! Создайте файл .env с BOT_TOKEN=ваш_токен")
else:
    bot.run(token)