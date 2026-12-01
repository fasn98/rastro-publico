# ADR-0027: Emendas na fase de indicação ao PLOA (apresentada → aprovada → empenhada → paga)

- **Status:** Aceito em 26/11/2026, por Fabio
- **Data:** 2026-11-26 (proposto e aceito no mesmo dia); atualizado em 01/12/2026 com a
  resposta da CMO
- **Autor:** sessão principal
- **Decisor:** Fabio

## Contexto

O Fabio pediu em 26/11/2026 uma proposta só de pesquisa e ADR, sem código, para as emendas na
fase de indicação ao PLOA 2027. Os pedidos foram:

1. achar a fonte oficial das emendas apresentadas e descrevê-la: formato, licença, campos,
   frequência de atualização e dado pessoal;
2. propor como ligar indicação → empenho → pagamento da mesma emenda nas duas fontes, e o
   que fazer quando não houver correspondência;
3. fazer um teste de leitura, só em memória, com as emendas do senador Flávio Bolsonaro (RJ);
4. manter o RJ fora do site. Nada é publicado.

Hoje o site só mostra a execução das emendas, a partir do arquivo do Portal da Transparência
(`politicos/transparencia.py`, ADRs 0023 e 0024). Esse arquivo começa no empenho: a emenda
que foi apresentada e não foi aprovada, ou que foi aprovada e nunca empenhada, não aparece.

**Como o levantamento foi feito:** leitura das páginas e dos arquivos oficiais em 26/11/2026,
sem contornar nenhum bloqueio. O que não foi lido na fonte oficial está marcado como **não
verificado**.

## A fonte oficial

A fonte é a **Comissão Mista de Planos, Orçamentos Públicos e Fiscalização (CMO)**. Os dados
vêm do sistema de emendas do Congresso (Lexor), publicados pela Câmara e pelo Congresso
Nacional.

| Item | O que foi lido |
|---|---|
| Página do PLOA 2027 | `https://www.congressonacional.leg.br/web/orcamento/acompanhe/orcamento-anual/-/loa/2027/etapas/apresentacao-emendas`: aponta para a pesquisa abaixo e para os espelhos em PDF (despesa e texto). Na tramitação da LOA 2027 consta: "Encerrado o prazo regimental, foram apresentadas 8.262 (oito mil duzentos e sessenta e duas) emendas." |
| Pesquisa de emendas à despesa | `https://www.camara.leg.br/orcamento-da-uniao/loa/emendas?ano=2027`: página HTML. O resultado sai em `emendas-loa__resultado?ano=2027&codPL=203&numMomento=10&autor=<codAutor>&pagina=N`, com um botão para baixar em PDF. |
| Listas auxiliares (JSON) | `emendas-loa/momentos?ano=`, `autores?codPL=`, `partidos`, `UFs`, `localidades`, `orgaos` e `uos`, no mesmo caminho. Para o PLOA 2027 (`codPL=203`), elas trazem 664 autores. São as listas que a própria página usa e **não têm documentação publicada**. |
| Avulso por autor (PDF) | `https://www.camara.leg.br/internet/comissao/index/mista/orca/orcamento/OR2027/emendas/despesa/00306761181_AV_LOA_AUTOR_<codAutor>.pdf`. O de 9219 tem Last-Modified de 25/11/2026 15:41:22 GMT e 142.264 bytes. A listagem da pasta responde 403. |

- **Formato:** não há arquivo de dados abertos (CSV, XLSX ou ZIP) com todas as emendas
  apresentadas. Não achei esse arquivo nas páginas do Congresso, da Câmara nem da CMO. A
  leitura possível é por autor: o HTML da pesquisa, uma página por autor, ou o PDF avulso. O
  SIGA Brasil (Senado) também tem emendas, mas **não foi verificado** se ele exporta as
  emendas apresentadas em arquivo.
- **Licença:** nenhuma das páginas lidas declara uma licença. São dados públicos do
  Legislativo, mas a licença **não foi verificada**. Antes da publicação, é preciso
  confirmá-la com a Câmara ou a CMO ou citar a política de uso do portal.
