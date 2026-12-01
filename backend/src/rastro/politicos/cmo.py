"""Leitura da pesquisa de emendas ao PLOA da CMO, publicada pela Câmara (ADR-0027).

Fonte: https://www.camara.leg.br/orcamento-da-uniao/loa/emendas (fases "Emendas
Apresentadas", relatorias e autógrafo). Não há arquivo de dados abertos com todas as
emendas (resposta da CMO, 01/12/2026); a leitura é por autor, página a página.

Plano do Fabio de 01/12/2026 (ADR-0027), até a resposta da CMO sobre o reuso e o parecer
jurídico:

- só leitura em memória: nada vai para o banco, para o arquivo bruto nem para disco;
- a leitura não roda em produção (Replit nem Actions) e nada é publicado;
- pausa mínima entre requisições (`PAUSA_MINIMA`), que a configuração não desliga, e
  cliente genérico (User-Agent do projeto), sem e-mail.

A chave da emenda é ano + código do autor na CMO (4) + número (4), a mesma do "Código da
Emenda" do Portal da Transparência (`transparencia.py`).
"""

import re
import time
from dataclasses import dataclass
from decimal import Decimal
from html.parser import HTMLParser

import httpx

from rastro.config import get_settings

BASE = "https://www.camara.leg.br/orcamento-da-uniao/loa"
URL_PESQUISA = f"{BASE}/emendas"
URL_RESULTADO = f"{BASE}/emendas-loa__resultado"
PAUSA_MINIMA = 1.0  # segundos entre o início de duas requisições (decisão do Fabio, 01/12)
LINHAS_POR_PAGINA = 20
MAX_PAGINAS = 50  # trava contra laço: 50 páginas são 1.000 linhas de um só autor

CAMPOS = ("Emenda", "Título/Subtítulo", "GND", "MA", "RP", "Fonte", "Valor")


class FormatoInesperado(ValueError):
    """A página não tem o formato esperado; a leitura do autor ou da fase para."""


@dataclass(frozen=True)
class Linha:
    """Uma linha da pesquisa: uma emenda pode ter várias (uma por GND)."""

    ano: int
    cod_autor: str
    numero: str
    autor: str  # cabeçalho do grupo, como a página traz ("Nome - PARTIDO / UF")
    programatica: str
    titulo: str
    gnd: str
    ma: str
    rp: str
    fonte: str
    valor: Decimal

    @property
    def codigo_emenda(self) -> str:
        return f"{self.ano}{self.cod_autor}{self.numero}"


@dataclass(frozen=True)
class Pagina:
    inicio: int
    fim: int
    total: int  # total de linhas anunciado pela pesquisa (não de emendas)
    linhas: list[Linha]


def valor(texto: str) -> Decimal:
    t = texto.strip()
    if not re.fullmatch(r"\d{1,3}(\.\d{3})*,\d{2}", t):
        raise FormatoInesperado("valor fora do formato 1.234,56")
    return Decimal(t.replace(".", "").replace(",", "."))


