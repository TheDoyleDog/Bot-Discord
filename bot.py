import discord
from discord.ext import commands
import json
import os
import re
from dotenv import load_dotenv

load_dotenv()
# --- CONFIGURACIÓN ---
# Palabras que el bot va a contar (puedes añadir más aquí)
PALABRAS_A_CONTAR = ["nigga", "nigger"]
# Archivo donde se guardarán los datos
ARCHIVO_DATOS = "conteos.json"
# Prefijo para los comandos (ej: !top, !mispalabras)
PREFIX = "!"
# Intentos (permisos) necesarios
intents = discord.Intents.default()
intents.message_content = True # Necesario para leer mensajes
bot = commands.Bot(command_prefix=PREFIX, intents=intents)
# --- FUNCIONES DE DATOS ---
def cargar_datos():
    if not os.path.exists(ARCHIVO_DATOS):
        return {}
    try:
        with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}
def guardar_datos(datos):
    with open(ARCHIVO_DATOS, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=4)
# --- EVENTOS ---
@bot.event
async def on_ready():
    print(f'Bot conectado como {bot.user}')
    print(f'Contando palabras: {", ".join(PALABRAS_A_CONTAR)}')
@bot.event
async def on_message(message):
    # Ignorar mensajes del propio bot
    if message.author == bot.user:
        return
    # Procesar comandos primero
    await bot.process_commands(message)
    # Contar palabras
    if not message.guild:
        return

    contenido = message.content.lower()
    datos = cargar_datos()
    guild_id = str(message.guild.id)
    user_id = str(message.author.id)
    user_name = str(message.author) # Guardamos el nombre para mostrarlo en el top
    cambios = False
    
    # Asegurar que el servidor existe en los datos
    if guild_id not in datos:
        datos[guild_id] = {}

    # Asegurar que el usuario existe en los datos del servidor
    if user_id not in datos[guild_id]:
        datos[guild_id][user_id] = {"name": user_name, "counts": {}}
    
    # Actualizar nombre por si cambió
    datos[guild_id][user_id]["name"] = user_name
    
    for palabra in PALABRAS_A_CONTAR:
        # Usamos regex para buscar la palabra exacta y evitar falsos positivos
        if re.search(r'\b' + re.escape(palabra) + r'\b', contenido):
            count = len(re.findall(r'\b' + re.escape(palabra) + r'\b', contenido))
            if count > 0:
                current_count = datos[guild_id][user_id]["counts"].get(palabra, 0)
                datos[guild_id][user_id]["counts"][palabra] = current_count + count
                cambios = True
                print(f"Contado '{palabra}' x{count} para {user_name} en {message.guild.name}")
    
    if cambios:
        guardar_datos(datos)
# --- COMANDOS ---
@bot.command(name="nwordcounter", aliases=["me", "yo"])
async def mis_palabras(ctx):
    """Muestra cuántas veces has dicho las palabras rastreadas."""
    datos = cargar_datos()
    if not ctx.guild:
        await ctx.send("Este comando solo funciona en servidores.")
        return

    guild_id = str(ctx.guild.id)
    user_id = str(ctx.author.id)
    
    if guild_id not in datos or user_id not in datos[guild_id] or not datos[guild_id][user_id]["counts"]:
        await ctx.send(f"{ctx.author.mention}, aún no has dicho la nword.")
        return
    counts = datos[guild_id][user_id]["counts"]
    
    # Sumar todas las palabras
    total = sum(counts.values())
    
    await ctx.send(f"**{ctx.author.display_name}** ha dicho la Nword **{total}** veces")
@bot.command(name="top")
async def top_server(ctx):
    """Muestra el top de usuarios. Uso: !top"""
    datos = cargar_datos()
    
    if not ctx.guild:
        await ctx.send("Este comando solo funciona en servidores.")
        return

    guild_id = str(ctx.guild.id)
    
    if guild_id not in datos:
        await ctx.send("Aún no hay datos registrados en este servidor.")
        return
        
    server_data = datos[guild_id]
    
    # Top global (suma de todas las palabras)
    ranking = []
    for uid, data in server_data.items():
        total = sum(data["counts"].values())
        if total > 0:
            ranking.append((data["name"], total))
    
    ranking.sort(key=lambda x: x[1], reverse=True)
    if not ranking:
        await ctx.send("Nadie ha dicho ninguna palabra rastreada todavía en este servidor.")
        return
    mensaje = f"🏆 **Top Nword Sayers**\n"
    for i, (name, count) in enumerate(ranking[:10], 1):
        mensaje += f"{i}. **{name}**: {count}\n"
    await ctx.send(mensaje)
@bot.command(name="nwords")
async def lista_palabras(ctx):
    """Muestra la lista de palabras que el bot está contando."""
    await ctx.send(f"📝 **Nwords**: {', '.join(PALABRAS_A_CONTAR)}")
# --- EJECUCIÓN ---
if __name__ == "__main__":
    # IMPORTANTE: Reemplaza 'TU_TOKEN_AQUI' con tu token real o usa una variable de entorno
    TOKEN = os.getenv("DISCORD_TOKEN")
    
    if not TOKEN:
        print("ERROR: No se encontró el token. Asegúrate de configurar la variable de entorno DISCORD_TOKEN o ponerlo directamente en el código (no recomendado para compartir).")
        # Para pruebas locales puedes descomentar la siguiente línea y poner tu token:
        # TOKEN = "TU_TOKEN_REAL_AQUI"
    
    if TOKEN:
        bot.run(TOKEN)
