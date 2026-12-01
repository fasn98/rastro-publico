"""Leitura da pesquisa de emendas da CMO (ADR-0027, plano de 01/12/2026).

ESTRUTURA SINTÉTICA, NÃO DADO. Por decisão do Fabio (01/12/2026), enquanto a CMO não
responder sobre o reuso, nenhuma resposta da pesquisa entra no repositório. Os testes do
CI usam só a estrutura HTML mínima da página de resultado: as mesmas classes, atributos
`data-th` e o texto "Exibindo resultados de X a Y de N encontrados". Autor, códigos,
programática e valores abaixo são marcadores de estrutura ("AUTOR DE ESTRUTURA",
"PROGRAMATICA", 1,00…). Não são emendas, não vêm de nenhuma fonte e não devem ser lidos
como dado. Quando a CMO confirmar o reuso, eles dão lugar a fixtures reais com FONTE.md
(URL, data e SHA-256), em PR próprio.

A leitura real é testada em `test_cmo_rede.py`, com a pesquisa ao vivo, fora do CI.
"""

from decimal import Decimal

import httpx
import pytest
import respx

from rastro.politicos import cmo

AUTOR = "AUTOR DE ESTRUTURA - SIGLA / UF"  # marcador de estrutura, não é pessoa


def _linha(codigo: str, titulo: str, gnd: str, valor: str) -> str:
    return f"""
    <tr class='g-table__row'>
      <td class='g-table__link g-table__cell' data-th='Emenda'><a href='#'> {codigo} </a></td>
      <td class='g-table__cell' data-th='Título/Subtítulo'> {titulo} </td>
      <td class='g-table__cell text-align-right' data-th='GND'>{gnd}</td>
      <td class='g-table__cell text-align-right' data-th='MA'>90</td>
      <td class='g-table__cell text-align-right' data-th='RP'>6</td>
      <td class='g-table__cell text-align-right' data-th='Fonte'> 1000 </td>
      <td class='g-table__cell text-align-right' data-th='Valor'> {valor} </td>
    </tr>"""


def _pagina(inicio: int, fim: int, total: int, linhas: list[str]) -> str:
    """Estrutura mínima da página de resultado (sem nenhum dado real)."""
    return f"""<html><body>
    <p class="busca-info__resultado busca-info__resultado--informado esquerda">
        Exibindo resultados de {inicio} a {fim} de {total} encontrados </p>
    <table class="g-table print"><tbody class="g-table__body">
      <tr class='table__subhead'>
        <th class="table__subhead-cell background-color-th" colspan='7'> {AUTOR} </th>
      </tr>
      {"".join(linhas)}
    </tbody></table></body></html>"""


def test_le_as_colunas_pelo_data_th_e_a_chave_da_emenda():
    html = _pagina(
        1,
        3,
        3,
        [
            _linha("99990001", "PROGRAMATICA.A - TITULO DE ESTRUTURA A", "3", "1,00"),
            _linha("99990001", "PROGRAMATICA.A - TITULO DE ESTRUTURA A", "4", "2,00"),
            _linha("99990002", "PROGRAMATICA.B. - TITULO DE ESTRUTURA B", "4", "1.000,50"),
        ],
    )
    p = cmo.ler_pagina(html, 2000)
    assert (p.inicio, p.fim, p.total) == (1, 3, 3)
    primeira = p.linhas[0]
    assert primeira.codigo_emenda == "200099990001"  # ano + autor (4) + número (4)
    assert (primeira.cod_autor, primeira.numero, primeira.autor) == ("9999", "0001", AUTOR)
    assert primeira.programatica == "PROGRAMATICA.A"
    assert primeira.titulo == "TITULO DE ESTRUTURA A"
    assert (primeira.gnd, primeira.ma, primeira.rp, primeira.fonte) == ("3", "90", "6", "1000")
    assert primeira.valor == Decimal("1.00")
    assert p.linhas[2].programatica == "PROGRAMATICA.B."
    assert p.linhas[2].valor == Decimal("1000.50")

    # uma emenda com duas linhas (uma por GND) soma numa só
    assert cmo.emendas(p.linhas) == {
        "200099990001": {"autor": AUTOR, "linhas": 2, "valor": Decimal("3.00")},
        "200099990002": {"autor": AUTOR, "linhas": 1, "valor": Decimal("1000.50")},
    }


@pytest.mark.parametrize(
    "html, motivo",
    [
        ("<html><body><p>sem anúncio</p></body></html>", "total de resultados"),
        (_pagina(1, 2, 2, [_linha("99990001", "P - T", "3", "1,00")]), "intervalo anunciado"),
        (_pagina(1, 1, 1, [_linha("9999001", "P - T", "3", "1,00")]), "código da emenda"),
        (_pagina(1, 1, 1, [_linha("99990001", "P - T", "3", "1.00")]), "valor"),
    ],
)
def test_formato_inesperado_para_a_leitura(html, motivo):
    with pytest.raises(cmo.FormatoInesperado, match=motivo):
        cmo.ler_pagina(html, 2000)


def _resultado(pagina: int) -> str:
    """Estrutura de 21 linhas de um autor, em duas páginas de 20 (como a pesquisa)."""
    if pagina == 1:
        linhas = [_linha(f"9999{i:04d}", "P - T", "4", "1,00") for i in range(1, 21)]
        return _pagina(1, 20, 21, linhas)
    return _pagina(21, 21, 21, [_linha("99990021", "P - T", "4", "1,00")])


@respx.mock
def test_segue_a_paginacao_ate_o_total_anunciado():
    rota = respx.get(cmo.URL_RESULTADO).mock(
        side_effect=lambda req: httpx.Response(200, text=_resultado(int(req.url.params["pagina"])))
    )
    with httpx.Client() as client:
        linhas = cmo.ler_autor(client, 2000, 1, 10, "9999")
    assert rota.call_count == 2
    assert len(linhas) == 21
    assert len(cmo.emendas(linhas)) == 21


@respx.mock
def test_barra_quando_falta_linha_ou_vem_outro_autor():
    outro = _pagina(1, 1, 1, [_linha("88880001", "P - T", "4", "1,00")])
    respx.get(cmo.URL_RESULTADO).mock(return_value=httpx.Response(200, text=outro))
    with httpx.Client() as client, pytest.raises(cmo.FormatoInesperado, match="outro autor"):
        cmo.ler_autor(client, 2000, 1, 10, "9999")


def test_cliente_sem_arquivo_bruto_e_sem_email(monkeypatch):
    from rastro.config import get_settings

    with cmo.novo_cliente() as c:
        assert c.event_hooks["response"] == []  # nada vai para o arquivo bruto
        assert "@" not in c.headers["User-Agent"]
    monkeypatch.setenv("RASTRO_USER_AGENT", "cliente (contato: alguem@exemplo.invalid)")
    get_settings.cache_clear()
    with pytest.raises(ValueError, match="e-mail"):
        cmo.novo_cliente()