class _Tabela(HTMLParser):
    """Lê o total anunciado, os cabeçalhos de autor e as células pelo atributo data-th."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.linhas: list[tuple[str, dict[str, str]]] = []
        self.anuncio = ""
        self._autor = ""
        self._em: str | None = None  # "anuncio", "autor" ou o data-th da célula
        self._texto: list[str] = []
        self._linha: dict[str, str] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "p" and "busca-info__resultado" in classes:
            self._abrir("anuncio")
        elif tag == "th" and "table__subhead-cell" in classes:
            self._abrir("autor")
        elif tag == "tr" and "g-table__row" in classes:
            self._linha = {}
        elif tag == "td" and self._linha is not None and a.get("data-th") in CAMPOS:
            self._abrir(a["data-th"])

    def handle_endtag(self, tag):
        if self._em is not None and tag in ("p", "th", "td"):
            texto = " ".join(" ".join(self._texto).split())
            if self._em == "anuncio":
                self.anuncio = texto
            elif self._em == "autor":
                self._autor = texto
            elif self._linha is not None:
                self._linha[self._em] = texto
            self._em = None
        elif tag == "tr" and self._linha is not None:
            if self._linha:
                self.linhas.append((self._autor, self._linha))
            self._linha = None

    def handle_data(self, data):
        if self._em is not None:
            self._texto.append(data)

    def _abrir(self, onde: str):
        self._em = onde
        self._texto = []


def ler_pagina(html: str, ano: int) -> Pagina:
    """Uma página de resultado da pesquisa, em memória."""
    p = _Tabela()
    p.feed(html)
    p.close()
    m = re.search(r"Exibindo resultados de (\d+) a (\d+) de (\d+) encontrados", p.anuncio)
    if not m:
        raise FormatoInesperado("total de resultados não encontrado")
    inicio, fim, total = map(int, m.groups())
    linhas = []
    for autor, c in p.linhas:
        if set(c) != set(CAMPOS):
            raise FormatoInesperado("linha sem todas as colunas esperadas")
        cod = re.fullmatch(r"(\d{4})(\d{4})", c["Emenda"])
        if not cod:
            raise FormatoInesperado("código da emenda fora do formato autor (4) + número (4)")
        programatica, _, titulo = c["Título/Subtítulo"].partition(" - ")
        linhas.append(
            Linha(
                ano=ano,
                cod_autor=cod[1],
                numero=cod[2],
                autor=autor,
                programatica=programatica.strip(),
                titulo=titulo.strip(),
                gnd=c["GND"],
                ma=c["MA"],
                rp=c["RP"],
                fonte=c["Fonte"],
                valor=valor(c["Valor"]),
            )
        )
    if len(linhas) != fim - inicio + 1:
        raise FormatoInesperado("número de linhas diferente do intervalo anunciado")
    return Pagina(inicio, fim, total, linhas)


def emendas(linhas: list[Linha]) -> dict[str, dict]:
    """{codigo_emenda: {autor, linhas, valor}}: as linhas (uma por GND) somadas por emenda."""
    saida: dict[str, dict] = {}
    for x in linhas:
        e = saida.setdefault(x.codigo_emenda, {"autor": x.autor, "linhas": 0, "valor": Decimal(0)})
        e["linhas"] += 1
        e["valor"] += x.valor
    return saida


def novo_cliente() -> httpx.Client:
    """Cliente só de leitura: sem arquivo bruto, com pausa mínima e User-Agent genérico."""
    s = get_settings()
    if "@" in s.user_agent:
        raise ValueError("o User-Agent da leitura da CMO não pode trazer e-mail")
    ultima = [0.0]

    def pausa(_request: httpx.Request) -> None:
        espera = ultima[0] + PAUSA_MINIMA - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        ultima[0] = time.monotonic()

    return httpx.Client(
        timeout=s.http_timeout,
        headers={"User-Agent": s.user_agent},
        follow_redirects=True,
        event_hooks={"request": [pausa]},
    )


def cod_pl(client: httpx.Client, ano: int) -> int:
    """Código do projeto de lei orçamentária do ano na pesquisa (ex.: 2027 → 203)."""
    r = client.get(URL_PESQUISA, params={"ano": ano})
    r.raise_for_status()
    m = re.search(rf"value={ano}\|\|(\d+)", r.text)
    if not m:
        raise FormatoInesperado(f"ano {ano} não encontrado na pesquisa")
    return int(m[1])


def _json(client: httpx.Client, caminho: str, params: dict) -> list[dict]:
    r = client.get(f"{BASE}/emendas-loa/{caminho}", params=params)
    r.raise_for_status()
    dados = r.json()
    if not isinstance(dados, list):
        raise FormatoInesperado(f"{caminho}: resposta não é uma lista")
    return dados


def momentos(client: httpx.Client, ano: int) -> list[dict]:
    """Fases da tramitação publicadas para o ano ({numMomento, desMomento})."""
    return _json(client, "momentos", {"ano": ano})


def autores(client: httpx.Client, codigo_pl: int, num_momento: int) -> list[dict]:
    """Autores com emendas na fase ({codAutor, nomAbrevAutor})."""
    return _json(client, "autores", {"codPL": codigo_pl, "numMomento": num_momento})


def ler_autor(
    client: httpx.Client, ano: int, codigo_pl: int, num_momento: int, cod_autor: str
) -> list[Linha]:
    """Todas as linhas de um autor numa fase, seguindo a paginação até o total anunciado."""
    linhas: list[Linha] = []
    for pagina in range(1, MAX_PAGINAS + 1):
        r = client.get(
            URL_RESULTADO,
            params={
                "ano": ano,
                "codPL": codigo_pl,
                "numMomento": num_momento,
                "autor": cod_autor,
                "pagina": pagina,
            },
        )
        r.raise_for_status()
        p = ler_pagina(r.text, ano)
        if p.inicio != len(linhas) + 1:
            raise FormatoInesperado("página fora da sequência")
        linhas += p.linhas
        if p.fim >= p.total:
            break
    else:
        raise FormatoInesperado("mais páginas que o limite")
    if len(linhas) != p.total:
        raise FormatoInesperado("linhas lidas diferentes do total anunciado")
    if {x.cod_autor for x in linhas} != {cod_autor}:
        raise FormatoInesperado("linha de outro autor no resultado")
    return linhas
