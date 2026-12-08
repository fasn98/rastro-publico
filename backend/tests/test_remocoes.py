"""Saídas de políticos só com aprovação (ADR-0026, decisão do Fabio, 21/11/2026).

Respostas reais gravadas (`fixtures/site_20261108`, ver o FONTE.md):

- versão publicada: recorte do site em vigor de 08/11 a 21/11/2026 (eleitos de Conchas,
  Jaú e Guaratinguetá e as entradas desses municípios em `municipios.json`);
- versão nova: os eleitos desses municípios que a regra de sempre
  (`tse.selecionar_eleitos`, como em `tse.coletar_eleitos`) tira do recorte do
  `consulta_cand_2024_SP.csv` do TSE de 21/11/2026, só com colunas públicas.
"""

import csv
import json
import shutil
import subprocess
from collections import defaultdict
from datetime import UTC, date, datetime

from test_site import banco as _banco
from test_site import exportado as _exportado
from test_site import remoto as _remoto

from conftest import FIXTURES
from rastro import publicacao, remocoes, site
from rastro.politicos import tse

banco, exportado, remoto = _banco, _exportado, _remoto  # fixtures de test_site

PUBLICADO = FIXTURES / "site_20261108"
TSE_21_11 = PUBLICADO / "tse_consulta_cand_2024_SP_recorte.csv"
CONCHAS, GUARATINGUETA, JAU = 3512308, 3518404, 3525300
UE_IBGE = {"63479": CONCHAS, "64696": GUARATINGUETA, "66079": JAU}  # código TSE -> IBGE
PAULO_NUNES = ("tse", "250002180907")  # prefeito, Conchas/SP
PEDRO_SANNINI = ("tse", "250001948460")  # vereador, Guaratinguetá/SP
SONIA_GUAJAJARA = ("camara", "220643")  # página politicos/15991.json
JAU_SAEM = {("tse", "250002243197"), ("tse", "250001959675")}
BASE = "site-20261108-140446"  # a publicação no ar quando as saídas foram aprovadas
# Pedro Sannini não saiu em site-20261122-191517 (a coleta reaproveitou o arquivo do TSE de
# 17/11): a base da entrada dele passou a ser essa publicação (Fabio, 22/11/2026)
BASE_PEDRO = "site-20261122-191517"
HOJE = date(2026, 11, 23)  # as entradas valem até 06/12/2026
# saídas aprovadas em 08/12/2026 (arquivo do TSE de 07/12): Willian Oliveira e Guto Machado
JAU_SAEM_08_12 = {("tse", "250001903239"), ("tse", "250002243398")}


