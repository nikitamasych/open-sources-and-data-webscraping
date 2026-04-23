import os
import requests
from bs4 import BeautifulSoup
from fpdf import FPDF
import urllib.parse

urls = [
    "https://index.minfin.com.ua/ua/markets/fuel/",
    "https://auto.ria.com/uk/toplivo/",
    "https://bank.gov.ua/en/open-data/api-dev"
]

def fetch_robots(url):
    p = urllib.parse.urlparse(url)
    r_url = f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        return r_url, requests.get(r_url, headers=headers, timeout=5).text[:350] + "\n..."
    except Exception:
        return r_url, "Помилка завантаження\n"

def build_dom(element, depth=0):
    if depth > 3 or getattr(element, 'name', None) is None:
        return ""

    tag_desc = element.name
    if element.get('id'):
        tag_desc += f" id=\"{element.get('id')}\""
    elif element.get('class'):
        tag_desc += f" class=\"{' '.join(element.get('class')[:2])}\""

    indent = "    " * depth
    tree = f"{indent}<{tag_desc}>\n"

    if element.name not in ['script', 'style', 'noscript', 'svg', 'path']:
        for child in getattr(element, 'children', []):
            tree += build_dom(child, depth + 1)
    return tree

class PDF(FPDF):
    def header(self):
        self.set_font("TimesNewRoman", "I", 10)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, "Лабораторна робота №2 - Аналіз вебресурсів", align="R")
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font("TimesNewRoman", "I", 10)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f"Сторінка {self.page_no()}", align="C")

    def section_title(self, title):
        self.ln(5)
        self.set_font("TimesNewRomanBold", "", 14)
        self.set_text_color(41, 128, 185)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(2)

pdf = PDF()
pdf.set_auto_page_break(auto=True, margin=15)

font_regular = "/System/Library/Fonts/Supplemental/Times New Roman.ttf"
font_bold = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"
font_italic = "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"

if not all(os.path.exists(f) for f in [font_regular, font_bold, font_italic]):
    exit("Помилка: не знайдено системні шрифти Times New Roman на Mac.")

pdf.add_font("TimesNewRoman", "", font_regular)
pdf.add_font("TimesNewRomanBold", "", font_bold)
pdf.add_font("TimesNewRoman", "I", font_italic)

pdf.add_page()

pdf.set_font("TimesNewRomanBold", "", 18)
pdf.cell(0, 15, "Звіт з лабораторної роботи № 2", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("TimesNewRoman", "", 12)
pdf.cell(0, 8, "Аналіз структури вебресурсів і доступності даних", align="C", new_x="LMARGIN", new_y="NEXT")
pdf.ln(10)

pdf.section_title("1. Аналіз robots.txt")

for u in urls:
    ru, rt = fetch_robots(u)
    pdf.set_font("TimesNewRomanBold", "", 11)
    pdf.cell(20, 6, "Джерело: ")
    pdf.set_font("TimesNewRoman", "", 11)
    pdf.set_text_color(0, 0, 255)
    pdf.cell(0, 6, u, link=u, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    pdf.set_font("TimesNewRomanBold", "", 11)
    pdf.cell(25, 6, "Robots.txt: ")
    pdf.set_font("TimesNewRoman", "", 11)
    pdf.set_text_color(0, 0, 255)
    pdf.cell(0, 6, ru, link=ru, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    pdf.ln(2)
    pdf.set_font("Courier", "", 9)
    pdf.set_fill_color(245, 245, 245)
    pdf.multi_cell(0, 5, rt.strip(), fill=True, border=1)
    pdf.ln(5)

pdf.add_page()
pdf.section_title("2. Візуалізація структури DOM (Minfin)")

pdf.set_font("TimesNewRoman", "", 11)
pdf.multi_cell(0, 6, "У базовому дереві залишено лише важливі структурні елементи до 3-го рівня вкладеності з їх id або класами. Скрипти приховані для кращої читабельності.")
pdf.ln(3)

try:
    headers = {'User-Agent': 'Mozilla/5.0'}
    resp = requests.get(urls[0], headers=headers, timeout=5)
    soup = BeautifulSoup(resp.text, 'html.parser')
    dom_text = build_dom(soup.body)[:4000] + "\n..."
except Exception:
    dom_text = "Помилка побудови DOM"

pdf.set_font("Courier", "", 9)
pdf.set_fill_color(240, 248, 255)
pdf.multi_cell(0, 5, dom_text, fill=True, border=1)
pdf.ln(5)

pdf.section_title("3. Висновок")
pdf.set_font("TimesNewRoman", "", 11)

conclusion = (
    "Аналіз показує різний рівень доступності даних для автоматизованого збору:\n\n"
    "• Національний банк України надає відкрите офіційне API, що є найкращим "
    "та найзручнішим способом отримання структурованих даних (JSON/XML). "
    "Це гарантує швидкий, стабільний та легальний доступ.\n\n"
    "• Комерційні ресурси (Minfin та Auto.RIA) мають обмеження в robots.txt, "
    "які забороняють автоматичні запити до певних розділів. Додатково портали "
    "використовують активний захист від ботів (наприклад, Cloudflare).\n\n"
    "• Збір даних шляхом парсингу DOM-дерева є набагато складнішим: вимагає "
    "пошуку специфічних CSS-селекторів та суворого дотримання пауз між запитами."
)
pdf.multi_cell(0, 6, conclusion)

pdf.output("Відкриті джерела та вебскрейпінг даних | АСД | Масич | Lab 2.pdf")
