"""Leitura da pesquisa de emendas da CMO ao vivo (teste de rede, fora do CI padrão).

Decisão do Fabio (01/12/2026, ADR-0027): até a CMO responder sobre o reuso, a pesquisa é
lida só em memória, com pausa entre requisições (`cmo.PAUSA_MINIMA`) e cliente genérico,
sem e-mail. Nada é gravado em disco, no banco ou no arquivo bruto, e nada entra no
repositório.

Roda só com RASTRO_TESTES_REDE=1:

    RASTRO_TESTES_REDE=1 uv run pytest -q -m rede tests/test_cmo_rede.py

As conferências comparam com o que já foi lido na própria pesquisa e registrado no ADR-0027
(26/11/2026). Se a CMO mudar a página ou os números, o teste falha, e o caso volta ao Fabio.
"""

import os
from decimal import Decimal

import pytest

from rastro.politicos import cmo

pytestmark = [
    pytest.mark.rede,
    pytest.mark.skipif(
        os.environ.get("RASTRO_TESTES_REDE") != "1",
        reason="teste de rede: rode com RASTRO_TESTES_REDE=1",
    ),
]


@pytest.fixture
def cliente():
    with cmo.novo_cliente() as c:
        yield c


def test_ploa_2027_fase_apresentadas(cliente):
    codigo_pl = cmo.cod_pl(cliente, 2027)
    assert codigo_pl == 203
    assert {"numMomento": "10", "desMomento": "Emendas Apresentadas"} in cmo.momentos(cliente, 2027)
    autores = {a["codAutor"] for a in cmo.autores(cliente, codigo_pl, 10)}
    assert "9219" in autores

    # ADR-0027: autor 9219, fase 10: 15 linhas, 14 emendas, R$ 79.382.048,00
    linhas = cmo.ler_autor(cliente, 2027, codigo_pl, 10, "9219")
    assert len(linhas) == 15
    e = cmo.emendas(linhas)
    assert len(e) == 14
    assert sum(x["valor"] for x in e.values()) == Decimal("79382048.00")


def test_paginacao_ao_vivo(cliente):
    # ADR-0027: em 2024 (codPL 97), fase 10, o autor 4102 tem 29 linhas em duas páginas,
    # e a emenda 202441020011 (no Portal da Transparência) é R$ 2.247.000,00
    linhas = cmo.ler_autor(cliente, 2024, 97, 10, "4102")
    assert len(linhas) == 29
    assert cmo.emendas(linhas)["202441020011"]["valor"] == Decimal("2247000.00")