def _eleitos_de_21_11() -> dict[int, list[dict]]:
    """{cod_ibge: itens} com os eleitos do arquivo do TSE de 21/11, pela regra de sempre."""
    with open(TSE_21_11, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    cargos = tse.CARGOS[2024]
    saida: dict[int, list[dict]] = defaultdict(list)
    for ue, cargo_tse, eleitos, posteriores, _ in tse.selecionar_eleitos(linhas, cargos):
        if posteriores:  # suplementar sem resultado: o eleito anterior não vale
            eleitos = []
        saida[UE_IBGE[ue]] += [
            {
                "cargo": cargos[cargo_tse],
                "id_fonte": e["SQ_CANDIDATO"],
                "nome": e["NM_URNA_CANDIDATO"],
                "partido": e["SG_PARTIDO"],
                "situacao": e["DS_SIT_TOT_TURNO"],
            }
            for e in eleitos
        ]
    return saida


def _versao_de_21_11(tmp_path, cods=(CONCHAS, GUARATINGUETA, JAU)):
    """O recorte publicado com os eleitos dos municípios `cods` trocados pelos do arquivo
    do TSE de 21/11 (o id interno do banco, que a comparação não usa, fica de fora)."""
    novo = tmp_path / "novo"
    shutil.copytree(PUBLICADO, novo)
    eleitos = _eleitos_de_21_11()
    for cod in cods:
        arq = novo / "eleitos" / f"m-{cod}.json"
        d = json.loads(arq.read_text())
        d.pop("indices", None)
        d["itens"] = eleitos[cod]
        arq.write_text(json.dumps(d, ensure_ascii=False))
    return novo


def test_le_os_politicos_do_site_publicado():
    pol = remocoes.politicos_do_site(PUBLICADO)
    itens = sum(
        len(json.loads(a.read_text())["itens"]) for a in (PUBLICADO / "eleitos").glob("*.json")
    )
    assert len(pol) == itens + 1  # os eleitos e a página da deputada (a subpasta não conta)
    assert pol[SONIA_GUAJAJARA] == {
        "nome": "Sônia Guajajara",
        "cargo": "deputado_federal",
        "local": "SP",
    }
    assert pol[PAULO_NUNES] == {"nome": "PAULO NUNES", "cargo": "prefeito", "local": "Conchas/SP"}
    assert pol[PEDRO_SANNINI]["local"] == "Guaratinguetá/SP"


def test_arquivo_do_tse_de_21_11_da_as_quatro_saidas_e_as_tres_entradas(tmp_path):
    antes = remocoes.politicos_do_site(PUBLICADO)
    agora = remocoes.politicos_do_site(_versao_de_21_11(tmp_path))
    assert len(agora) == len(antes) - 1  # a queda que barrava a publicação desde 08/11
    assert set(antes) - set(agora) == {PAULO_NUNES, PEDRO_SANNINI, *JAU_SAEM}
    assert sorted(agora[k]["nome"] for k in set(agora) - set(antes)) == [
        "GUTO MACHADO",
        "MARCOS EVANGELISTA",
        "WILLIAN OLIVEIRA",
    ]


def test_lista_aprovada_tem_as_quatro_saidas_de_21_11():
    aprovadas = remocoes.carregar()
    publicados = remocoes.politicos_do_site(PUBLICADO)
    assert set(aprovadas) == {PAULO_NUNES, PEDRO_SANNINI, *JAU_SAEM, *JAU_SAEM_08_12}
    for chave, e in aprovadas.items():
        if chave in JAU_SAEM_08_12:
            continue  # entraram em 22/11, depois do recorte publicado de 08/11
        pedro = chave == PEDRO_SANNINI  # base e aprovação atualizadas em 22/11
        assert e["aprovado_por"] == "Fabio"
        assert str(e["aprovado_em"]) == ("2026-11-22" if pedro else "2026-11-21")
        assert e["base"] == (BASE_PEDRO if pedro else BASE)
        assert e["valida_ate"] == date(2026, 12, 6)
        assert publicados[chave]["nome"] == e["nome"]  # é quem estava publicado


def test_conchas_na_lista_passa_e_vai_para_o_resumo(tmp_path):
    novo = _versao_de_21_11(tmp_path, [CONCHAS])
    diff = remocoes.comparar(
        remocoes.politicos_do_site(PUBLICADO),
        remocoes.politicos_do_site(novo),
        remocoes.carregar(),
        BASE,
        HOJE,
    )
    assert remocoes.problemas(diff) == []
    assert remocoes.resumo(diff) == [
        "Políticos: 0 entraram, 1 saíram",
        "  saiu (aprovada): PAULO NUNES (prefeito, Conchas/SP; tse 250002180907)",
    ]


def test_saida_fora_da_lista_barra(tmp_path):
    novo = _versao_de_21_11(tmp_path, [CONCHAS])
    diff = remocoes.comparar(
        remocoes.politicos_do_site(PUBLICADO), remocoes.politicos_do_site(novo), {}, BASE, HOJE
    )
    assert remocoes.problemas(diff) == [
        "político saiu sem aprovação em remocoes_aprovadas.toml: "
        "PAULO NUNES (prefeito, Conchas/SP; tse 250002180907)"
    ]


def test_aprovacao_vale_da_base_em_diante_ate_o_prazo(tmp_path):
    """A entrada de Paulo Nunes (base site-20261108-140446, valida_ate 06/12/2026) libera a
    saída na base e em publicações posteriores, até o prazo. Publicação anterior à base,
    prazo vencido ou publicação no ar sem tag: a saída barra."""
    novo = _versao_de_21_11(tmp_path, [CONCHAS])
    antes, agora = remocoes.politicos_do_site(PUBLICADO), remocoes.politicos_do_site(novo)
    for no_ar, hoje in (
        (BASE, HOJE),
        ("site-20261123-011626", HOJE),  # publicação posterior (no ar em 23/11)
        ("site-20261123-011626", date(2026, 12, 6)),  # último dia do prazo
    ):
        diff = remocoes.comparar(antes, agora, remocoes.carregar(), no_ar, hoje)
        assert remocoes.problemas(diff) == []
    for no_ar, hoje in (
        ("site-20261107-142838", HOJE),  # publicação anterior à base
        ("site-20261123-011626", date(2026, 12, 7)),  # prazo vencido
        (None, HOJE),  # publicação no ar sem tag
    ):
        diff = remocoes.comparar(antes, agora, remocoes.carregar(), no_ar, hoje)
        assert remocoes.problemas(diff) == [
            "político saiu sem aprovação em remocoes_aprovadas.toml: "
            "PAULO NUNES (prefeito, Conchas/SP; tse 250002180907)"
        ]
        assert remocoes.resumo(diff)[1] == (
            "  saiu (SEM APROVAÇÃO): PAULO NUNES (prefeito, Conchas/SP; tse 250002180907)"
        )


def test_troca_com_contagem_igual_fora_da_lista_barra(tmp_path):
    """Guaratinguetá: sai um vereador, entra outro. A contagem não cai, e ainda assim a
    saída precisa estar na lista."""
    novo = _versao_de_21_11(tmp_path, [GUARATINGUETA])
    antes, agora = remocoes.politicos_do_site(PUBLICADO), remocoes.politicos_do_site(novo)
    assert len(agora) == len(antes)
    sem_pedro = {k: v for k, v in remocoes.carregar().items() if k != PEDRO_SANNINI}
    diff = remocoes.comparar(antes, agora, sem_pedro, BASE_PEDRO, HOJE)
    assert remocoes.problemas(diff) == [
        "político saiu sem aprovação em remocoes_aprovadas.toml: "
        "PEDRO SANNINI (vereador, Guaratinguetá/SP; tse 250001948460)"
    ]
    # com a lista aprovada e a publicação da base dele no ar, passa; o resumo mostra quem
    # entrou e quem saiu
    diff = remocoes.comparar(antes, agora, remocoes.carregar(), BASE_PEDRO, HOJE)
    assert remocoes.problemas(diff) == []
    assert remocoes.resumo(diff) == [
        "Políticos: 1 entraram, 1 saíram",
        "  entrou: MARCOS EVANGELISTA (vereador, Guaratinguetá/SP; tse 250001948465)",
        "  saiu (aprovada): PEDRO SANNINI (vereador, Guaratinguetá/SP; tse 250001948460)",
    ]


def test_versao_de_21_11_inteira_contra_a_base_de_08_11(tmp_path):
    """Com site-20261108-140446 no ar, passam Conchas e Jaú; a saída de Pedro Sannini foi
    reaprovada contra site-20261122-191517 e, com a base de 08/11, barra."""
    novo = _versao_de_21_11(tmp_path)
    diff = remocoes.comparar(
        remocoes.politicos_do_site(PUBLICADO),
        remocoes.politicos_do_site(novo),
        remocoes.carregar(),
        BASE,
        HOJE,
    )
    assert remocoes.problemas(diff) == [
        "político saiu sem aprovação em remocoes_aprovadas.toml: "
        "PEDRO SANNINI (vereador, Guaratinguetá/SP; tse 250001948460)"
    ]
    assert len(diff["entraram"]) == 3 and len(diff["sairam"]) == 4


def test_verificar_compara_um_a_um_e_nao_pela_contagem(exportado, monkeypatch):
    """Com os políticos publicados, a contagem de políticos dá lugar à comparação um a um.
    O site exportado não tem Paulo Nunes; o publicado tinha."""
    dist, manifesto = exportado
    dados = dist / "dados"
    agora = remocoes.politicos_do_site(dados)
    publicados = {**agora, PAULO_NUNES: remocoes.politicos_do_site(PUBLICADO)[PAULO_NUNES]}
    anterior = {
        **manifesto,
        "contagens": {**manifesto["contagens"], "politicos": len(publicados)},
    }
    assert site.verificar(dados, anterior, publicados, BASE, HOJE) == []
    queda = f"politicos: {len(agora)} na nova versão, {len(publicados)} na publicada"
    # sem a comparação um a um (sem os políticos publicados), vale a contagem, como antes
    assert queda in site.verificar(dados, anterior)
    # se os políticos lidos do site publicado não somam a contagem do manifesto dele, a
    # contagem também vale
    maior = {**anterior, "contagens": {**anterior["contagens"], "politicos": len(publicados) + 1}}
    assert site.verificar(dados, maior, publicados, BASE, HOJE) == [
        f"politicos: {len(agora)} na nova versão, {len(publicados) + 1} na publicada"
    ]
    # fora da lista, barra
    vazia = dist.parent / "vazia.toml"
    vazia.write_text("")
    monkeypatch.setattr(remocoes, "ARQUIVO", vazia)
    assert site.verificar(dados, anterior, publicados, BASE, HOJE) == [
        "político saiu sem aprovação em remocoes_aprovadas.toml: "
        "PAULO NUNES (prefeito, Conchas/SP; tse 250002180907)"
    ]


def test_dispensas_continuam_e_sao_nomeadas(exportado):
    """Trava alterada de propósito: a saída não barra, e o motivo fica disponível para o
    resumo da execução."""
    dist, manifesto = exportado
    dados = dist / "dados"
    agora = remocoes.politicos_do_site(dados)
    publicados = {**agora, PAULO_NUNES: remocoes.politicos_do_site(PUBLICADO)[PAULO_NUNES]}
    travas = {**manifesto["travas"]}
    chave = next(iter(travas))
    travas[chave] = not travas[chave]
    anterior = {
        **manifesto,
        "travas": travas,
        "contagens": {**manifesto["contagens"], "politicos": len(publicados)},
    }
    assert site.dispensa_politicos(manifesto, anterior) == (
        "travas de publicação diferentes das da versão no ar (mudança de propósito)"
    )
    assert site.verificar(dados, anterior, publicados, None, HOJE) == []
    # sem a dispensa, a mesma saída sem base conhecida barra
    assert site.verificar(
        dados, {**anterior, "travas": manifesto["travas"]}, publicados, None, HOJE
    )


def test_le_os_politicos_do_gh_pages(remoto, tmp_path):
    """`_politicos_publicados` lê do branch publicado os mesmos políticos que estão nos
    arquivos: o recorte real de 08/11 posto como `dados/` num gh-pages local."""
    trabalho = tmp_path / "trabalho"
    shutil.copytree(PUBLICADO, trabalho / "dados")
    (trabalho / "dados" / TSE_21_11.name).unlink()  # não faz parte do site
    for args in (
        ["init", "-q", "-b", "gh-pages"],
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "0"],
        ["add", "-A"],
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "site"],
        ["tag", BASE],
        ["push", "-q", remoto, "gh-pages", BASE],
    ):
        subprocess.run(["git", *args], cwd=trabalho, check=True)
    git = publicacao.Git(remoto, None)
    try:
        git("fetch", "-q", "--depth=1", "origin", "gh-pages")
        lidos = publicacao._politicos_publicados(git)
        base = publicacao._base_no_ar(git)
    finally:
        git.fechar()
    assert lidos == remocoes.politicos_do_site(PUBLICADO)
    assert lidos[PAULO_NUNES]["local"] == "Conchas/SP"
    # as páginas de deputados e senadores também (em 22/11 elas ficavam de fora: o
    # `git ls-tree` não aceita pathspec com glob)
    assert SONIA_GUAJAJARA in lidos
    assert base == BASE


