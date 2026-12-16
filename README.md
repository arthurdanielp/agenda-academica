# Agenda Acadêmica

**Gerenciador desktop de tarefas acadêmicas com estruturas de dados implementadas em Python.**

Projeto desenvolvido para a disciplina de Estrutura de Dados II. A Agenda Acadêmica reúne organização de atividades, pesquisa textual, planejamento por prazos e controle de dependências em uma aplicação local. Seu objetivo é demonstrar como diferentes estruturas de dados podem cooperar em um sistema real, sem utilizar um banco de dados.

**Tecnologias:** Python 3.11 · Tkinter · ttkbootstrap · JSON · unittest

## Sumário

- [Demonstração](#demonstração)
- [Funcionalidades](#funcionalidades)
- [Estruturas de dados e algoritmos](#estruturas-de-dados-e-algoritmos)
- [Arquitetura](#arquitetura)
- [Complexidade dos algoritmos](#complexidade-dos-algoritmos)
- [Organização do projeto](#organização-do-projeto)
- [Instalação e execução](#instalação-e-execução)
- [Testes](#testes)
- [Armazenamento e privacidade](#armazenamento-e-privacidade)
- [Limitações e próximos passos](#limitações-e-próximos-passos)

## Demonstração

A interface utiliza um menu lateral, cartões de indicadores e tabelas navegáveis. Os diagramas são construídos a partir do estado real das estruturas em memória.

![Dashboard da Agenda Acadêmica com indicadores de progresso e próximas entregas](docs/imagens/dashboard.png)

![Visualização de uma árvore AVL com prazos, identificadores, alturas e fatores de balanceamento](docs/imagens/avl.png)

*Capturas reais da aplicação, preenchida exclusivamente com atividades fictícias para demonstração.*

## Funcionalidades

| Tela | Descrição |
| --- | --- |
| **Dashboard** | Resumo de atividades, indicadores por status, progresso acadêmico, atrasos, tarefa mais prioritária e próximas entregas. |
| **Minhas tarefas** | CRUD completo, descrição, disciplina, tipo, prazo, prioridade, status e pré-requisitos. Filtros e pesquisa por ID, prefixo, título exato ou conteúdo. |
| **Calendário** | Navegação mensal e consulta de atividades por dia, utilizando intervalos de datas da AVL. |
| **Prioridades** | Destaque da raiz da Min-Heap e lista das tarefas não concluídas, ordenada por prioridade, prazo e ID. |
| **Dependências** | Grafo direcionado de pré-requisitos, inclusão e remoção de relações com validação de ciclos e status. |
| **Estruturas de dados** | Visualizações da Hash, AVL, Heap, Trie e grafo, demonstração de DFS e execução passo a passo do KMP. |

O aplicativo inicia vazio quando ainda não existe um arquivo de dados, atualiza a tela ativa após cada alteração bem-sucedida e apresenta mensagens de erro quando uma operação não pode ser concluída. As outras telas consultam o estado atual ao serem abertas.

## Estruturas de dados e algoritmos

Os seis conteúdos da disciplina foram aplicados a necessidades concretas do sistema. A implementação não delega a tabela hash ao `dict`, a heap ao `heapq` nem a busca KMP às funções prontas de pesquisa textual do Python.

### 1. Tabela Hash — tabelas de dispersão

**Arquivo:** [estruturas/tabela_hash.py](estruturas/tabela_hash.py)

É a fonte principal dos objetos `Tarefa`, indexados por ID inteiro. Utiliza a função de dispersão `ID % capacidade`, com capacidade inicial de 16 buckets e colisões tratadas por encadeamento separado (listas simplesmente encadeadas).

Uma nova inserção que ultrapassaria o fator de carga de 0,75 provoca a duplicação da capacidade. O rehash recalcula os índices e reaproveita os nós existentes. A mesma implementação é reutilizada de forma independente na heap indexada, no grafo, nos registros de visita da DFS e na deduplicação dos resultados do KMP.

### 2. Min-Heap indexada — filas de prioridade

**Arquivo:** [estruturas/heap.py](estruturas/heap.py)

Mantém somente os IDs das tarefas não concluídas. A chave de comparação é `(prioridade, prazo, ID)`, com prioridade 1 (alta), 2 (média) e 3 (baixa). A raiz indica a atividade mais prioritária; prazo e ID são critérios de desempate.

Uma tabela hash auxiliar associa cada ID à posição no vetor. Alterações de prioridade ou prazo localizam o elemento diretamente e restauram a propriedade da heap por subida ou descida (*sift-up* e *sift-down*). A remoção arbitrária substitui o elemento pelo último, atualiza o índice e reorganiza a posição afetada.

### 3. Árvore AVL — árvores balanceadas

**Arquivo:** [estruturas/avl.py](estruturas/avl.py)

Indexa todas as tarefas pela chave composta `(prazo, ID)`. O ID diferencia atividades com a mesma data; a propriedade de ordenação permite listagens cronológicas e consultas por intervalo inclusivo.

A cada inserção ou remoção, o algoritmo atualiza alturas e fatores de balanceamento e aplica rotações simples ou duplas (LL, RR, LR, RL), mantendo a diferença absoluta das alturas dos filhos em, no máximo, um. A remoção de um nó com dois filhos utiliza o sucessor em ordem.

### 4. Trie — busca digital

**Arquivo:** [estruturas/trie.py](estruturas/trie.py)

Realiza a pesquisa por prefixo e título exato por meio de uma árvore de caracteres. A normalização compartilhada em [estruturas/normalizacao.py](estruturas/normalizacao.py) usa *casefold* e decomposição Unicode para ignorar diferenças de caixa e acentuação.

Cada nó possui uma lista de filhos; nós terminais associam um ou mais IDs. Títulos iguais podem pertencer a tarefas diferentes. A exclusão remove apenas a associação correspondente e poda os ramos que deixam de ser necessários.

### 5. Grafo direcionado acíclico — grafos e DFS

**Arquivo:** [estruturas/grafo.py](estruturas/grafo.py)

Os vértices representam IDs de tarefas. Uma aresta `A → B` significa que B depende de A. Uma hash de vértices mantém listas de adjacência direta e inversa.

A busca em profundidade (DFS) é iterativa e utiliza uma pilha. Antes de inserir `A → B`, verifica se já existe um caminho de B até A, o que fecharia um ciclo. A estrutura também implementa a detecção de ciclos no grafo inteiro por DFS com três estados de visita.

Regras de negócio:

- Uma tarefa só pode ser concluída se todos os seus pré-requisitos estiverem concluídos.
- Uma tarefa concluída não pode receber um pré-requisito pendente ou em andamento.
- Um pré-requisito não pode ser reaberto enquanto houver dependentes concluídos.
- A exclusão de uma tarefa com dependentes é restrita até que as relações sejam removidas.

### 6. KMP — processamento de cadeias de caracteres

**Arquivo:** [estruturas/kmp.py](estruturas/kmp.py)

O algoritmo Knuth-Morris-Pratt (KMP) pesquisa trechos nos títulos e descrições. Seu pré-processamento constrói a tabela LPS (*Longest Proper Prefix which is also Suffix*), que indica o maior prefixo próprio que também é sufixo de cada trecho do padrão.

Quando ocorre uma divergência, a LPS permite reaproveitar as comparações anteriores sem retornar o índice do texto. O padrão é normalizado e preparado apenas uma vez por pesquisa. Os campos são examinados separadamente, a pesquisa vazia não filtra resultados e cada tarefa é retornada apenas uma vez.

A tela didática mostra o texto e o padrão normalizados, a LPS e as transições reais dos índices de comparação.

## Arquitetura

O projeto adota uma arquitetura modular com separação de responsabilidades. A interface gráfica utiliza exclusivamente a API pública do gerenciador para consultar e alterar as tarefas.

```mermaid
flowchart TD
    UI["Interface desktop<br/>Tkinter + ttkbootstrap"] --> G["GerenciadorTarefas"]
    G --> H["Hash principal<br/>objetos Tarefa"]
    G --> A["AVL<br/>prazo + ID"]
    G --> P["Min-Heap<br/>IDs + hash de posições"]
    G --> T["Trie<br/>títulos + IDs"]
    G --> R["Grafo<br/>IDs + relações"]
    G --> K["KMP<br/>pesquisa textual"]
    G <--> J["Persistência JSON<br/>tarefas e dependências"]
    G --> S["Snapshots imutáveis"]
    S --> UI
```

- **Modelo:** `Tarefa` é uma dataclass imutável; valida atributos como título, disciplina, tipo, prazo, prioridade e status. O identificador é positivo e gerado pelo sistema.
- **Gerenciador central:** `GerenciadorTarefas` aplica as regras de negócio, coordena os índices, controla as operações com um lock e confirma a persistência.
- **Estruturas:** a hash principal guarda os objetos completos. Os índices secundários guardam IDs, chaves de ordenação e relações, evitando duplicação dos registros.
- **Visualizações:** o serviço fornece representações imutáveis (dataclasses congeladas, tuplas e valores primitivos). A interface não recebe referências a nós mutáveis.
- **Persistência:** armazena os registros, as dependências, a versão do formato e o próximo ID em JSON. Os índices são reconstruídos na inicialização.

### Integração do CRUD e consistência

| Alteração | Índices afetados |
| --- | --- |
| Cadastro | Hash, AVL, Trie e grafo; Heap se não concluída |
| Título | Hash e Trie, se o título normalizado mudar |
| Descrição, disciplina ou tipo | Hash |
| Prazo | Hash, AVL e Heap, se a tarefa estiver na fila |
| Prioridade | Hash e Heap, se a tarefa estiver na fila |
| Status | Hash e Heap, quando entra ou sai do estado concluído; validações no grafo |
| Dependências | Grafo, com validação de ciclos e status |
| Exclusão | Todos os índices pertinentes, após validar a exclusão restrita |

O gerenciador valida o estado final, atualiza incrementalmente os índices afetados e salva o JSON em um arquivo temporário no mesmo diretório do destino. Após a gravação e sincronização, utiliza `os.replace` para substituir o arquivo anterior.

Se uma alteração ou gravação falhar antes da confirmação, o gerenciador tenta recuperar o último JSON válido e reconstruir os índices (*rollback*). Se a recuperação falhar, novas operações são bloqueadas para evitar alterações em um estado inconsistente. Operações de consulta não escrevem no arquivo.

## Complexidade dos algoritmos

A tabela descreve o custo assintótico das operações nas estruturas, **sem confundir esse custo com a persistência completa em disco e com a renderização da interface**.

Notação: $n$ = quantidade de tarefas ou chaves; $h$ = tamanho da heap; $C$ = capacidade da hash; $k$ = quantidade de resultados; $L$ = comprimento do título/prefixo normalizado; $b$ = número máximo de filhos em um nó da Trie (armazenados em lista); $r$ = número de IDs no nó terminal; $s$ = nós visitados na subárvore da Trie; $V$ e $E$ = vértices e arestas do grafo; $m$ = tamanho do padrão KMP; $t$ = tamanho de um texto; $T$ = tamanho total dos textos examinados.

| Estrutura ou algoritmo | Operação | Tempo |
| --- | --- | --- |
| Hash | Consulta, atualização e remoção por ID | $O(1)$ esperado; $O(n)$ no pior caso de colisões |
| Hash | Inserção | $O(1)$ esperado amortizado; rehash $O(C+n)$ |
| Hash | Percorrer todos os buckets | $O(C+n)$ |
| Heap indexada | Consultar ID da raiz | $O(1)$ |
| Heap indexada | Inserir, alterar prioridade/prazo ou remover por ID | $O(\log h)$ esperado/amortizado |
| Heap indexada | Listar tarefas em ordem de prioridade (cópia ordenada) | $O(h\log(h+1))$ |
| AVL | Buscar, inserir ou remover uma chave | $O(\log n)$ |
| AVL | Rotação simples ou dupla | $O(1)$ |
| AVL | Busca por intervalo de datas | $O(\log n+k)$ |
| AVL | Percurso em ordem | $O(n)$ visitas a nós |
| Trie | Inserção ou remoção de título/ID | $O(Lb+r)$ |
| Trie | Busca por título exato, com ordenação dos IDs | $O(Lb+k\log(k+1))$ |
| Trie | Busca por prefixo, com ordenação dos IDs | $O(Lb+s+k\log(k+1))$ |
| Grafo | DFS / teste de alcance e ciclo | $O(V+E)$ esperado em uma travessia |
| Grafo | Inserir uma aresta com verificação de ciclo | $O(V+E)$ esperado |
| Grafo | Remover uma aresta | $O(d^{+}(A)+d^{-}(B))$ esperado |
| KMP | Construir LPS | $O(m)$ |
| KMP | Pesquisar padrão já preparado em um texto | $O(t)$ |
| KMP | Pesquisar em todas as tarefas e ordenar IDs únicos | $O(m+T+C+n+k\log(k+1))$ esperado |

**Precisões sobre a implementação:**

- Os custos esperados da hash pressupõem boa distribuição das chaves. O redimensionamento é amortizado e não há redução automática da capacidade. Os custos da heap e do grafo que consultam hashes também dependem dessa hipótese.
- O percurso da AVL visita cada nó uma vez; na implementação, a propagação por geradores recursivos com `yield from` pode acrescentar até $O(n\log n)$ de trabalho de iteração. O custo da busca por intervalo usa uma lista preenchida diretamente.
- Na Trie, procurar um filho é uma busca linear na lista de ramificações. As consultas retornam IDs ordenados; por isso o custo de ordenar os resultados foi incluído.
- Na DFS, $V$ e $E$ podem ser restritos à região alcançada; a detecção global de ciclos também percorre os buckets da hash de vértices. Na remoção de uma aresta, $d^{+}(A)$ é o grau de saída de A e $d^{-}(B)$ é o grau de entrada de B. Consultas de adjacência que retornam listas ordenadas têm custo adicional de ordenação.
- O KMP reutiliza a LPS e normaliza os textos durante a consulta. O custo de pesquisa global inclui a iteração da hash principal e a deduplicação/ordenação dos resultados. Um padrão vazio dispensa a comparação dos textos.

### Espaço

| Estrutura | Espaço de armazenamento |
| --- | --- |
| Hash | $O(C+n)$, sem incluir o conteúdo dos registros |
| Heap | $O(h+C_h)$, sendo $C_h$ a capacidade da hash auxiliar |
| AVL | $O(n)$; pilha recursiva de $O(\log n)$ nas operações balanceadas |
| Trie | $O(U+n)$, sendo $U$ o número de nós (prefixos distintos) |
| Grafo | $O(C_g+V+E)$, sendo $C_g$ a capacidade da hash de vértices; DFS usa espaço auxiliar $O(V)$ |
| KMP | $O(m)$ para a LPS; a normalização do texto utiliza $O(t)$ adicional |

A persistência serializa todos os registros e relações em cada mutação confirmada. Considerando $B$ o tamanho do JSON serializado, o custo de gravar os bytes é linear em $B$; a preparação dos dados também percorre as hashes e ordena as arestas. Portanto, o CRUD completo inclui esse custo adicional, embora as atualizações de índices sejam incrementais. A recuperação de uma falha e o carregamento inicial reconstroem os índices, inclusive revalidando as relações.

## Organização do projeto

```text
gerenciador_academico/
├── main.py                     # Ponto de entrada do aplicativo
├── requirements.txt            # Dependências
├── .gitignore
├── README.md
├── docs/
│   └── imagens/                 # Capturas com dados fictícios
├── estruturas/
│   ├── tabela_hash.py
│   ├── heap.py
│   ├── avl.py
│   ├── trie.py
│   ├── grafo.py
│   ├── kmp.py
│   └── normalizacao.py
├── modelos/
│   └── tarefa.py
├── servicos/
│   ├── gerenciador.py
│   ├── persistencia.py
│   └── visualizacoes.py
├── interface/
│   ├── janela_principal.py
│   ├── tema.py
│   ├── componentes.py
│   ├── diagramas.py
│   ├── formulario_tarefa.py
│   └── telas/
│       ├── base.py
│       ├── dashboard.py
│       ├── tarefas.py
│       ├── calendario.py
│       ├── prioridades.py
│       ├── dependencias.py
│       └── estruturas.py
└── testes/                     # Testes unitários e de integração
```

## Instalação e execução

### Requisitos

- Python 3.11 (versão de referência: **3.11.9**).
- Tkinter disponível no ambiente Python.
- ttkbootstrap 2.2.8 e suas dependências, instalados pelo `requirements.txt`.
- Ambiente gráfico desktop. O aplicativo não depende de um servidor web ou banco de dados.

### Windows — VS Code e PowerShell

1. Clone ou baixe o repositório. Se estiver usando um ZIP, extraia-o completamente.
2. No VS Code, escolha **Arquivo → Abrir Pasta** e selecione a pasta que contém `main.py`, `requirements.txt` e `.gitignore`.
3. Abra **Terminal → Novo Terminal** e confira a instalação:

```powershell
python --version
python -m tkinter
```

O segundo comando abre uma pequena janela de teste do Tkinter; feche-a antes de continuar.

4. Crie um ambiente virtual (recomendado), instale as dependências e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Os comandos utilizam diretamente o Python do ambiente virtual, sem precisar alterar a política de execução do PowerShell. No VS Code, é possível selecioná-lo na paleta **Python: Select Interpreter** (Ctrl+Shift+P).

Se preferir utilizar o ambiente Python já configurado, basta executar:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Caso o comando `python` não esteja disponível, tente `py -3.11`.

### Executar sem usar seus dados pessoais

Para explorar o sistema com um arquivo separado do diário acadêmico principal:

```powershell
python main.py --dados dados_teste/tarefas.json
```

Se estiver utilizando o ambiente virtual sem ativação, substitua `python` pelo caminho `.\.venv\Scripts\python.exe`. O arquivo de teste será criado automaticamente no primeiro cadastro bem-sucedido.

## Testes

A suíte utiliza `unittest`, da biblioteca padrão. Na raiz do projeto, execute:

```powershell
python -m unittest discover -s testes -v
```

Ou, com o ambiente virtual criado anteriormente:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s testes -v
```

O total é de **114 testes**, incluindo 113 testes não gráficos e um teste de integração da interface. O teste gráfico é ignorado automaticamente se Tkinter, ttkbootstrap ou uma tela gráfica não estiverem disponíveis.

| Área | Cobertura da suíte |
| --- | --- |
| Hash e heap | Colisões, rehash, índice auxiliar, atualização e remoção de elementos |
| AVL | Rotações, intervalos, remoções, balanceamento e prazos iguais |
| Trie e KMP | Acentuação, caixa, títulos repetidos, poda, LPS, padrões repetidos e buscas vazias |
| Grafo | DFS, ciclos, pré-requisitos, status e exclusão restrita |
| Gerenciador e persistência | CRUD, atualização incremental, recarga de JSON, primeiro uso e rollback em falhas simuladas |
| Visualizações e interface | Snapshots imutáveis, navegação, operações pela GUI, filtros, dependências e redimensionamento |

Os testes usam arquivos e diretórios temporários, sem modificar os dados acadêmicos do usuário.

## Armazenamento e privacidade

Por padrão, os dados são mantidos fora do diretório do código:

- **Windows:** `%LOCALAPPDATA%\GerenciadorAcademico\tarefas.json`
- **Quando LOCALAPPDATA não está definido:** `~/.local/share/GerenciadorAcademico/tarefas.json`

O aplicativo pode iniciar sem esse arquivo; a criação acontece somente após uma alteração salva com sucesso. Se um JSON existente estiver inválido, o aplicativo apresenta um erro em vez de sobrescrevê-lo. Recomenda-se manter cópias de segurança locais.

O `.gitignore` exclui arquivos JSON, dados locais, ambientes virtuais, caches, arquivos temporários, backups, configurações pessoais e artefatos de distribuição. Como o projeto não necessita de JSON versionado, a regra é deliberadamente abrangente. Se usar `--dados`, mantenha os dados em um diretório ignorado ou em arquivos com extensão `.json`.

Antes de publicar, revise os arquivos preparados para commit com `git status` e `git diff --cached --stat`. Não adicione dados com `git add -f`. O `.gitignore` não remove arquivos que já foram versionados; nunca publique registros reais de tarefas, credenciais ou backups pessoais.

## Limitações e próximos passos

- O sistema é local e foi projetado para uma instância do aplicativo por arquivo JSON, sem sincronização entre usuários.
- A persistência grava o conjunto de dados completo, uma escolha adequada ao escopo acadêmico, mas que pode limitar volumes maiores.
- O KMP mostra até 2.000 comparações na demonstração visual; o resultado e o total de comparações permanecem completos.
- A dimensão mínima da janela é de 950 × 630 pixels; tabelas e diagramas possuem barras de rolagem.
- Possíveis evoluções incluem empacotamento em executável Windows, exportação de atividades e relatórios. Não fazem parte da versão atual.

---

Projeto acadêmico voltado ao estudo aplicado de algoritmos, estruturas de dados, arquitetura modular, persistência local, testes automatizados e desenvolvimento de interfaces desktop.
