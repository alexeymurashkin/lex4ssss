import os
from pathlib import Path
from dotenv import load_dotenv
import mwclient, wikitextparser as wtp
from openai import OpenAI
import sys, os

HOST = "ru.wikipedia.org"
PATH = "/w/"
TEMPERATURE = 0.2
MAX_SOURCE_CHARS = 40_000
OUT_DIR = Path("out")

SYSTEM = (
    "Ты редактор русской Википедии. По теме «{title}» подготовь краткий конспект "
    "в вики-разметке MediaWiki с базовыми разделами:\n"
    "== Введение ==\n== Ключевые идеи ==\n== Основные факты/этапы ==\n"
    "== Мини-словарик ==\n== Зачем это важно ==\n== См. также ==\n"
    "Используй только базовую разметку (==, *, '''жирный'''); без шаблонов и внешних ссылок. "
    "Текст — сжатый, объёмом около пары экранов. Верни результат как чистую вики-разметку."
)

def load_client() -> OpenAI:
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Нет OPENAI_API_KEY в .env")
    return OpenAI(api_key=key)

def fetch_wikitext(title: str) -> str:
    site = mwclient.Site(("https", HOST), path=PATH)
    text = site.Pages[title].text()
    return wtp.parse(text).string

def simplify(title: str, wikitext: str, client: OpenAI) -> str:
    snippet = wikitext[:MAX_SOURCE_CHARS]
    system = SYSTEM.format(title=title)
    user = f"Сделай короткий конспект по теме «{title}». Материал ниже:\n\n{snippet}"
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    resp = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        temperature=TEMPERATURE
    )
    content = (resp.choices[0].message.content or "").strip()
    # if len(content) < 200:
    #     raise RuntimeError("Слишком короткий ответ.")
    return content



def save_file(title: str, wikimarkup: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    safe = title.strip().replace("/", "_").replace("\\", "_")

    wiki_path = OUT_DIR / f"draft_{safe}.wiki"
    wiki_path.write_text(wikimarkup, encoding="utf-8")

    md_path = OUT_DIR / f"draft_{safe}.md"
    md_path.write_text(wikimarkup, encoding="utf-8")

    print("DEBUG save_file: wrote", wiki_path, "and", md_path)
    return wiki_path



if __name__ == "__main__":
    print("RUNNING:", __file__)
    print("CWD:", os.getcwd())
    
    article = "Митоз"
    print("Загружаю wikitext…"); src = fetch_wikitext(article)
    print("Готовлю конспект…"); client = load_client(); draft = simplify(article, src, client)
    print("Сохраняю файл…"); out = save_file(article, draft)
    print("Готово:", out.resolve())