def test_publicacao_mostra_o_resumo_mesmo_quando_passa(exportado, remoto, capsys):
    dist, _ = exportado
    publicacao.publicar(dist, remoto, agora=datetime(2026, 11, 1, tzinfo=UTC))
    capsys.readouterr()
    publicacao.publicar(dist, remoto, agora=datetime(2026, 11, 2, tzinfo=UTC), simular=True)
    saida = capsys.readouterr().out
    assert "Publicação no ar (base da comparação): site-20261101-000000" in saida
    assert "Políticos: 0 entraram, 0 saíram" in saida
    assert "Dispensa usada" not in saida
    # trava alterada de propósito: o resumo diz numa linha que a dispensa foi usada
    m = json.loads((dist / "dados" / "manifesto.json").read_text())
    chave = next(iter(m["travas"]))
    m["travas"][chave] = not m["travas"][chave]
    (dist / "dados" / "manifesto.json").write_text(json.dumps(m))
    publicacao.publicar(dist, remoto, agora=datetime(2026, 11, 3, tzinfo=UTC), simular=True)
    assert (
        "Dispensa usada: travas de publicação diferentes das da versão no ar (mudança de "
        "propósito); as saídas acima não barram a publicação"
    ) in capsys.readouterr().out


TSE_08_12 = FIXTURES / "tse_20261208" / "tse_consulta_cand_2024_SP_jau.csv"


