import discord
from discord.ext import commands
import requests
import asyncio
import a2s
print(a2s.__file__)
import time


intents = discord.Intents.default()
client = discord.Client(intents=intents)
intents.message_content = True
intents.messages = True

bot = commands.Bot(command_prefix= "/" , help_command=None, intents=intents)

PANEL_URL = "https://panel.zxo-community.com/"
API_KEY = "ptlc_QdJz4ITMMH0RPmmwenrULYHUQuip9slQIB51BIpkYY0"
SERVER_ID = "1405022172463890594"
GUILD_ID = 1405022172463890594

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "Application/vnd.pterodactyl.v1+json",
    "Content-Type": "application/json"
}

@bot.event
async def on_ready():
    print(f"En linea {bot.user}")

###################Info del servidor###############################

@bot.command()
async def ip(ctx, ip: str, puerto: int = 27015):
    address = (ip, puerto)
    try:
        # Medir tiempo para aproximar ping
        start_time = time.time()
        info = a2s.info(address)
        players = a2s.players(address)
        ping = int((time.time() - start_time) * 1000)  # ms

        # Crear embed con info del servidor
        embed = discord.Embed(
            title=f"🎮 Servidor CS 1.6 - {info.server_name}",
            description=f"IP: `{ip}:{puerto}`",
            color=discord.Color.green()
        )
        embed.add_field(name="🗺️ Mapa", value=info.map_name, inline=True)
        embed.add_field(name="👥 Jugadores", value=f"{info.player_count}/{info.max_players}", inline=True)

        # Listado de jugadores conectados (máx 500 caracteres)
        if players:
            lista = "\n".join([p.name for p in players if p.name])[:500]
            embed.add_field(name="🔹 Jugadores en línea", value=lista or "Nadie conectado 😢", inline=False)
        else:
            embed.add_field(name="🔹 Jugadores en línea", value="Nadie conectado 😢", inline=False)

        await ctx.send(embed=embed)

    except a2s.BufferExhaustedError:
        await ctx.send("❌ No se pudo leer toda la información del servidor. Intenta de nuevo.")
    except Exception as e:
        await ctx.send(f"❌ No se pudo consultar el servidor: {e}")



#######################Eliminar mensajes###############################

@bot.command()
@commands.has_permissions(kick_members=True)  # Solo usuarios con permiso
async def eliminar(ctx, cantidad: int):
    if cantidad < 1:
        await ctx.send("⚠️ Debes especificar un número válido (mayor a 0).")
        return

    # +1 para eliminar también el mensaje del comando
    borrados = await ctx.channel.purge(limit=cantidad + 1)
    await ctx.send(f"🗑️ Se eliminaron {len(borrados)-1} mensajes.", delete_after=5)

# Manejo de error si el usuario no tiene permisos
@eliminar.error
async def eliminar_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ No tienes permisos para usar este comando.")



###########################menu copia no borrar###################################
class Menu(discord.ui.View):
    def __init__(self):
        super().__init__()
        self.value = None


        self.value=False
        self.stop()

@bot.command()
@commands.has_permissions(kick_members=True)
async def menu1(ctx):

        view = Menu()
        view.add_item(discord.ui.Button(label="Realizar compra", style=discord.ButtonStyle.link, url="https://discord.com/channels/@me/1371615503663108187"))
        await ctx.send("", view=view)

@bot.command()
@commands.has_permissions(kick_members=True)
async def menu2(ctx):

        view = Menu()
        view.add_item(discord.ui.Button(label="Solicitar desban", style=discord.ButtonStyle.link, url="https://discord.com/channels/1386835139790901471/1386835817418457278"))
        await ctx.send("", view=view)

#####################################Status server#################################################################

def get_servers():
    url = f"{PANEL_URL}/api/client"
    r = requests.get(url, headers=headers)
    if r.status_code != 200:
        return []
    return r.json().get("data", [])

def server_action(server_id, action):
    url = f"{PANEL_URL}/api/client/servers/{server_id}/power"
    payload = {"signal": action}
    r = requests.post(url, headers=headers, json=payload)
    return r.status_code == 204  # 204 = OK

def only_guild():
    async def predicate(ctx):
        return ctx.guild and ctx.guild.id == GUILD_ID
    return commands.check(predicate)