- **Campos da pesquisa:**
  - autor (nome abreviado, partido e UF) e código do autor na CMO;
  - número da emenda;
  - programática completa: função, subfunção, programa, ação e localizador;
  - título e subtítulo, com o destino em texto ("No Município de Duque de Caxias - RJ", "No
    Estado do Rio de Janeiro", "Nacional");
  - GND, modalidade de aplicação (MA), resultado primário (RP; 6 é emenda individual), fonte e
    valor.
  - Uma emenda pode ter mais de uma linha, uma por GND.
  - O PDF avulso traz também a justificativa, que **não deve ser lida** (ver LGPD).
- **Município e UF de destino:** só em texto, e o código do localizador não é o código do
  IBGE (exemplos: 3284, Bom Jesus do Itabapoana; 0033, RJ; 0035, SP; 0001, Nacional). Na fase
  "Emendas Apresentadas" o localizador pode vir vazio: em 2024 a emenda 4102 0011 aparece com
  "2E90." e só no autógrafo com "2E90.0035".
- **Frequência:** a página não segue um calendário. Ela muda a cada fase da tramitação
  (`momentos`). Em 2025 e 2026 as fases foram:
  - 10 Emendas Apresentadas;
  - 20 Fase Relatoria Setorial;
  - 30 Fase Relatoria Geral;
  - 60 Redação Final - Autógrafo.

  Em 2027 só existe a fase 10 até agora. A data de votação (17/12, segundo notícia
  republicada) **não foi verificada** na pauta oficial.
- **Dado pessoal:** os campos estruturados não trazem CPF, nascimento, título, e-mail nem
  endereço. O autor é o parlamentar no exercício do cargo, e esses dados são públicos. A
  justificativa (texto livre no PDF) pode citar pessoas e entidades, por isso fica fora da
  leitura. Nada dela é gravado.

## Teste de leitura (Flávio Bolsonaro, PLOA 2027)

- Pesquisa da Câmara, PLOA 2027 (`codPL=203`), fase 10 (Emendas Apresentadas), autor 9219
  (lista `autores`: "Flávio Bolsonaro").
- Leitura de 26/11/2026 18:09:21 UTC, só em memória: a resposta foi lida direto da rede,
  sem passar por arquivo. Ela tinha 65.826 bytes, com SHA-256
  `8863077779e7f784fb2ab33f1746d1e6415b08ce998e9d5425ab1983e88f30f9`.
  - Numa consulta anterior, no mesmo dia, a página foi gravada no scratchpad e apagada em
    seguida. Ela tinha o mesmo SHA-256, mas não entra na contagem.
- Resultado: **15 linhas, 14 emendas distintas e R$ 79.382.048,00**.
- Isso confere com o número noticiado: 14 emendas e R$ 79,382 milhões.
- Nada foi gravado no banco nem no arquivo bruto, porque o teste foi só de leitura. Para
  refazer, basta consultar a mesma URL e conferir o SHA-256. A página pode mudar nas
  próximas fases.
- Este número **não é exibido** no site. Quando o dado for coletado, cada número vai para o
  arquivo bruto com o SHA-256 da resposta, como as outras fontes.

## Ligação indicação → empenho → pagamento

**Chave: o código da emenda**, formado por ano (4), código do autor na CMO (4) e número da
emenda (4).

- O arquivo do Portal da Transparência já traz essa chave, nos campos "Código da Emenda",
  "Código do Autor da Emenda" e "Número da emenda".
- Conferido com uma emenda que já está nos testes: `202441020011` no Portal corresponde, na
  pesquisa da Câmara de 2024 (`codPL=97`), ao autor 4102 ("Helio Lopes"), emenda 0011, de
  R$ 2.247.000,00. Ela aparece tanto em "Emendas Apresentadas" quanto em "Redação Final -
  Autógrafo".
- Para o PLOA 2027, a emenda 0001 do autor 9219 seria `202792190001` no Portal, quando for
  executada.

Proposta, para aprovação:

1. **Etapas, cada uma da sua fonte oficial e com a data da coleta:**
   - *apresentada*: valor na fase 10 da CMO;
   - *aprovada*: valor no autógrafo (fase 60) da CMO;
   - *empenhada / liquidada / paga*: arquivo do Portal, como hoje.

   O valor apresentado e o aprovado podem ser diferentes. Os dois aparecem, cada um com a
   sua fonte, sem cálculo de "corte".
2. **A ligação é só pela chave completa** (ano + autor + número). Nunca por nome, valor ou
   destino. O número da emenda recomeça em 0001 para cada autor, então ano + número sozinho
   não identifica a emenda.
   - Nas duas fontes, as linhas são somadas por chave para comparar e exibir: na CMO, uma
     linha por GND; no Portal, uma linha por localidade ou ação.
   - As linhas de origem continuam guardadas.
3. **Sem correspondência**, a página diz a situação em rótulo neutro e com a data de cada
   fonte, sem atribuir causa:
   - "Apresentada; não consta no autógrafo" (só depois que o autógrafo existir);
   - "Aprovada; sem empenho no Portal da Transparência até dd/mm/aaaa";
   - "Consta no Portal da Transparência; não encontrada na pesquisa da CMO". É o caso de
     emendas de relator, comissão ou bancada com outra numeração, que não entram por
     enquanto.
4. **Mesma chave com nome de autor diferente** nas duas fontes: como o código do autor faz
   parte da chave, só o nome pode divergir.
   - A ligação não é feita, a emenda vai para a lista de divergências do portão e o caso
     volta ao Fabio.
   - Não há correção automática.
5. **Vínculo com o parlamentar:** pelas mesmas regras das emendas do Portal (ADR-0023,
   `politicos/vinculo.py`), sem regra nova. Só é gravado para UF publicada.
6. **Município de destino:** o localizador da CMO não tem código do IBGE.
   - Decisão do Fabio (26/11/2026): o texto "No Município de X - UF" só é ligado ao
     município do IBGE quando nome e UF batem exatamente e há um único resultado.
   - Em qualquer outro caso, o destino fica só em texto, sem link para o município, e entra
     numa lista de revisão.
   - A lista de revisão é só para destinos na forma "No Município de X - UF" que não
     ligaram. Destino que não é município ("No Estado de …", "Nacional") fica em texto, sem
     link, e não entra na lista, porque não há município a procurar.
   - Na fase "aprovada/executada", vale o código do IBGE do Portal.
7. **Escopo inicial:** só emendas individuais (RP 6) de parlamentares de UF publicada.
   Bancada, comissão e relator ficam para outro ADR.

## Coleta (para quando houver código)

- Uma leitura por fase (10, 20, 30, 60), quando a fase aparecer em `momentos`. Não há
  agendamento diário.
- **Só autores de UF publicada** (SP e as UFs de `RASTRO_POL_UFS_LIBERADAS`), como na
  coleta pela API (ADR-0023, item 3). Autor de UF não liberada não é consultado nem vai para
  o arquivo bruto.
- **Paginação:** são 20 linhas por página. Em 2024, o autor 4102 tem 29 linhas, em duas
  páginas.
  - A leitura segue `pagina=1, 2, …` até cobrir o total de linhas que a página anuncia
    ("Exibindo resultados de X a Y de N encontrados").
  - O total anunciado conta linhas, não emendas distintas. O portão compara linhas lidas com
    linhas anunciadas, por autor, e barra o autor e a fase se não bater.
- Cada resposta vai para o arquivo bruto (`/api/bruto/{sha256}`), como as outras fontes.
- **Leitura educada** (decisão do Fabio, 26/11/2026):
  - pausa entre requisições;
  - identificação genérica do cliente (User-Agent do projeto), sem e-mail nem dado pessoal
    de ninguém.
- O ponto fraco é que as listas JSON e o HTML do resultado não têm documentação e podem mudar
  de formato. O portão também barra a fase se não conseguir ler o total anunciado.
- **Nenhum código de coleta antes da resposta da CMO** (decisão do Fabio, 26/11/2026;
  substituída pelo plano de 01/12/2026, abaixo, que permite implementar e testar a leitura).
  O Fabio pergunta à CMO, pelo canal oficial de contato:
  - se existe arquivo de dados abertos com todas as emendas ao PLOA;
  - qual é a licença de reuso.

  A resposta volta ao Fabio, e a coleta só começa com a licença de reuso confirmada por ele.
  Se existir esse arquivo, ele substitui a leitura por autor.
- A resposta da CMO, de 01/12/2026, e o plano que o Fabio decidiu a partir dela estão na
  seção "Resposta da CMO e plano".

## Decisão

Aceita pelo Fabio em 26/11/2026:

1. **Fonte:** a CMO (pesquisa de emendas da Câmara) é a fonte das fases "apresentada" e
   "aprovada".
2. **Ligação:** pela chave ano + autor + número com o Portal da Transparência, com os
   rótulos de "sem correspondência" acima.
3. **IBGE:** o destino só é ligado ao município com nome e UF exatos e um único resultado.
   Senão, fica em texto, sem link, e entra numa lista de revisão (item 6).
4. **Arquivo completo e licença:** perguntados à CMO pelo canal oficial. Nenhum código de
   coleta antes da resposta. A resposta volta ao Fabio, e a coleta só começa com a licença
   de reuso confirmada por ele.
5. **Coleta, quando houver:** leitura educada, com pausa entre requisições e identificação
   genérica do cliente, sem e-mail.

A publicação continua dependendo de aprovação própria.

## Resposta da CMO e plano (01/12/2026)

**Resposta da CMO** (01/12/2026), recebida pelo Fabio pelo canal oficial:

- não há arquivo de dados abertos com todas as emendas ao PLOA;
- a fonte pública é a pesquisa de emendas da Câmara, atualizada ao fim de cada ciclo;
- a Consultoria de Orçamento e Fiscalização Financeira da Câmara (Conof) está construindo
  uma base para disponibilizar em CSV no futuro, ainda sem data;
- a licença de reuso não foi respondida. O Fabio perguntou de novo.

**Plano** (decisão do Fabio, 01/12/2026). Ele substitui o item 4 da decisão de 26/11/2026,
que proibia código de coleta antes da resposta:

1. **Fonte preferida:** o CSV da Conof, quando for publicado. Ele substitui a leitura da
   pesquisa por autor.
2. **Até lá:** a leitura da pesquisa de emendas da Câmara pode ser implementada e testada,
   com as regras da seção "Coleta". **Nada é publicado** antes de duas condições:
   - a resposta da CMO sobre o reuso;
   - o parecer jurídico.

   Enquanto as duas condições não forem cumpridas:
   - a coleta não roda em produção (Replit nem Actions). Assim, nenhuma resposta entra no
     arquivo bruto servido por `/api/bruto/{sha256}`;
   - os testes rodam com respostas reais gravadas, como no resto do projeto (ADR-0015);
   - a entrada dessas respostas gravadas no repositório, como fixtures, depende de decisão
     própria do Fabio, porque o repositório é público.
3. **Verificação mensal:** uma vez por mês, a página de emendas da LOA no Congresso é lida
   (só leitura) para ver se o CSV da Conof saiu. Se saiu, o caso volta ao Fabio, com a URL e o
   formato do arquivo, antes de qualquer mudança de código.

## Leitura e testes até a resposta sobre o reuso (decisão do Fabio, 01/12/2026)

A leitura está em `backend/src/rastro/politicos/cmo.py`. Ela é só em memória: sem banco,
sem arquivo bruto e sem disco. A pausa mínima entre requisições (`PAUSA_MINIMA`) não pode
ser desligada pela configuração, e o cliente é genérico, sem e-mail. A leitura não está
ligada à CLI nem à coleta agendada.

1. **Fixtures da pesquisa:** nenhuma entra no repositório até a CMO responder sobre o reuso.
2. **Testes de rede:** `tests/test_cmo_rede.py` lê a pesquisa ao vivo, só em memória. Esses
   testes ficam fora do CI padrão e rodam só com `RASTRO_TESTES_REDE=1` (marca `rede`).
3. **Arquivo local para desenvolver:** só no scratchpad ou numa pasta do `.gitignore`, e
   nunca entra num commit.
4. **Testes do CI:** usam só uma estrutura sintética mínima da página (`tests/test_cmo.py`),
   sem nenhum dado real de emenda, e o teste diz que é estrutura, não dado. É uma exceção
   aprovada pelo Fabio à regra de usar só respostas reais nos testes, válida até a resposta
   sobre o reuso.
5. **Depois da confirmação do reuso:** a estrutura sintética dá lugar a fixtures reais com
   `FONTE.md` (URL, data e SHA-256), em PR próprio.

Nada é publicado.

## Fora do escopo

- Nada é publicado: nenhuma tela nova, nenhuma exportação, nenhuma trava ligada.
- O RJ continua fora do site até ser liberado (`RASTRO_POL_UFS_LIBERADAS`, T-016). O teste
  com o senador do RJ foi só de leitura, em memória.
- Sem migração. O único código é a leitura em memória descrita acima, sem publicação.