def test_saidas_de_jau_aprovadas_em_08_12():
    """As duas saídas aprovadas em 08/12/2026 conferidas contra o arquivo real do TSE
    (recorte de Jaú, `fixtures/tse_20261208/FONTE.md`)."""
    with open(TSE_08_12, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    situacao = {r["SQ_CANDIDATO"]: r["DS_SIT_TOT_TURNO"] for r in linhas}
    eleitos = {
        e["SQ_CANDIDATO"]
        for _, _, es, _, _ in tse.selecionar_eleitos(linhas, tse.CARGOS[2024])
        for e in es
    }
    aprovadas = remocoes.carregar()
    for chave, nome in [
        (("tse", "250001903239"), "WILLIAN OLIVEIRA"),
        (("tse", "250002243398"), "GUTO MACHADO"),
    ]:
        e = aprovadas[chave]
        assert chave[1] not in eleitos  # saem pela regra de sempre
        assert (e["nome"], e["municipio"], e["cargo"]) == (nome, "Jaú/SP", "vereador")
        assert e["situacao_no_arquivo"] == (
            f'Na eleição de 06/10/2024, a situação passou a ser "{situacao[chave[1]]}". '
            "A mudança desfaz a de 21/11/2026 na mesma Câmara."
        )
        assert e["base"] == "site-20261201-135456"
        assert e["valida_ate"] == date(2026, 12, 15)
        assert str(e["aprovado_em"]) == "2026-12-08" and e["aprovado_por"] == "Fabio"
    assert situacao["250001903239"] == "SUPLENTE" and situacao["250002243398"] == "NÃO ELEITO"
    # a mudança desfaz a de 21/11: os dois que saíram em 21/11 voltam a ser eleitos
    assert {"250002243197", "250001959675"} <= eleitos

    # vale da base em diante, até o prazo
    k = ("tse", "250001903239")
    saiu = {k: {"nome": "WILLIAN OLIVEIRA", "cargo": "vereador", "local": "Jaú/SP"}}

    def sem(base, hoje):
        return remocoes.comparar(saiu, {}, aprovadas, base, hoje)["sem_aprovacao"]

    assert not sem("site-20261201-135456", date(2026, 12, 15))
    assert sem("site-20261123-011626", date(2026, 12, 9))
    assert sem("site-20261201-135456", date(2026, 12, 16))
