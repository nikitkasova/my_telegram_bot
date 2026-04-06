import asyncio
import logging
from datetime import timedelta

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message, ChatPermissions

# ==============================

# ТОКЕН БОТА

# ==============================

BOT_TOKEN = “8574174287:AAGBQdko0QpRZSxb6J8PXVd1AYcz0GlgLwQ”

# ==============================

# WHITELIST — только эти юзеры могут использовать команды

# ==============================

ALLOWED_USERS = {2007585386, 5705359189}
ALLOWED_USERNAMES = {“Nikitasova01”, “MrDakplease”}

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ─────────────────────────────────────────────

# Проверки

# ─────────────────────────────────────────────

def is_allowed(message: Message) -> bool:
“”“Проверяет, есть ли пользователь в вайтлисте. Анонимные админы разрешены.”””
# Анонимный админ (sender_chat = группа/канал)
if message.sender_chat:
return True
if not message.from_user:
return False
if message.from_user.id in ALLOWED_USERS:
return True
if message.from_user.username and message.from_user.username in ALLOWED_USERNAMES:
return True
return False

# ─────────────────────────────────────────────

# Вспомогательные функции

# ─────────────────────────────────────────────

def parse_args(text: str):
parts = text.strip().split(maxsplit=3)
if len(parts) < 3:
return None
target = parts[0].lstrip(”@”)
try:
amount = int(parts[1])
except ValueError:
return None
unit = parts[2].lower()
if unit in (“ч”, “h”, “час”, “часов”):
seconds = amount * 3600
elif unit in (“м”, “m”, “мин”, “минут”):
seconds = amount * 60
else:
return None
reason = parts[3] if len(parts) > 3 else “не указана”
return target, seconds, reason

def parse_target_only(text: str):
return text.strip().lstrip(”@”) or None

async def resolve_target(chat_id: int, target: str, reply_message: Message = None):
if reply_message:
u = reply_message.from_user
if u:
return u.id, u.username or str(u.id)
if not target:
return None, None
if target.lstrip(”-”).isdigit():
user_id = int(target)
try:
member = await bot.get_chat_member(chat_id, user_id)
name = member.user.username or str(user_id)
return user_id, name
except Exception:
return user_id, str(user_id)
try:
member = await bot.get_chat_member(chat_id, f”@{target}”)
return member.user.id, target
except Exception:
return None, target

def format_display(name: str) -> str:
return f”@{name}” if not name.lstrip(’-’).isdigit() else f”id{name}”

