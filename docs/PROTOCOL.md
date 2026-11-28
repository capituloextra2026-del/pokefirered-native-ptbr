# Protocolo Mestre — Pokémon FireRed Rev 1 (PC Nativo + PT-BR + QA Automatizado)

Este protocolo define **todas as etapas, critérios de aceite (gates), validações automatizadas, evidências obrigatórias e regras de evolução** do projeto. Nenhuma fase pode ser marcada como concluída sem evidência objetiva registrada na [Memória do Projeto](file:///C:/Users/Diogo/.gemini/antigravity/brain/4b6609c3-9972-4bd3-9199-4b0ef77b07fa/memory.md).

---

## 1. Regras Invioláveis (Invariantes do Projeto)

1. **ROM Original Intocada:** O arquivo [Pokemon - FireRed Version (USA, Europe) (Rev 1).gba](file:///c:/Users/Diogo/Desktop/native%20bro/Pokemon%20-%20FireRed%20Version%20(USA,%20Europe)%20(Rev%201).gba) nunca é modificado, renomeado ou apagado. Sua integridade (`SHA-1: dd5945db9b930750cb39d00c84da8571feebf417`) é conferida no Gate 0.
2. **100% Nativo, Zero Emulador, Zero BIOS:** O entregável principal é `pokefirered.exe` compilado a partir do código-fonte C11 com SDL2, executando a lógica real do jogo nativamente no Windows x64 — sem emulador GBA e sem exigir `gba_bios.bin`.
3. **Fidelidade Vanilla Rev 1:** Toda a lógica de gameplay, encontros, fórmulas de dano, mapas e eventos permanece fiel à revisão `BPRE` v1.1 (`REVISION=1`). Alterações ficam restritas à camada de plataforma PC (`src/platform_pc/`), fonte/charmap PT-BR e camada de localização `pt-br`/`en`.
4. **Portabilidade Preservada:** Todo código específico de sistema operacional fica isolado em `src/platform_pc/` e CMake padrão, mantendo compilação direta para Windows, Linux, macOS e futuros alvos (Android/handhelds/etc.), bem como compatibilidade com a árvore `pret/pokefirered`.
5. **Provar Antes de Afirmar:** Todo build, tradução ou ajuste exige comprovação automática: `exit_code == 0`, logs sem erro/crash, WAV de áudio válido, screenshots legíveis em PNG/BMP e validação real de `firered.sav` em reinício de processo.
6. **Save Compatível com Cartucho:** O arquivo `firered.sav` deve manter exatamente 131.072 bytes (128 KiB, formato Flash 1M da GBA) com checksums válidos dos dois bancos de save.

---

## 2. Pipeline de Fases e Gates Obrigatórios

```mermaid
flowchart TD
    G0["Gate 0: Auditoria ROM e Ambiente"] --> G1["Gate 1: Toolchain C/CMake/Ninja/Binutils"]
    G1 --> G2["Gate 2: Base C + Build Nativo EN Rev 1"]
    G2 --> G3["Gate 3: Smoke Test E2E EN (Boot a Save/Load)"]
    G3 --> G4["Gate 4: Glifos PT-BR (a/o com til, cedilha, acentos)"]
    G4 --> G5["Gate 5: Motor Bilingue PT-BR/EN + Traducao Completa"]
    G5 --> G6["Gate 6: Auditoria Estatica PT-BR (Largura, Codigos, Glossario)"]
    G6 --> G7["Gate 7: Suite E2E Completa (PT-BR + EN + Save/Reload + Audio)"]
    G7 --> G8["Gate 8: Empacotamento Portavel (.exe + README + Dist)"]
```

### Gate 0 — Integridade da ROM e Estrutura do Workspace
- Verificar existência e hashes da ROM original (`SHA-1: dd5945db9b930750cb39d00c84da8571feebf417`, `MD5: 51901a6e40661b3914aa333c802e24e8`, tamanho `16.777.216` bytes, título `POKEMON FIRE`, código `BPRE`, revisão `1.1`).
- Garantir estrutura limpa no workspace (`native-firered/`, `dist/`, `docs/`, `test-artifacts/`) sem poluir a raiz com temporários.

### Gate 1 — Toolchain Nativa no Windows 11
- Instalar e validar na linha de comando:
  - `cmake --version` (>= 3.20)
  - `ninja --version`
  - `clang --version` e `clang++ --version` (64-bit MinGW/Clang compatível com `llvm-mingw` ou MSYS2 `clang64`)
  - GNU `as --version` e `mingw32-make --version` (para montar arquivos `.s` de dados)
  - `python --version` (3.12+) com `Pillow` (já instalado) para geração/inspeção de fontes e folhas de contato de screenshots.
- Registrar versões exatas e caminhos absolutos na Memória.

### Gate 2 — Base de Código e Primeiro `.exe` Nativo (Rev 1, EN)
- Clonar `Pokemon-PC/pokefirered-pc` em `native-firered/`.
- Configurar suporte explícito a `-DPFR_REVISION=1` em `CMakeLists.txt` e `cmake/PfrGame.cmake` (substituindo o hardcoded `REVISION=0`), mantendo `REVISION=0` como fallback opcional.
- Compilar ferramentas da decomp (`build-tools`: `preproc`, `gbagfx`, `mapjson`, `mid2agb`, etc.).
- Gerar todos os assets (`python src/platform_pc/scripts/gen_assets.py`).
- Compilar `pokefirered.exe` (`cmake -B build-pc -G Ninja ... -DPFR_REVISION=1`).
- Critério de aprovação:
  - Compilação completa com `exit_code == 0`.
  - Binário `pokefirered.exe` existe, é executável x64 PE válido com base fixa `0x10000000` (ASLR desabilitado conforme `pfr_low_address_link`).
  - Zero dependências de DLLs externas faltantes (validar com `objdump -p` / `llvm-readobj`).

### Gate 3 — Validação Baseline (EN) antes de Traduzir
- Executar `ctest --output-on-failure` na pasta `build-pc/`.
- Confirmar que TODOS os testes de camada de hardware (`autotest_pc`), boot/título/áudio, overworld/batalha e save/reload passam em inglês **antes** de introduzir qualquer mudança de fonte ou idioma.
- Salvar screenshots baseline em `test-artifacts/baseline-en/`.

### Gate 4 — Fontes Bitmap e Charmap PT-BR Completo
- Mapear e auditar **todos** os caracteres necessários ao Português do Brasil:
  - Já presentes na tabela europeia (validar visualmente todos os glifos): `á é í ó ú â ê ô à ç Á É Í Ó Ú Â Ê Ô À Ç º ª`.
  - Novos glifos adicionados em slots livres (`0x40..0x43`):
    - `'ã' = 40`
    - `'õ' = 41`
    - `'Ã' = 42`
    - `'Õ' = 43`
- Desenhar os 4 glifos novos pixel-a-pixel em **todas** as folhas de fonte Latin usadas pelo jogo (`graphics/fonts/latin_normal.png`, `latin_small.png`, `latin_male.png`, `latin_female.png`, `latin_short.png`, `latin_small_fast.png`, conforme auditado no repositório) e atualizar as respectivas tabelas de largura em pixels (`src/text.c`).
- Critério de aprovação:
  - Teste unitário/visual `test_glyphs.py` renderiza um pangrama PT-BR completo (`"Atenção: ação, coração, órgão, PÕE, MÃE, pêssego, árvore, último, à, ç, Ç, º, ª"`) usando as fontes reais compiladas e gera uma imagem de prova inspecionada visualmente sem nenhum glifo corrompido, cortado ou deslocado.

### Gate 5 — Motor Bilíngue (`pt-br` / `en`) e Tradução Completa Padrão Oficial BR
- Estender `src/platform_pc/lang_pc.c`, `lang_tables_pc.c` e `config_pc.c` para suportar:
  - `language = pt-br` (padrão) e `language = en` em `config.ini`
  - Override via variável de ambiente `PFR_LANG=pt-br|en` e argumento CLI `--lang pt-br|en`
  - Dados PT-BR compilados e embutidos diretamente no executável a partir de catálogos UTF-8 versionáveis em `localization/pt_br/` (nenhum arquivo externo ou ROM externa obrigatória para jogar em PT-BR).
  - Pre-dimensionamento automático de buffers de string no build (`max(len_EN, len_PTBR)`) para zero risco de buffer overflow em runtime.
- Glossário oficial brasileiro (`localization/pt_br/glossary.json`):
  - **Nomes de Pokémon:** mantidos oficiais (`Pikachu`, `Bulbasaur`, `Charmander`, `Squirtle`, `Charizard`, etc.).
  - **Cidades/Locais:** padrão oficial BR (`Cidade de Pallet`, `Cidade de Viridian`, `Floresta de Viridian`, `Cidade de Pewter`, `Rota 1`, `Centro Pokémon`, `Loja Pokémon`, etc.).
  - **Personagens:** `Prof. Carvalho`, `Mãe`, `Red`, `Blue` (ou nomes oficiais BR da Gen 1/FireRed).
  - **Golpes, Habilidades, Tipos, Itens, Classes de Treinador, Menus, UI, Pokédex, Tela de Ajuda e Diálogos:** 100% traduzidos para PT-BR natural, respeitando limites de bytes de tabelas fixas e larguras de tela.
- Organização dos catálogos de tradução:
  - `localization/pt_br/glossary.json` (termos canônicos e regras de estilo)
  - `localization/pt_br/tables.json` (espécies/categorias Pokédex, golpes, habilidades, tipos, classes de treinador, itens, nomes de treinadores, nomes de mapas)
  - `localization/pt_br/strings_*.json` (todos os textos de UI, menus, batalhas, diálogos de mapas, Prof. Carvalho, sistema de save, PC, Pokédex, ajuda)

### Gate 6 — Auditoria Estática Automática de Tradução (`scripts/audit_ptbr.py`)
Antes de compilar/testar em runtime, o auditor estático DEVE rodar e sair com `exit_code == 0`:
1. **Cobertura de Tradução:** calcula % de strings e tabelas traduzidas; lista qualquer string pendente ou vazia acidental.
2. **Validade do Charmap:** garante que 100% dos caracteres usados existem em `charmap.txt` (zero caractere inválido ou invisível).
3. **Integridade de Códigos de Controle:** verifica correspondência exata de placeholders (`{PLAYER}`, `{RIVAL}`, `{STR_VAR_1}`, `{B_ATK_NAME_WITH_PREFIX}`, `{COLOR ...}`, `\n`, `\l`, `\p`, `$`, etc.) entre original EN e tradução PT-BR.
4. **Limites de Bytes em Tabelas Fixas:** garante que nenhum nome em `gMoveNames` (12 chars), `gAbilityNames` (12), `gTypeNames` (6), `gItems` (13), `gTrainerClassNames` (12), `gPokedexEntries.categoryName` (11), etc. estoure o tamanho da struct C.
5. **Largura em Pixels nas Caixas de Texto:** simula a renderização linha a linha com a tabela real de larguras da fonte (`gFontNormalLatinGlyphWidths`, etc.) para detectar overflow horizontal (> 208 px em diálogos padrão, > 192 px em batalha, limites específicos de menus) e excesso de linhas sem quebra `\l`/`\p`.
6. **Consistência de Glossário:** detecta termos inconsistentes ou traduções conflitantes entre menus e diálogos.

### Gate 7 — Suíte de Testes Automatizados Ponta a Ponta (`scripts/run_qa_suite.py`)
Cada execução gera uma pasta timestamped em `test-artifacts/run-<YYYYMMDD-HHMMSS>/` contendo logs, códigos de saída, WAVs, PNGs individuais, folha de contato (`contact_sheet.png`) e relatório consolidado (`report.json` + `report.md`).

#### 7.1 Matriz de Verificações Técnicas por Execução
| Categoria | O que é validado automaticamente | Critério de Aprovação |
|---|---|---|
| **Processo & Exit Code** | Código de retorno do processo OS, exceções SEH/sinais (`crash_pc.c`) | `exit_code == 0`, zero crash dumps, zero mensagens `FATAL`/`ERROR` no stderr/log |
| **Detecção de Hang / Softlock** | `PFR_HANG_EXIT=1` + timeout de watchdog externo em Python | Processo nunca trava em loop infinito ou tela preta permanente |
| **Integridade de Vídeo** | Captura de frames BMP/PNG em marcos exatos (`PFR_SHOT`) | Frames não-pretos, diversidade mínima de cores (> limiar), frames distintos entre transições de tela |
| **Integridade de Áudio** | Gravação de saída do mixer MP2K/SDL (`PFR_WAV`) | Arquivo WAV válido (44.1/48 kHz), RMS > limiar de silêncio e sem clipping severo/NaN |
| **Diferenciação PT-BR vs EN** | Mesmos marcos executados com `PFR_LANG=pt-br` e `PFR_LANG=en` | Pixels das telas de texto diferem (provando que PT-BR está ativo) enquanto EN continua 100% íntegro |
| **Validação de RAM (`PFR_PEEK`)** | Leitura de estado interno (mapa atual, coordenadas X/Y, contador de Pokémon na equipe, flags de save) | Valores correspondem exatamente ao estado esperado do gameplay |

#### 7.2 Roteiro de Comandos Automatizados In-Game (Gameplay Completo + Save/Reload)
A suíte executa sequências determinísticas de botões (`PFR_INPUT`) sem intervenção humana:

1. **Cenário T1 — Hardware HAL (`autotest_pc`):**
   - Testa BIOS SWI, DMA, Timers, Flash 128 KiB (leitura/escrita/erase/persistência), GPU/PPU e mixer de som.
2. **Cenário T2 — Boot, Intro, Título e Áudio (PT-BR e EN):**
   - Inicia `pokefirered.exe`, avança pela introdução (Game Freak + Gengar vs Nidorino), chega à tela título (Charizard), valida áudio WAV não-silencioso, pressiona `START` e captura tela do menu principal (`NOVO JOGO` / `NEW GAME`).
3. **Cenário T3 — Fluxo Completo do Novo Jogo até Cidade de Pallet:**
   - Seleciona `NOVO JOGO` → passa pelo guia de controles em PT-BR → diálogo completo do Prof. Carvalho (com captura de screenshots mostrando acentos `ã, õ, ç, á, é, ó`) → escolha de gênero → tela de nomeação do jogador e do rival → acorda no quarto (2º andar).
   - Interage/anda no quarto → desce a escada para o 1º andar → sai pela porta para a **Cidade de Pallet** (captura screenshot no overworld).
4. **Cenário T4 — Laboratório do Carvalho, Escolha do Inicial e Batalha:**
   - Caminha até o evento do mato / Laboratório do Prof. Carvalho (e também valida cena de batalha completa com ataque/HP/XP/vitória/retorno ao mapa, capturando screenshots da UI de batalha em PT-BR: `LUTAR`, `MOCHILA`, `POKÉMON`, `FUGIR`).
5. **Cenário T5 — Menus In-Game e Teste Real de SAVE + RELOAD (Ciclo em 2 Processos):**
   - **Processo 1:** No overworld jogável (com Pokémon na equipe), abre menu `START` → entra em `POKÉMON` (resumo) → entra em `MOCHILA` → entra em `CARTÃO DE TREINADOR` → seleciona `SALVAR` → confirma `SIM` → aguarda mensagem de conclusão `"salvou o jogo!"` → captura screenshot → fecha o executável com código `0`.
   - **Verificação em Disco:** Confirma que `firered.sav` foi criado, tem exatamente `131.072` bytes (128 KiB), não é todo `0xFF`/`0x00` e possui assinaturas/checksums de setores Flash válidos.
   - **Processo 2 (Cold Restart):** Abre uma **nova instância limpa** de `pokefirered.exe` apontando para o mesmo `firered.sav` → captura menu principal provando que a opção `CONTINUAR` aparece (com nome do jogador, insígnias, tempo e Pokédex) → seleciona `CONTINUAR` → passa pelo resumo `ANTERIORMENTE...` (Quest Log) → valida via screenshot + `PFR_PEEK` que o personagem retomou o controle na **mesma posição/mapa** e com a **mesma equipe** salva no Processo 1 → abre o menu `POKÉMON` e captura prova final → sai com código `0`.
6. **Cenário T6 — Teste de Execução com Janela Real (Não-Headless Smoke):**
   - Lança `pokefirered.exe` com backend de vídeo real SDL2 por alguns segundos (`PFR_EXIT_AFTER=180`), confirma criação de janela sem erro de DLL/driver/OpenGL/Direct3D e encerramento limpo (`exit_code == 0`).

### Gate 8 — Empacotamento Final & Portabilidade
- Gerar pacote pronto para jogar em `dist/Pokemon-FireRed-PTBR-PC/` contendo:
  - `pokefirered.exe` (único executável nativo autocontido — ou com DLLs estáticas linkadas, conferido)
  - `config.ini` comentado em PT-BR (padrão `language = pt-br`, controles claros e ajustáveis)
  - `LEIA-ME.txt` em PT-BR (controles, troca de idioma PT-BR/EN, local do `firered.sav`, como recompilar para Windows/Linux/macOS)
- Testar `pokefirered.exe` **diretamente da pasta `dist/` isolada** (sem acesso à pasta de build) confirmando que roda, cria `firered.sav` e carrega normalmente.

---

## 3. Protocolo para Acrescentar Coisas Novas no Futuro (Change Management)

Sempre que quisermos adicionar uma melhoria (ex.: novos recursos de PC, ajustes de tradução, gráficos traduzidos de tela título/menus, suporte a novo alvo como Linux/Android):

1. **Propor & Registrar:** Anotar a mudança desejada na seção "Backlog / Próximas Melhorias" da [Memória](file:///C:/Users/Diogo/.gemini/antigravity/brain/4b6609c3-9972-4bd3-9199-4b0ef77b07fa/memory.md).
2. **Isolamento:** Manter alterações de plataforma em `src/platform_pc/` e traduções em `localization/pt_br/` (nunca quebrar `PFR_LANG=en` nem a portabilidade CMake).
3. **Executar 1 Comando de Regressão:** Rodar o runner único (`scripts/run_all.py`) que executa em sequência:
   - `audit_ptbr.py` (Gate 6)
   - `cmake --build build-pc` (Gate 2)
   - `run_qa_suite.py` (Gate 7: PT-BR + EN + Save/Reload + Áudio + Screenshots)
4. **Inspeção Visual Obrigatória:** Abrir e inspecionar visualmente a folha de contato (`contact_sheet.png`) gerada para verificar acentos, alinhamento, caixas de texto e gráficos.
5. **Atualizar Memória:** Registrar commit/hash, métricas da suíte, bugs encontrados/corrigidos e atualizar o status no histórico de execuções da Memória.