@bot.command()
@commands.has_permissions(ban_members=True)
async def servers(ctx):
    servers = get_servers()
    if not servers:
        await ctx.send("⚠️ No se encontraron servidores.")
        return

    msg = "**📋 Servidores disponibles:**\n"
    for s in servers:
        name = s["attributes"]["name"]
        identifier = s["attributes"]["identifier"]
        msg += f"➡️ {name} (`{identifier}`)\n"

    await ctx.send(msg)

@bot.command()
async def estado(ctx, server_id: str = None):
    # ✅ Verificación del servidor
    if ctx.guild is None or ctx.guild.id != GUILD_ID:
        await ctx.send("❌ Este comando solo puede usarse en el servidor autorizado.")
        return

    if not server_id:
        await ctx.send("⚠️ Uso: `/estado IDENTIFIER`")
        return

    # Obtener nombre del servidor
    servers = get_servers()
    server_name = next((s["attributes"]["name"] for s in servers if s["attributes"]["identifier"] == server_id), server_id)

    # Obtener recursos
    url = f"{PANEL_URL}/api/client/servers/{server_id}/resources"
    r = requests.get(url, headers=headers)
    if r.status_code != 200:
        await ctx.send(f"❌ Error {r.status_code}:\n```{r.text}```")
        return

    data = r.json()
    if "attributes" not in data:
        await ctx.send(f"⚠️ Respuesta inesperada:\n```{data}```")
        return

    state = data["attributes"]["current_state"]
    cpu = data["attributes"]["resources"]["cpu_absolute"]
    ram = data["attributes"]["resources"]["memory_bytes"] // 1024 // 1024

# -------- Obtener IP y puerto --------
    url_info = f"{PANEL_URL}/api/client/servers/{server_id}"
    r_info = requests.get(url_info, headers=headers)
    if r_info.status_code == 200:
        info = r_info.json()
        allocs = info["attributes"]["relationships"]["allocations"]["data"]
        default_alloc = next((a for a in allocs if a["attributes"]["is_default"]), allocs[0])
        ip = default_alloc["attributes"]["ip"]
        port = default_alloc["attributes"]["port"]
    else:
        ip, port = "Desconocida", "?"


    embed = discord.Embed(
        title=f"📡 Estado del servidor {server_name}",
        color=discord.Color.green() if state == "running" else discord.Color.red()
    )
    embed.add_field(name="Estado", value=state.capitalize(), inline=False)
    embed.add_field(name="CPU", value=f"{cpu}%", inline=True)
    embed.add_field(name="RAM", value=f"{ram} MB", inline=True)
    embed.add_field(name="Dirección", value=f"{ip}:{port}", inline=False)
    embed.set_footer(text=f"Nombre del servidor: {server_name}")

    # Crear vista de botones
    class ServerControl(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=60)

        # Solo administradores pueden usar los botones
        async def interaction_check(self, interaction: discord.Interaction) -> bool:
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message(
                    "❌ Solo administradores pueden usar estos botones.", ephemeral=True
                )
                return False
            return True

        @discord.ui.button(label="Iniciar", style=discord.ButtonStyle.green)
        async def start(self, interaction: discord.Interaction, button: discord.ui.Button):
            if server_action(server_id, "start"):
                await interaction.response.send_message(f"✅ {interaction.user.mention} inició el servidor **{server_name}**.")
            else:
                await interaction.response.send_message(f"❌ Error al iniciar {server_name}.")

        @discord.ui.button(label="Detener", style=discord.ButtonStyle.red)
        async def stop(self, interaction: discord.Interaction, button: discord.ui.Button):
            if server_action(server_id, "stop"):
                await interaction.response.send_message(f"🛑 {interaction.user.mention} detuvo el servidor **{server_name}**.")
            else:
                await interaction.response.send_message(f"❌ Error al detener {server_name}.")

        @discord.ui.button(label="Reiniciar", style=discord.ButtonStyle.blurple)
        async def restart(self, interaction: discord.Interaction, button: discord.ui.Button):
            if server_action(server_id, "restart"):
                await interaction.response.send_message(f"🔄 {interaction.user.mention} reinició el servidor **{server_name}**.")
            else:
                await interaction.response.send_message(f"❌ Error al reiniciar {server_name}.")

    view = ServerControl()
    await ctx.send(embed=embed, view=view)  # ✅ Mensaje visible para todos

bot.run("MTMzODMzNTAwMDAwNDY2MTMyOA.Gshbao.IDXoO8sbdIyM9Xkm30mS_enqLW3K8R5fnJrU0s")