def format_duration(seconds: int) -> str:
if seconds >= 3600:
return f”{seconds // 3600} ч”
return f”{seconds // 60} м”

async def parse_mute_ban_args(message: Message):
args_text = message.text.partition(” “)[2].strip()
if message.reply_to_message:
parts = args_text.split(maxsplit=2)
if len(parts) < 2:
return None, None, None, None
try:
amount = int(parts[0])
except ValueError:
return None, None, None, None
unit = parts[1].lower()
if unit in (“ч”, “h”, “час”, “часов”):
seconds = amount * 3600
elif unit in (“м”, “m”, “мин”, “минут”):
seconds = amount * 60
else:
return None, None, None, None
reason = parts[2] if len(parts) > 2 else “не указана”
user_id, name = await resolve_target(message.chat.id, None, message.reply_to_message)
else:
parsed = parse_args(args_text)
if not parsed:
return None, None, None, None
target, seconds, reason = parsed
user_id, name = await resolve_target(message.chat.id, target)
return user_id, name, seconds, reason

# ─────────────────────────────────────────────

# /id

# ─────────────────────────────────────────────

@dp.message(Command(“id”))
async def cmd_id(message: Message):
if not is_allowed(message):
return
if message.reply_to_message:
u = message.reply_to_message.from_user
if u:
name = f”@{u.username}” if u.username else u.full_name
await message.reply(f”👤 {name}\n🆔 ID: <code>{u.id}</code>”, parse_mode=“HTML”)
else:
await message.reply(“❌ Не удалось получить данные пользователя.”)
else:
if message.from_user:
u = message.from_user
name = f”@{u.username}” if u.username else u.full_name
await message.reply(f”👤 Твой ID:\n🆔 <code>{u.id}</code>”, parse_mode=“HTML”)
else:
await message.reply(“❌ Ты анонимный админ — ID недоступен.”)

# ─────────────────────────────────────────────

# /mute

# ─────────────────────────────────────────────

@dp.message(Command(“mute”))
async def cmd_mute(message: Message):
if not is_allowed(message):
return
user_id, name, seconds, reason = await parse_mute_ban_args(message)
if seconds is None:
return await message.reply(
“⚠️ Использование:\n”
“• /mute @ник 30 м причина\n”
“• /mute 123456789 30 м причина\n”
“• Ответить на сообщение: /mute 30 м причина”
)
if not user_id:
return await message.reply(“❌ Пользователь не найден.\n💡 Укажи числовой ID или ответь на его сообщение.”)
until = message.date + timedelta(seconds=seconds)
no_perms = ChatPermissions(
can_send_messages=False,
can_send_media_messages=False,
can_send_polls=False,
can_send_other_messages=False,
can_add_web_page_previews=False,
)
try:
await bot.restrict_chat_member(chat_id=message.chat.id, user_id=user_id, permissions=no_perms, until_date=until)
await message.reply(
f”🔇 <b>{format_display(name)}</b> замьючен на <b>{format_duration(seconds)}</b>\n📌 Причина: {reason}”,
parse_mode=“HTML”,
)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /ban

# ─────────────────────────────────────────────

@dp.message(Command(“ban”))
async def cmd_ban(message: Message):
if not is_allowed(message):
return
user_id, name, seconds, reason = await parse_mute_ban_args(message)
if seconds is None:
return await message.reply(
“⚠️ Использование:\n”
“• /ban @ник 24 ч причина\n”
“• /ban 123456789 24 ч причина\n”
“• Ответить на сообщение: /ban 24 ч причина”
)
if not user_id:
return await message.reply(“❌ Пользователь не найден.\n💡 Укажи числовой ID или ответь на его сообщение.”)
until = message.date + timedelta(seconds=seconds)
try:
await bot.ban_chat_member(chat_id=message.chat.id, user_id=user_id, until_date=until)
await message.reply(
f”🔨 <b>{format_display(name)}</b> забанен на <b>{format_duration(seconds)}</b>\n📌 Причина: {reason}”,
parse_mode=“HTML”,
)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /unmute

# ─────────────────────────────────────────────

@dp.message(Command(“unmute”))
async def cmd_unmute(message: Message):
if not is_allowed(message):
return
args_text = message.text.partition(” “)[2].strip()
target = parse_target_only(args_text)
user_id, name = await resolve_target(message.chat.id, target, message.reply_to_message)
if not user_id:
return await message.reply(“❌ Пользователь не найден.\n💡 Укажи ID: /unmute 123456789\nили ответь на сообщение.”)
full_perms = ChatPermissions(
can_send_messages=True,
can_send_media_messages=True,
can_send_polls=True,
can_send_other_messages=True,
can_add_web_page_previews=True,
)
try:
await bot.restrict_chat_member(chat_id=message.chat.id, user_id=user_id, permissions=full_perms)
await message.reply(f”🔊 <b>{format_display(name)}</b> размьючен.”, parse_mode=“HTML”)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /unban

# ─────────────────────────────────────────────

@dp.message(Command(“unban”))
async def cmd_unban(message: Message):
if not is_allowed(message):
return
args_text = message.text.partition(” “)[2].strip()
target = parse_target_only(args_text)
user_id, name = await resolve_target(message.chat.id, target, message.reply_to_message)
if not user_id:
return await message.reply(“❌ Пользователь не найден.\n💡 Укажи ID: /unban 123456789\nили ответь на сообщение.”)
try:
await bot.unban_chat_member(chat_id=message.chat.id, user_id=user_id, only_if_banned=True)
await message.reply(f”✅ <b>{format_display(name)}</b> разбанен.”, parse_mode=“HTML”)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /kick

# ─────────────────────────────────────────────

@dp.message(Command(“kick”))
async def cmd_kick(message: Message):
if not is_allowed(message):
return
args_text = message.text.partition(” “)[2].strip()
if message.reply_to_message:
user_id, name = await resolve_target(message.chat.id, None, message.reply_to_message)
reason = args_text or “не указана”
else:
parts = args_text.split(maxsplit=1)
if not parts:
return await message.reply(“⚠️ Использование:\n• /kick @ник [причина]\n• Ответить на сообщение: /kick [причина]”)
target = parts[0].lstrip(”@”)
reason = parts[1] if len(parts) > 1 else “не указана”
user_id, name = await resolve_target(message.chat.id, target)
if not user_id:
return await message.reply(“❌ Пользователь не найден.\n💡 Укажи числовой ID или ответь на его сообщение.”)
try:
await bot.ban_chat_member(chat_id=message.chat.id, user_id=user_id)
await bot.unban_chat_member(chat_id=message.chat.id, user_id=user_id, only_if_banned=True)
await message.reply(
f”👢 <b>{format_display(name)}</b> кикнут.\n📌 Причина: {reason}”,
parse_mode=“HTML”,
)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /warn

# ─────────────────────────────────────────────

@dp.message(Command(“warn”))
async def cmd_warn(message: Message):
if not is_allowed(message):
return
args_text = message.text.partition(” “)[2].strip()
if message.reply_to_message:
u = message.reply_to_message.from_user
if u:
user_id = u.id
name = u.username or str(u.id)
else:
return await message.reply(“❌ Не удалось получить данные пользователя.”)
reason = args_text or “не указана”
else:
parts = args_text.split(maxsplit=1)
if not parts:
return await message.reply(“⚠️ Использование:\n• /warn @ник [причина]\n• Ответить на сообщение: /warn [причина]”)
target = parts[0].lstrip(”@”)
reason = parts[1] if len(parts) > 1 else “не указана”
user_id, name = await resolve_target(message.chat.id, target)
if not user_id:
return await message.reply(“❌ Пользователь не найден.”)
await message.reply(
f”⚠️ <b>{format_display(name)}</b>, ты получил предупреждение!\n📌 Причина: {reason}”,
parse_mode=“HTML”,
)

# ─────────────────────────────────────────────

# /ro

# ─────────────────────────────────────────────

@dp.message(Command(“ro”))
async def cmd_ro(message: Message):
if not is_allowed(message):
return
user_id, name, seconds, reason = await parse_mute_ban_args(message)
if seconds is None:
args_text = message.text.partition(” “)[2].strip()
if message.reply_to_message:
user_id, name = await resolve_target(message.chat.id, None, message.reply_to_message)
reason = args_text or “не указана”
seconds = 0
else:
parts = args_text.split(maxsplit=1)
if not parts:
return await message.reply(“⚠️ Использование:\n• /ro @ник [время] [причина]\n• Ответить на сообщение: /ro [время] [причина]”)
target = parts[0].lstrip(”@”)
reason = parts[1] if len(parts) > 1 else “не указана”
user_id, name = await resolve_target(message.chat.id, target)
seconds = 0
if not user_id:
return await message.reply(“❌ Пользователь не найден.”)
no_send = ChatPermissions(
can_send_messages=False,
can_send_media_messages=False,
can_send_polls=False,
can_send_other_messages=False,
can_add_web_page_previews=False,
)
kwargs = dict(chat_id=message.chat.id, user_id=user_id, permissions=no_send)
if seconds:
kwargs[“until_date”] = message.date + timedelta(seconds=seconds)
try:
await bot.restrict_chat_member(**kwargs)
duration_text = f”на {format_duration(seconds)}” if seconds else “навсегда”
await message.reply(
f”🚫 <b>{format_display(name)}</b> переведён в режим чтения {duration_text}\n📌 Причина: {reason}”,
parse_mode=“HTML”,
)
except Exception as e:
await message.reply(f”❌ Ошибка: {e}”)

# ─────────────────────────────────────────────

# /help

# ─────────────────────────────────────────────

@dp.message(Command(“help”))
async def cmd_help(message: Message):
if not is_allowed(message):
return
await message.reply(
“📋 <b>Список команд:</b>\n\n”
“🔇 <b>/mute</b> @ник 30 м [причина] — замьютить\n”
“🔊 <b>/unmute</b> @ник — размьютить\n”
“🔨 <b>/ban</b> @ник 24 ч [причина] — забанить\n”
“✅ <b>/unban</b> @ник — разбанить\n”
“👢 <b>/kick</b> @ник [причина] — кикнуть\n”
“⚠️ <b>/warn</b> @ник [причина] — предупреждение\n”
“🚫 <b>/ro</b> @ник [30 м] [причина] — только чтение\n”
“🆔 <b>/id</b> — узнать ID (или ответить на сообщение)\n\n”
“💡 Вместо @ник можно использовать числовой ID\n”
“💡 Все команды работают через ответ на сообщение”,
parse_mode=“HTML”,
)

# ─────────────────────────────────────────────

# Запуск

# ─────────────────────────────────────────────

async def main():
await dp.start_polling(bot)

if **name** == “**main**”:
asyncio.run(main())
