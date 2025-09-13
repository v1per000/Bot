import discord
from discord.ext import commands
from discord import app_commands, Interaction, Embed, Color, ui
import random
import os
import sys
import psutil
import platform
import asyncio

TOKEN = "MTQxMTMxMTMxOTIzMTIzNDA3OA.Gp4zTY.UbRMEfxNaCUNHN-4isViyf6U1Z_KaGEvjf4U6k"
OPERATOR_ID = 1410602847489359975

open_cases = {}

intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


class Soporte(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="soporte", description="Abrir un ticket de soporte con NovaX")
    @app_commands.describe(problema="Explica brevemente tu problema")
    async def soporte(self, interaction: discord.Interaction, problema: str):
        if interaction.guild is not None:
            return await interaction.response.send_message(
                "❌ Este comando solo se puede usar en MD con el bot.", ephemeral=True
            )

        user = interaction.user
        case_id = random.randint(10000, 99999)
        open_cases[case_id] = {"user": user, "messages": []}
        open_cases[case_id]["messages"].append(("🙋", problema))

        operator = await self.bot.fetch_user(OPERATOR_ID)
        if operator:
            historial = "\n".join([f"{emoji} | {msg}" for emoji, msg in open_cases[case_id]["messages"]])
            embed = discord.Embed(
                title=f"📩 Nuevo Caso de Soporte | ID: {case_id}",
                description=f"**Usuario:** {user} ({user.id})\n\nHistorial:\n{historial}",
                color=discord.Color.blue()
            )
            await operator.send(embed=embed)

        await interaction.response.send_message(
            embed=discord.Embed(
                title=f"📂 Caso abierto | ID: {case_id}",
                description="✅ Tu caso ha sido creado. Escribe aquí y tus mensajes se enviarán al operador.",
                color=discord.Color.purple()
            )
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild or message.author == self.bot.user:
            return

        # Mensajes del usuario
        for case_id, case in open_cases.items():
            if message.author == case["user"]:
                case["messages"].append(("🙋", message.content))
                operator = await self.bot.fetch_user(OPERATOR_ID)
                if operator:
                    embed = discord.Embed(
                        title=f"📩 Mensaje de usuario | Caso {case_id}",
                        description=message.content,
                        color=discord.Color.orange()
                    )
                    await operator.send(embed=embed)
                return

        # Mensajes del operador
        if message.author.id == OPERATOR_ID and message.reference and message.reference.resolved:
            ref_msg = message.reference.resolved
            if ref_msg.embeds:
                embed = ref_msg.embeds[0]
                if "Caso" in embed.title:
                    try:
                        case_id = int(embed.title.split("Caso")[-1].strip())
                    except:
                        return
                    if case_id in open_cases:
                        user = open_cases[case_id]["user"]
                        respuesta = message.content
                        open_cases[case_id]["messages"].append(("👨‍💻", respuesta))
                        await user.send(
                            embed=discord.Embed(
                                title="👨‍💻 Operador",
                                description=respuesta,
                                color=discord.Color.green()
                            )
                        )

    @app_commands.command(name="cerrar", description="Cerrar un caso de soporte")
    @app_commands.describe(id="ID del caso a cerrar")
    async def cerrar(self, interaction: discord.Interaction, id: int):
        if interaction.user.id != OPERATOR_ID:
            return await interaction.response.send_message(
                "❌ Solo el operador puede cerrar casos.", ephemeral=True
            )
        if id not in open_cases:
            return await interaction.response.send_message(
                "❌ Ese ID no existe o ya fue cerrado.", ephemeral=True
            )
        del open_cases[id]
        await interaction.response.send_message(
            f"✅ Caso {id} cerrado correctamente.", ephemeral=True
        )


@bot.tree.command(name="crear_factura", description="[ADMIN] Crear una factura para un servicio de host")
@app_commands.describe(
    servicio1="Servicio a facturar",
    precio1="Precio del servicio 1 (en €)",
    servicio2="Segundo servicio a facturar",
    precio2="Precio del servicio 2 (en €)",
    servicio3="Tercer servicio a facturar",
    precio3="Precio del servicio 3 (en €)"
)
async def crear_factura(
    interaction: Interaction,
    servicio1: str, precio1: str,
    servicio2: str = None, precio2: str = None,
    servicio3: str = None, precio3: str = None
):
    if interaction.user.id != OPERATOR_ID:
        return await interaction.response.send_message(
            "❌ Solo **ShadeX** puede crear una factura.", ephemeral=True
        )

    precios = []
    embed = Embed(title="🧾 Factura", color=0xFFFFFF)

    embed.add_field(name=servicio1, value=f"**Precio:** {precio1} €", inline=False)
    try: precios.append(float(precio1))
    except: pass

    if servicio2 and precio2:
        embed.add_field(name=servicio2, value=f"**Precio:** {precio2} €", inline=False)
        try: precios.append(float(precio2))
        except: pass

    if servicio3 and precio3:
        embed.add_field(name=servicio3, value=f"**Precio:** {precio3} €", inline=False)
        try: precios.append(float(precio3))
        except: pass

    total = sum(precios)
    embed.add_field(name="💰 Total", value=f"**{total:.2f} €**", inline=False)

    class PagarBtn(ui.View):
        def __init__(self):
            super().__init__()
            url = "https://paypal.me/CeferinoGarcia435"
            self.add_item(ui.Button(label="Pagar con PayPal", url=url, style=discord.ButtonStyle.link))

    await interaction.response.send_message(embed=embed, view=PagarBtn())
    
@bot.tree.command(name="restart", description="[ADMIN] Reiniciar el bot")
async def restart(interaction: Interaction):
    if interaction.user.id != OPERATOR_ID:
        return await interaction.response.send_message("❌ Solo el operador puede reiniciar el bot.", ephemeral=True)

    await interaction.response.send_message("♻️ Reiniciando el bot...", ephemeral=True)
    os.execv(sys.executable, [sys.executable] + sys.argv)


@bot.tree.command(name="status", description="Mostrar estado del bot y del sistema")
async def status(interaction: discord.Interaction):
    ram = psutil.virtual_memory()
    ram_total = ram.total / (1024 ** 3)
    ram_usada = ram.used / (1024 ** 3)

    cpu_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count()

    disco = psutil.disk_usage('/')
    disco_total = disco.total / (1024 ** 3)
    disco_usado = disco.used / (1024 ** 3)

    net_io = psutil.net_io_counters()
    subida = net_io.bytes_sent / (1024 ** 2)
    bajada = net_io.bytes_recv / (1024 ** 2)

    embed = discord.Embed(title="Bot Status", color=discord.Color.blue())
    embed.add_field(name="RAM", value=f"{ram_usada:.2f} / {ram_total:.2f} GB", inline=False)
    embed.add_field(name="CPU", value=f"{cpu_percent}% usado ({cpu_count} cores)", inline=False)
    embed.add_field(name="Disco", value=f"{disco_usado:.2f} / {disco_total:.2f} GB", inline=False)
    embed.add_field(name="Internet", value=f"Subida: {subida:.2f} MB\nBajada: {bajada:.2f} MB", inline=False)
    embed.add_field(name="Sistema", value=f"{platform.system()} {platform.release()}", inline=False)

    await interaction.response.send_message(embed=embed)
    
@bot.tree.command(name="create_server", description="[OPERATOR] Crear un servidor virtual")
@app_commands.describe(
    ram="Cantidad de RAM",
    disk="Espacio en disco",
    gbps="Velocidad de red",
    cpu="Procesador",
    location="Ubicación del servidor",
    usuario="Usuario de la clave",
    contrasena="Contraseña de la clave",
    id_user="ID de Discord del usuario que recibirá las claves"
)
async def create_server(
    interaction: Interaction,
    ram: str,
    disk: str,
    gbps: str,
    cpu: str,
    location: str,
    usuario: str,
    contrasena: str,
    id_user: str
):
    if interaction.user.id != OPERATOR_ID:
        return await interaction.response.send_message(
            "No tienes permisos para usar este comando.", ephemeral=True
        )

    embed = Embed(title="📩 | Servidor Activado", color=0xFFFFFF)
    embed.add_field(name="-------------Especificaciones Tecnicas------------", value=ram, inline=False)
    embed.add_field(name="💾 RAM", value=ram, inline=False)
    embed.add_field(name="🗄️ Disco", value=disk, inline=False)
    embed.add_field(name="🌐 Gbps", value=gbps, inline=False)
    embed.add_field(name="🖥️ CPU", value=cpu, inline=False)
    embed.add_field(name="📍 Localización", value=location, inline=False)
    embed.add_field(name="-------------Claves de Acceso------------",
                    value=f"👤 Usuario: {usuario}\n🔑 Contraseña: {contrasena}", inline=False)

    await interaction.response.send_message(embed=embed, ephemeral=True)

    try:
        user = await bot.fetch_user(int(id_user))
        if user:
            await user.send(embed=embed)
    except:
        await interaction.followup.send("No se pudo enviar el DM al usuario.", ephemeral=True)

@bot.event
async def on_ready():
    await bot.add_cog(Soporte(bot))
    await bot.tree.sync()
    print(f"Bot conectado como {bot.user}")


bot.run(TOKEN)