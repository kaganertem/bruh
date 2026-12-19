import discord
from discord.ext import commands, tasks
import feedparser
from config import TOKEN

# Botun mesajları alabilmesi için bir intents nesnesi oluşturun
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
# '!' öneki ile komutlar için bir bot nesnesi oluşturun
bot = commands.Bot(command_prefix='!', intents=intents)

# Abonelikleri ve haberleri saklamak için sözlükler
subscriptions = {}
news_cache = {}

# Önceden tanımlı RSS kaynak URL'si
RSS_FEEDS = {
    "bbc": "https://feeds.bbci.co.uk/turkce/rss.xml",
    "trt": "https://www.trthaber.com/xml_files.php",
    "dw": "https://rss.dw.com/xml/rss-tur-all",
    "voa": "https://www.voaturkce.com/api/epiqq",
    "aa": "https://www.aa.com.tr/tr/rss/default?cat=guncel",
    "ntv": "https://www.ntv.com.tr/son-dakika.rss",
    "cnnturk": "https://www.cnnturk.com/feed/rss/all/news",
    "sozcu": "https://www.sozcu.com.tr/feeds-son-dakika.xml",
    "cumhuriyet": "https://www.cumhuriyet.com.tr/rss/son_dakika.xml",
    "euronews": "https://tr.euronews.com/rss",
}


# RSS kaynağından haber almak için fonksiyon
def get_news(feed_url):
    feed = feedparser.parse(feed_url)
    return [{'title': entry.title, 'link': entry.link} for entry in feed.entries]

# Önceden tanımlanmış bir kaynaktan haberleri göstermek için komut
@bot.command()
async def news(ctx, source="all"):
    source = source.lower()
    if source == "all":
        news_by_source = {
            source_name: get_news(feed_url)[:5]
            for source_name, feed_url in RSS_FEEDS.items()
        }
    elif source in RSS_FEEDS:
        news_by_source = {source: get_news(RSS_FEEDS[source])[:5]}
    else:
        available_sources = ", ".join(RSS_FEEDS)
        await ctx.send(f"Geçersiz kaynak. Kullanılabilecek kaynaklar: {available_sources}")
        return

    if not any(news_by_source.values()):
        await ctx.send("Belirtilen kaynaktan haberler alınamadı.")
        return

    for source_name, news in news_by_source.items():
        if not news:
            continue
        response = f"**{source_name.upper()}**\n" + "\n".join(
            f"{entry['title']} - {entry['link']}" for entry in news
        )
        await ctx.send(response)

# Anahtar kelimeyle bildirimlere abone olmak için komut
@bot.command()
async def subscribe(ctx, keyword):
    user_id = ctx.author.id
    if user_id not in subscriptions:
        subscriptions[user_id] = []
    if keyword not in subscriptions[user_id]:
        subscriptions[user_id].append(keyword)
        await ctx.send(f"Anahtar kelime için bildirimlere abone oldunuz: {keyword}")
    else:
        await ctx.send(f"Zaten şu anahtar kelime için bildirimlere abonesiniz: {keyword}")

# Anahtar kelimeyle bildirim aboneliğinden çıkmak için komut
@bot.command()
async def unsubscribe(ctx, keyword):
    user_id = ctx.author.id
    if user_id in subscriptions and keyword in subscriptions[user_id]:
        subscriptions[user_id].remove(keyword)
        await ctx.send(f"Anahtar kelime için bildirim aboneliğiniz kaldırıldı: {keyword}")
    else:
        await ctx.send(f"Bu anahtar kelime için bildirimlere abone değilsiniz: {keyword}")

# Mevcut abonelikleri göstermek için komut
@bot.command()
async def notifications(ctx):
    user_id = ctx.author.id
    if user_id in subscriptions and subscriptions[user_id]:
        response = "Aşağıdaki anahtar kelimelere abonesiniz:\n" + "\n".join(subscriptions[user_id])
    else:
        response = "Hiçbir anahtar kelimeye abone değilsiniz."
    await ctx.send(response)

# Tüm abonelikler için en son haberleri göstermek için komut
@bot.command()
async def latest(ctx):
    user_id = ctx.author.id
    if user_id in subscriptions and subscriptions[user_id]:
        user_news = []
        for keyword in subscriptions[user_id]:
            if keyword in news_cache:
                user_news.extend(news_cache[keyword])
        response = "\n".join([f"{entry['title']} - {entry['link']}" for entry in user_news[:5]])
        if response:
            await ctx.send(response)
        else:
            await ctx.send("Abonelikleriniz için haber bulunamadı.")
    else:
        await ctx.send("Abonelikleriniz için haber bulunamadı.")

# Her 10 dakikada bir haberleri güncelleyen arka plan görevi
@tasks.loop(minutes=10)
async def update_news():
    news = []
    for feed_url in RSS_FEEDS.values():
        news.extend(get_news(feed_url))

    for entry in news:
        for keywords in subscriptions.values():
            for keyword in keywords:
                if keyword.lower() in entry['title'].lower():
                    if keyword not in news_cache:
                        news_cache[keyword] = []
                    if entry not in news_cache[keyword]:
                        news_cache[keyword].append(entry)

# Mevcut komutlar hakkında bilgi görüntülemek için komut
@bot.command()
async def info(ctx):
    response = (
        "Mevcut komutlar:\n"
        "!news [kaynak] - Kaynaktan en son haberleri gösterir. Kaynak belirtilmezse tüm kaynaklar kullanılır.\n"
        "!subscribe <anahtar kelime> - Bir anahtar kelime için bildirimlere abone olun.\n"
        "!unsubscribe <anahtar kelime> - Bir anahtar kelime için abonelikten çıkın.\n"
        "!notifications - Mevcut aboneliklerinizi gösterir.\n"
        "!latest - Tüm abonelikleriniz için en son haberleri gösterir.\n"
        "!info - Bu yardım bilgilerini görüntüler."
    )
    await ctx.send(response)

# Bot başladığında arka plan görevini başlat
@bot.event
async def on_ready():
    update_news.start()
    print(f'{bot.user} olarak giriş yapıldı.')

# Botu config.py'den alınan token ile çalıştır
bot.run(TOKEN)
