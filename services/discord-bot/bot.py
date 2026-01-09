import os
import random
import discord
from discord.ext import commands
from dice import roll  # ← наш кастомный кубик
from typing import Optional
from phrases_loader import JOIN_PHRASES, LEAVE_PHRASES, CRITICAL


TOKEN = os.getenv('DISCORD_TOKEN')

# Включаем все необходимые интенты
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True  # ← критически важно для отслеживания голосовых событий
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)


@bot.event
async def on_ready():
    print(f'{bot.user} подключился к Discord!')

# Утилита: найти текстовый канал
def find_text_channel(guild: discord.Guild) -> Optional[discord.TextChannel]:
    for channel in guild.text_channels:
        if 'бот' in channel.name.lower() or 'bot' in channel.name.lower():
            if channel.permissions_for(guild.me).send_messages:
                return channel
    return next((ch for ch in guild.text_channels if ch.permissions_for(guild.me).send_messages), None)

# Утилита: подсчёт реальных пользователей
def count_real_members(vc) -> int:
    return len([m for m in vc.members if not m.bot]) if vc else 0

@bot.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return

    guild = member.guild
    text_channel = find_text_channel(guild)
    if not text_channel:
        return

    # Бросаем кубик — можно менять тип: d4, d20 и т.д.
    dice = roll(sides=8) 

    # === Вход в голосовой ===
    if after.channel and before.channel != after.channel:
        current = count_real_members(after.channel)
        if current >= 2:
            # Вариант 1: КРИТ — заменяем поведение
            if dice.is_critical and CRITICAL:
                message = random.choice(CRITICAL).format(user=member.display_name)
                message += f" 🎲 {dice.result}"
            # Вариант 2: обычное поведение
            else:
                message = random.choice(JOIN_PHRASES).format(user=member.display_name)
            
            await text_channel.send(message)
    
    # === Выход из голосового ===
    elif before.channel and before.channel != after.channel:
        was_users = count_real_members(before.channel) + 1
        if was_users >= 2:
            if dice.is_critical and CRITICAL:
                message = random.choice(CRITICAL).format(user=member.display_name)
                message += f" 🎲 {dice.result}"
            else:
                message = random.choice(LEAVE_PHRASES).format(user=member.display_name)
            
            await text_channel.send(message)

# Пример: команда с кубиком
@bot.command(name='roll')
async def cmd_roll(ctx, sides: int = 8):
    """Бросить кубик: !roll 20"""
    if sides < 2 or sides > 1000:
        await ctx.send("Кубик должен быть от d2 до d1000")
        return
    dice = roll(sides)
    await ctx.send(f"{ctx.author.display_name} бросает {dice}")


bot.run(TOKEN)