"""Hesap makinesi. Dil modelleri hesapta yanılır; işlemi bu eklenti yapar, sonuç kesindir."""
import ast
import operator
import re

from cirak.eklenti import Eklenti

e = Eklenti("hesap", "Hesap makinesi", "Dört işlem, yüzde ve üs. Dil modeli tahmin etmez, gerçekten hesaplar.",
            ornekler=["125 çarpı 48 kaç?", "2400'ün yüzde 18'i kaç?", "15 bölü 4 kaç eder?"])

ISLEM = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}
SOZ = [(r"\s*(?:çarpı|kere|kez)\s*", "*"), (r"\s*bölü\s*", "/"), (r"\s*artı\s*", "+"), (r"\s*eksi\s*", "-"), (r"[x×]", "*"), (r"÷", "/")]
SAYI = r"\d+(?:\.\d{3})*(?:,\d+)?"


def _sayi(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def _hesapla(n) -> float:
    if isinstance(n, ast.Expression):
        return _hesapla(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in ISLEM:
        return ISLEM[type(n.op)](_hesapla(n.left), _hesapla(n.right))
    if isinstance(n, ast.UnaryOp) and type(n.op) in ISLEM:
        return ISLEM[type(n.op)](_hesapla(n.operand))
    raise ValueError


def yaz(x: float) -> str:
    s = f"{round(x, 6):,.6f}".rstrip("0").rstrip(".")
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


@e.kalip(rf"({SAYI})\S*\s+yüzde\s+({SAYI})|yüzde\s+({SAYI})\S*\s+({SAYI})")
def yuzde(m):
    if re.search(r"indirim|zam|fazla|eksi", m.string):
        return None
    if not m[1]:
        return None  # "yüzde 20 100" belirsiz
    return f"{yaz(_sayi(m[1]) * _sayi(m[2]) / 100)} eder."


@e.kalip(rf"^(?:\w+,? )?({SAYI}(?:\s*(?:çarpı|kere|kez|bölü|artı|eksi|[-+*/x×÷])\s*{SAYI})+)\s*(?:kaç|ne|eder|=|\?|$)")
def islem(m):
    s = re.sub(SAYI, lambda k: repr(_sayi(k[0])), m[1])
    for a, b in SOZ:
        s = re.sub(a, b, s)
    try:
        return f"{yaz(_hesapla(ast.parse(s, mode='eval')))} eder."
    except ZeroDivisionError:
        return "Sıfıra bölünmez."
    except (ValueError, SyntaxError, OverflowError):
        return None
