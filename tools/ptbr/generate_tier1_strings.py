#!/usr/bin/env python3
"""Generate localization/pt_br/strings/tier1_handcrafted.json:
100% hand-crafted, official Brazilian Portuguese (anime/TCG BR) overrides for:
  - All 109 Region Map / Location names (src/region_map.c)
  - All 25 Natures (src/pokemon_summary_screen.c)
  - All Controls Guide, Pikachu Intro, Prof. Carvalho's Speech & Save dialogs
  - All Pallet Town, Player's House 1F/2F, Rival's House & Prof. Oak's Lab core dialogues
  - All Main Menu, Start Menu, Bag, Party, Summary, Options, Trainer Card, Quest Log UI
  - All Core Battle UI & Battle Narration strings

Every single string is verified against charmap.txt, placeholder/control-code parity,
sizeof() safety, and real GBA pixel widths.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gba_text

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CATALOG_DIR = os.path.join(os.path.dirname(__file__), "en_catalog")
OUT_PATH = os.path.join(ROOT, "localization", "pt_br", "strings", "tier1_handcrafted.json")

TIER1 = {
    # =========================================================================
    # 1. ALL 109 REGION MAP / LOCATION NAMES (src/region_map.c)
    # =========================================================================
    "c:src/region_map.c:sMapsecName_PALLET_TOWN": "CIDADE DE PALLET",
    "c:src/region_map.c:sMapsecName_VIRIDIAN_CITY": "CIDADE DE VIRIDIAN",
    "c:src/region_map.c:sMapsecName_PEWTER_CITY": "CIDADE DE PEWTER",
    "c:src/region_map.c:sMapsecName_CERULEAN_CITY": "CIDADE DE CERULEAN",
    "c:src/region_map.c:sMapsecName_LAVENDER_TOWN": "VILA DE LAVENDER",
    "c:src/region_map.c:sMapsecName_VERMILION_CITY": "CIDADE DE VERMILION",
    "c:src/region_map.c:sMapsecName_CELADON_CITY": "CIDADE DE CELADON",
    "c:src/region_map.c:sMapsecName_FUCHSIA_CITY": "CIDADE DE FUCHSIA",
    "c:src/region_map.c:sMapsecName_CINNABAR_ISLAND": "ILHA CINNABAR",
    "c:src/region_map.c:sMapsecName_INDIGO_PLATEAU": "PLANALTO ÍNDIGO",
    "c:src/region_map.c:sMapsecName_SAFFRON_CITY": "CIDADE DE SAFFRON",
    "c:src/region_map.c:sMapsecName_ROUTE_4_Clone": "ROTA 4",
    "c:src/region_map.c:sMapsecName_ROUTE_10_Clone": "ROTA 10",
    "c:src/region_map.c:sMapsecName_ROUTE_1": "ROTA 1",
    "c:src/region_map.c:sMapsecName_ROUTE_2": "ROTA 2",
    "c:src/region_map.c:sMapsecName_ROUTE_3": "ROTA 3",
    "c:src/region_map.c:sMapsecName_ROUTE_4": "ROTA 4",
    "c:src/region_map.c:sMapsecName_ROUTE_5": "ROTA 5",
    "c:src/region_map.c:sMapsecName_ROUTE_6": "ROTA 6",
    "c:src/region_map.c:sMapsecName_ROUTE_7": "ROTA 7",
    "c:src/region_map.c:sMapsecName_ROUTE_8": "ROTA 8",
    "c:src/region_map.c:sMapsecName_ROUTE_9": "ROTA 9",
    "c:src/region_map.c:sMapsecName_ROUTE_10": "ROTA 10",
    "c:src/region_map.c:sMapsecName_ROUTE_11": "ROTA 11",
    "c:src/region_map.c:sMapsecName_ROUTE_12": "ROTA 12",
    "c:src/region_map.c:sMapsecName_ROUTE_13": "ROTA 13",
    "c:src/region_map.c:sMapsecName_ROUTE_14": "ROTA 14",
    "c:src/region_map.c:sMapsecName_ROUTE_15": "ROTA 15",
    "c:src/region_map.c:sMapsecName_ROUTE_16": "ROTA 16",
    "c:src/region_map.c:sMapsecName_ROUTE_17": "ROTA 17",
    "c:src/region_map.c:sMapsecName_ROUTE_18": "ROTA 18",
    "c:src/region_map.c:sMapsecName_ROUTE_19": "ROTA 19",
    "c:src/region_map.c:sMapsecName_ROUTE_20": "ROTA 20",
    "c:src/region_map.c:sMapsecName_ROUTE_21": "ROTA 21",
    "c:src/region_map.c:sMapsecName_ROUTE_22": "ROTA 22",
    "c:src/region_map.c:sMapsecName_ROUTE_23": "ROTA 23",
    "c:src/region_map.c:sMapsecName_ROUTE_24": "ROTA 24",
    "c:src/region_map.c:sMapsecName_ROUTE_25": "ROTA 25",
    "c:src/region_map.c:sMapsecName_VIRIDIAN_FOREST": "FLORESTA VIRIDIAN",
    "c:src/region_map.c:sMapsecName_MT__MOON": "MONTE LUA",
    "c:src/region_map.c:sMapsecName_S_S__ANNE": "S.S. ANNE",
    "c:src/region_map.c:sMapsecName_UNDERGROUND_PATH": "PASSAGEM SUBT.",
    "c:src/region_map.c:sMapsecName_UNDERGROUND_PATH_Clone": "PASSAGEM SUBT.",
    "c:src/region_map.c:sMapsecName_DIGLETT_S_CAVE": "CAVERNA DIGLETT",
    "c:src/region_map.c:sMapsecName_VICTORY_ROAD": "ESTRADA VITÓRIA",
    "c:src/region_map.c:sMapsecName_ROCKET_HIDEOUT": "ESCONDERIJO ROCKET",
    "c:src/region_map.c:sMapsecName_SILPH_CO_": "SILPH S.A.",
    "c:src/region_map.c:sMapsecName_POK__MON_MANSION": "MANSÃO POKÉMON",
    "c:src/region_map.c:sMapsecName_SAFARI_ZONE": "ZONA SAFÁRI",
    "c:src/region_map.c:sMapsecName_POK__MON_LEAGUE": "LIGA POKÉMON",
    "c:src/region_map.c:sMapsecName_ROCK_TUNNEL": "TÚNEL ROCHOSO",
    "c:src/region_map.c:sMapsecName_SEAFOAM_ISLANDS": "ILHAS ESPUMA MAR",
    "c:src/region_map.c:sMapsecName_POK__MON_TOWER": "TORRE POKÉMON",
    "c:src/region_map.c:sMapsecName_CERULEAN_CAVE": "CAVERNA CERULEAN",
    "c:src/region_map.c:sMapsecName_POWER_PLANT": "USINA ELÉTRICA",
    "c:src/region_map.c:sMapsecName_ONE_ISLAND": "ILHA UM",
    "c:src/region_map.c:sMapsecName_TWO_ISLAND": "ILHA DOIS",
    "c:src/region_map.c:sMapsecName_THREE_ISLAND": "ILHA TRÊS",
    "c:src/region_map.c:sMapsecName_FOUR_ISLAND": "ILHA QUATRO",
    "c:src/region_map.c:sMapsecName_FIVE_ISLAND": "ILHA CINCO",
    "c:src/region_map.c:sMapsecName_SEVEN_ISLAND": "ILHA SETE",
    "c:src/region_map.c:sMapsecName_SIX_ISLAND": "ILHA SEIS",
    "c:src/region_map.c:sMapsecName_KINDLE_ROAD": "ESTRADA BRASA",
    "c:src/region_map.c:sMapsecName_TREASURE_BEACH": "PRAIA DO TESOURO",
    "c:src/region_map.c:sMapsecName_CAPE_BRINK": "CABO BRINK",
    "c:src/region_map.c:sMapsecName_BOND_BRIDGE": "PONTE DOS LAÇOS",
    "c:src/region_map.c:sMapsecName_THREE_ISLE_PORT": "PORTO ILHA TRÊS",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_6": "ILHA SEVII 6",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_7": "ILHA SEVII 7",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_8": "ILHA SEVII 8",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_9": "ILHA SEVII 9",
    "c:src/region_map.c:sMapsecName_RESORT_GORGEOUS": "RESORT ESPLÊNDIDO",
    "c:src/region_map.c:sMapsecName_WATER_LABYRINTH": "LABIRINTO AQUÁT.",
    "c:src/region_map.c:sMapsecName_FIVE_ISLE_MEADOW": "PRADO ILHA CINCO",
    "c:src/region_map.c:sMapsecName_MEMORIAL_PILLAR": "PILAR MEMORIAL",
    "c:src/region_map.c:sMapsecName_OUTCAST_ISLAND": "ILHA DO EXÍLIO",
    "c:src/region_map.c:sMapsecName_GREEN_PATH": "CAMINHO VERDE",
    "c:src/region_map.c:sMapsecName_WATER_PATH": "CAMINHO DAS ÁGUAS",
    "c:src/region_map.c:sMapsecName_RUIN_VALLEY": "VALE DAS RUÍNAS",
    "c:src/region_map.c:sMapsecName_TRAINER_TOWER": "TORRE TREINADORES",
    "c:src/region_map.c:sMapsecName_CANYON_ENTRANCE": "ENTRADA DO CÂNION",
    "c:src/region_map.c:sMapsecName_SEVAULT_CANYON": "CÂNION SEVAULT",
    "c:src/region_map.c:sMapsecName_TANOBY_RUINS": "RUÍNAS TANOBY",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_22": "ILHA SEVII 22",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_23": "ILHA SEVII 23",
    "c:src/region_map.c:sMapsecName_SEVII_ISLE_24": "ILHA SEVII 24",
    "c:src/region_map.c:sMapsecName_NAVEL_ROCK": "ROCHA NAVEL",
    "c:src/region_map.c:sMapsecName_MT__EMBER": "MONTE BRASA",
    "c:src/region_map.c:sMapsecName_BERRY_FOREST": "FLORESTA FRUTAS",
    "c:src/region_map.c:sMapsecName_ICEFALL_CAVE": "CAVERNA GELO",
    "c:src/region_map.c:sMapsecName_ROCKET_WAREHOUSE": "DEPÓSITO ROCKET",
    "c:src/region_map.c:sMapsecName_TRAINER_TOWER_Clone": "TORRE TREINADORES",
    "c:src/region_map.c:sMapsecName_DOTTED_HOLE": "BURACO PONTILHADO",
    "c:src/region_map.c:sMapsecName_LOST_CAVE": "CAVERNA PERDIDA",
    "c:src/region_map.c:sMapsecName_PATTERN_BUSH": "MATA PADRÃO",
    "c:src/region_map.c:sMapsecName_ALTERING_CAVE": "CAVERNA MUTANTE",
    "c:src/region_map.c:sMapsecName_TANOBY_CHAMBERS": "CÂMARAS TANOBY",
    "c:src/region_map.c:sMapsecName_THREE_ISLE_PATH": "TRILHA ILHA TRÊS",
    "c:src/region_map.c:sMapsecName_TANOBY_KEY": "CHAVE TANOBY",
    "c:src/region_map.c:sMapsecName_BIRTH_ISLAND": "ILHA DO NASCER",
    "c:src/region_map.c:sMapsecName_MONEAN_CHAMBER": "CÂMARA MONEAN",
    "c:src/region_map.c:sMapsecName_LIPTOO_CHAMBER": "CÂMARA LIPTOO",
    "c:src/region_map.c:sMapsecName_WEEPTH_CHAMBER": "CÂMARA WEEPTH",
    "c:src/region_map.c:sMapsecName_DILFORD_CHAMBER": "CÂMARA DILFORD",
    "c:src/region_map.c:sMapsecName_SCUFIB_CHAMBER": "CÂMARA SCUFIB",
    "c:src/region_map.c:sMapsecName_RIXY_CHAMBER": "CÂMARA RIXY",
    "c:src/region_map.c:sMapsecName_VIAPOIS_CHAMBER": "CÂMARA VIAPOIS",
    "c:src/region_map.c:sMapsecName_EMBER_SPA": "TERMAS BRASA",
    "c:src/region_map.c:sMapsecName_CELADON_DEPT_": "LOJA CELADON",

    # =========================================================================
    # 2. ALL 25 NATURES (src/pokemon_summary_screen.c)
    # =========================================================================
    "c:src/pokemon_summary_screen.c:sHardyNatureName": "RESISTENTE",
    "c:src/pokemon_summary_screen.c:sLonelyNatureName": "SOLITÁRIO",
    "c:src/pokemon_summary_screen.c:sBraveNatureName": "CORAJOSO",
    "c:src/pokemon_summary_screen.c:sAdamantNatureName": "FIRME",
    "c:src/pokemon_summary_screen.c:sNaughtyNatureName": "TRAVESSO",
    "c:src/pokemon_summary_screen.c:sBoldNatureName": "OUSADO",
    "c:src/pokemon_summary_screen.c:sDocileNatureName": "DÓCIL",
    "c:src/pokemon_summary_screen.c:sRelaxedNatureName": "RELAXADO",
    "c:src/pokemon_summary_screen.c:sImpishNatureName": "LEVADO",
    "c:src/pokemon_summary_screen.c:sLaxNatureName": "FOLGADO",
    "c:src/pokemon_summary_screen.c:sTimidNatureName": "TÍMIDO",
    "c:src/pokemon_summary_screen.c:sHastyNatureName": "APRESSADO",
    "c:src/pokemon_summary_screen.c:sSeriousNatureName": "SÉRIO",
    "c:src/pokemon_summary_screen.c:sJollyNatureName": "ALEGRE",
    "c:src/pokemon_summary_screen.c:sNaiveNatureName": "INGÊNUO",
    "c:src/pokemon_summary_screen.c:sModestNatureName": "MODESTO",
    "c:src/pokemon_summary_screen.c:sMildNatureName": "AMENO",
    "c:src/pokemon_summary_screen.c:sQuietNatureName": "QUIETO",
    "c:src/pokemon_summary_screen.c:sBashfulNatureName": "ACANHADO",
    "c:src/pokemon_summary_screen.c:sRashNatureName": "IMPULSIVO",
    "c:src/pokemon_summary_screen.c:sCalmNatureName": "CALMO",
    "c:src/pokemon_summary_screen.c:sGentleNatureName": "GENTIL",
    "c:src/pokemon_summary_screen.c:sSassyNatureName": "ATREVDO",
    "c:src/pokemon_summary_screen.c:sCarefulNatureName": "CUIDADOSO",
    "c:src/pokemon_summary_screen.c:sQuirkyNatureName": "PECULIAR",

    # =========================================================================
    # 3. MAIN MENU, START MENU, BAG, PARTY, SUMMARY, OPTIONS, CARD, QUEST LOG
    # =========================================================================
    "c:src/strings.c:gText_EggNickname": "OVO",
    "c:src/strings.c:gText_MenuPokemon": "POKÉMON",
    "c:src/strings.c:gText_NewGame": "NOVO JOGO",
    "c:src/strings.c:gText_Continue": "CONTINUAR",
    "c:src/strings.c:gText_MainMenuTime": "TEMPO",
    "c:src/strings.c:gText_Boy": "GAROTO",
    "c:src/strings.c:gText_Girl": "GAROTA",
    "c:src/strings.c:gText_YesNo": "SIM\\nNÃO",
    "c:src/strings.c:gText_MenuPokedex": "POKÉDEX",
    "c:src/strings.c:gText_MenuBag": "MOCHILA",
    "c:src/strings.c:gText_MenuSave": "SALVAR",
    "c:src/strings.c:gText_MenuOption": "OPÇÕES",
    "c:src/strings.c:gText_MenuExit": "SAIR",
    "c:src/strings.c:gText_MenuRetire": "SAIR SAFÁRI",
    "c:src/strings.c:gSaveStatName_Player": "JOGADOR",
    "c:src/strings.c:gSaveStatName_Badges": "INSÍGNIAS",
    "c:src/strings.c:gSaveStatName_Pokedex": "POKÉDEX",
    "c:src/strings.c:gSaveStatName_Time": "TEMPO",
    "c:src/strings.c:gText_CloseBag": "FECHAR MOCHILA",
    "c:src/strings.c:gText_Items2": "ITENS",
    "c:src/strings.c:gText_PokeBalls2": "POKÉ BOLAS",
    "c:src/strings.c:gText_KeyItems2": "ITENS-CHAVE",
    "c:src/strings.c:gOtherText_Use": "USAR",
    "c:src/strings.c:gOtherText_Toss": "DESCARTAR",
    "c:src/strings.c:gOtherText_Register": "REGISTRAR",
    "c:src/strings.c:gOtherText_Give": "DAR",
    "c:src/strings.c:gOtherText_Exit": "SAIR",
    "c:src/strings.c:gText_Summary5": "RESUMO",
    "c:src/strings.c:gText_ChoosePokemon": "Escolha um POKÉMON.",
    "c:src/strings.c:gText_ChoosePokemon2": "Escolha um POKÉMON.",
    "c:src/strings.c:gText_DoWhatWithPokemon": "O que fazer com este {PKMN}?",
    "c:src/strings.c:gText_UseOnWhichPokemon": "Usar em qual POKÉMON?",
    "c:src/strings.c:gText_GiveToWhichPokemon": "Dar para qual POKÉMON?",
    "c:src/strings.c:gText_TeachWhichPokemon": "Ensinar a qual POKÉMON?",
    "c:src/strings.c:gText_ChoosePokemonCancel": "Escolha um POKÉMON ou VOLTAR.",
    "c:src/strings.c:gText_PokeSum_Item_None": "NENHUM",
    "c:src/strings.c:gText_PokeSum_PageName_PokemonInfo": "INFO POKÉMON",
    "c:src/strings.c:gText_PokeSum_PageName_PokemonSkills": "ATRIBUTOS",
    "c:src/strings.c:gText_PokeSum_PageName_KnownMoves": "GOLPES",
    "c:src/strings.c:gText_PokeSum_NoData": "Sem dados",
    "c:src/strings.c:gText_PokeSum_ExpPoints": "PONTOS EXP.",
    "c:src/strings.c:gText_PokeSum_NextLv": "PRÓX. NV.",
    "c:src/strings.c:gText_PokeSum_Controls_PageCancel": "{DPAD_RIGHT}PÁG. {A_BUTTON}VOLTAR",
    "c:src/strings.c:gText_PokeSum_Controls_Cancel": "{A_BUTTON}VOLTAR",
    "c:src/strings.c:gText_PokeSum_Controls_Page": "{DPAD_LEFTRIGHT}PÁG.",
    "c:src/strings.c:gText_PokeSum_Controls_PageDetail": "{DPAD_LEFT}PÁG. {A_BUTTON}DETALHE",
    "c:src/strings.c:gText_PokeSum_Controls_PickSwitch": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}TROCAR",
    "c:src/strings.c:gText_PokeSum_Controls_Pick": "{DPAD_UPDOWN}ESCOLHER",
    "c:src/strings.c:gText_PokeSum_Controls_PickDelete": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}APAGAR",
    "c:src/strings.c:gText_TrainerCardName": "NOME: ",
    "c:src/strings.c:gText_TrainerCardIDNo": "IDNº",
    "c:src/strings.c:gText_TrainerCardMoney": "DINHEIRO",
    "c:src/strings.c:gText_TrainerCardPokedex": "POKÉDEX",
    "c:src/strings.c:gText_TrainerCardTime": "TEMPO",
    "c:src/strings.c:gText_Var1sTrainerCard": " - CARTÃO",
    "c:src/strings.c:gText_PokemonTrades": "TROCAS POKÉMON",
    "c:src/strings.c:gText_Option": "OPÇÕES",
    "c:src/strings.c:gText_OptionMenuCancel": "VOLTAR",
    "c:src/strings.c:gText_TextSpeed": "VEL. TEXTO",
    "c:src/strings.c:gText_BattleScene": "ANIMAÇÃO",
    "c:src/strings.c:gText_BattleStyle": "ESTILO LUTA",
    "c:src/strings.c:gText_Sound": "SOM",
    "c:src/strings.c:gText_ButtonMode": "BOTÕES",
    "c:src/strings.c:gText_Frame": "MOLDURA",
    "c:src/strings.c:gText_TextSpeedSlow": "LENTO",
    "c:src/strings.c:gText_TextSpeedMid": "MÉDIO",
    "c:src/strings.c:gText_TextSpeedFast": "RÁPIDO",
    "c:src/strings.c:gText_BattleSceneOn": "LIG.",
    "c:src/strings.c:gText_BattleSceneOff": "DESL.",
    "c:src/strings.c:gText_BattleStyleShift": "TROCAR",
    "c:src/strings.c:gText_BattleStyleSet": "FIXO",
    "c:src/strings.c:gText_SoundMono": "MONO",
    "c:src/strings.c:gText_SoundStereo": "ESTÉREO",
    "c:src/strings.c:gText_FrameType": "TIPO",
    "c:src/strings.c:gText_PickSwitchCancel": "{DPAD_UPDOWN}ESCOLHER {DPAD_LEFTRIGHT}MUDAR {A_BUTTON}{B_BUTTON}VOLTAR",
    "c:src/strings.c:gStartMenuDesc_Pokedex": "Registra segredos dos POKÉMON\\nao encontrá-los ou capturá-los.",
    "c:src/strings.c:gStartMenuDesc_Pokemon": "Veja e organize os POKÉMON que\\nestão viajando na sua equipe.",
    "c:src/strings.c:gStartMenuDesc_Bag": "Equipada com bolsos para guardar\\nitens comprados ou encontrados.",
    "c:src/strings.c:gStartMenuDesc_Player": "Confira seu dinheiro e outros\\ndados da sua aventura.",
    "c:src/strings.c:gStartMenuDesc_Save": "Salve seu jogo com o registro\\ncompleto do seu progresso.",
    "c:src/strings.c:gStartMenuDesc_Option": "Ajuste opções do jogo como\\nvelocidade do texto e som.",
    "c:src/strings.c:gStartMenuDesc_Exit": "Fechar esta janela de MENU.",
    "c:src/strings.c:gStartMenuDesc_Retire": "Sair do JOGO SAFÁRI e voltar\\nao balcão de entrada.",
    "c:src/strings.c:gText_QuestLog_PreviouslyOnYourQuest": "Anteriormente na sua jornada…",
    "c:src/strings.c:gText_QuestLog_SavedGameAtLocation": "E {PLAYER} salvou o jogo neste\\nlocal: {STR_VAR_1}.",
    "c:src/strings.c:gText_SaveFileCorrupted": "O arquivo de save está corrompido.\\pO arquivo anterior será\\ncarregado.",
    "c:src/strings.c:gText_SaveFileHasBeenDeleted": "O arquivo de save foi apagado…",
    "c:src/strings.c:gText_ClosePokedex": "FECHAR POKÉDEX",
    "c:src/strings.c:gText_PokedexTableOfContents": "POKÉDEX   ÍNDICE",
    "c:src/strings.c:gText_PokemonListNoColor": "LISTA DE POKÉMON",
    "c:src/strings.c:gText_SearchNoColor": "BUSCAR",
    "c:src/strings.c:gText_UPDOWNPick_ABUTTONBBUTTONCancel": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}{B_BUTTON}VOLTAR",
    "c:src/strings.c:gText_ABUTTONExit": "{A_BUTTON}SAIR",
    "c:src/strings.c:gText_BButtonCancel": "{B_BUTTON}VOLTAR",
    "c:src/strings.c:gText_PickOKExit": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}OK {B_BUTTON}VOLTAR",
    "c:src/strings.c:gText_PickOKCancel": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}OK {B_BUTTON}SAIR",
    "c:src/strings.c:gText_InBagVar1": "NA MOCHILA:{FONT_SMALL} {STR_VAR_1}",
    "c:src/strings.c:gText_GoBackToThePreviousMenu": "Voltar ao menu\\nanterior.",
    "c:src/strings.c:gText_Exit": "SAIR",
    "c:src/strings.c:gText_Exit3": "SAIR",
    "c:src/strings.c:gText_Toss": "DESCARTAR",
    "c:src/strings.c:gText_Register": "REGISTRAR",
    "c:src/strings.c:gText_Register2": "REGISTRAR",
    "c:src/strings.c:gText_Controls": "CONTROLES",
    "c:src/strings.c:gText_ABUTTONNext": "{A_BUTTON}PRÓX.",
    "c:src/strings.c:gText_ABUTTONNext_BBUTTONBack": "{A_BUTTON}PRÓX. {B_BUTTON}VOLT.",
    "c:src/strings.c:gText_UPDOWNPick_ABUTTONNext_BBUTTONBack": "{DPAD_UPDOWN}ESCOLHER {A_BUTTON}PRÓX. {B_BUTTON}VOLTAR",
    "c:src/strings.c:gText_NextDataCancel": "{A_BUTTON}PRÓX. {B_BUTTON}VOLTAR",
    "c:src/strings.c:gText_Next": "{A_BUTTON}PRÓX.",
    "c:src/strings.c:gText_YourName": "SEU NOME?",
    "c:src/strings.c:gText_RivalsName": "NOME DO RIVAL?",
    "c:src/strings.c:gText_MoveOkBack": "{DPAD_ANY}MOVER {A_BUTTON}OK {B_BUTTON}VOLT.",
    "c:src/strings.c:gText_HelpSystemControls_A_Next": "{A_BUTTON}PRÓX.",
    "c:src/strings.c:gText_PickFlipPageCheckCancel": "{DPAD_LEFTRIGHT}ESC.{PLUS}PÁG. {A_BUTTON}VER {B_BUTTON}VOLT.",
    "c:src/strings.c:gText_CantDismountBike": "Não pode descer da BICI aqui.{PAUSE_UNTIL_PRESS}",
    "c:src/strings.c:gText_AnythingElseICanHelp": "Posso ajudar em algo mais?",
    "c:src/strings.c:gText_PCMailboxFull": "CAIXA DE CARTAS do PC cheia.{PAUSE_UNTIL_PRESS}",
    "c:src/strings.c:gText_JustOnePkmn": "Não pode guardar o último POKÉMON!",
    "c:src/strings.c:gText_MaxTwoTwelveLetterPhrases": "Máx. duas frases de 12 letras.",
    "c:src/strings.c:gText_AllTextBeingEditedWill": "Todo o texto editado será",
    "c:src/strings.c:gText_BerryPickingResults": "Resultados da COLHEITA DE FRUTAS!",
    "c:src/strings.c:gText_Badges": "INSÍGNIAS",
    "c:src/strings.c:gText_Boulderbadge": "INSÍGNIA ROCHA",
    "c:src/strings.c:gText_Cascadebadge": "INSÍGNIA CASCATA",
    "c:src/strings.c:gText_Thunderbadge": "INSÍGNIA TROVÃO",
    "c:src/strings.c:gText_Rainbowbadge": "INSÍGNIA ARCO-ÍRIS",
    "c:src/strings.c:gText_Soulbadge": "INSÍGNIA ALMA",
    "c:src/strings.c:gText_Marshbadge": "INSÍGNIA PÂNTANO",
    "c:src/strings.c:gText_Volcanobadge": "INSÍGNIA VULCÃO",
    "c:src/strings.c:gText_Earthbadge": "INSÍGNIA TERRA",
    "c:src/strings.c:gText_BoulderBadge": "INSÍGNIA ROCHA",
    "c:src/strings.c:gText_CascadeBadge": "INSÍGNIA CASCATA",
    "c:src/strings.c:gText_ThunderBadge": "INSÍGNIA TROVÃO",
    "c:src/strings.c:gText_RainbowBadge": "INSÍGNIA ARCO-ÍRIS",
    "c:src/strings.c:gText_SoulBadge": "INSÍGNIA ALMA",
    "c:src/strings.c:gText_MarshBadge": "INSÍGNIA PÂNTANO",
    "c:src/strings.c:gText_VolcanoBadge": "INSÍGNIA VULCÃO",
    "c:src/strings.c:gText_EarthBadge": "INSÍGNIA TERRA",
    "c:src/strings.c:gText_QuestLog_RestedAtHome": "{PLAYER} descansou bem em casa.",
    "c:src/strings.c:gText_PokeSum_Met": "Natureza {DYNAMIC 0x00}.\\nEncontrado em {DYNAMIC 0x02} no {LV_2} {DYNAMIC 0x01}.",
    "c:src/strings.c:gText_PokeSum_Met_BoldGentleGrammar": "Natureza {DYNAMIC 0x00}.\\nEncontrado em {DYNAMIC 0x02} no {LV_2} {DYNAMIC 0x01}.",
    "c:src/strings.c:gText_PokeSum_MetInATrade": "Natureza {DYNAMIC 0x00}.\\nObtido em uma troca.",
    "c:src/strings.c:gText_PokeSum_MetInATrade_BoldGentleGrammar": "Natureza {DYNAMIC 0x00}.\\nObtido em uma troca.",

    # =========================================================================
    # 3B. ALL 78 CONCISE 1-LINE ABILITY DESCRIPTIONS (src/battle_main.c)
    # =========================================================================
    "c:src/battle_main.c:sNoneDescription": "Sem habilidade especial.",
    "c:src/battle_main.c:sStenchDescription": "Ajuda a afastar selvagens.",
    "c:src/battle_main.c:sDrizzleDescription": "Invoca chuva na batalha.",
    "c:src/battle_main.c:sSpeedBoostDescription": "Aumenta VEL. aos poucos.",
    "c:src/battle_main.c:sBattleArmorDescription": "Bloqueia acertos críticos.",
    "c:src/battle_main.c:sSturdyDescription": "Anula golpes de nocaute.",
    "c:src/battle_main.c:sDampDescription": "Impede autodestruição.",
    "c:src/battle_main.c:sLimberDescription": "Previne paralisia.",
    "c:src/battle_main.c:sSandVeilDescription": "Sobe evasão na tempestade.",
    "c:src/battle_main.c:sStaticDescription": "Paralisa ao contato.",
    "c:src/battle_main.c:sVoltAbsorbDescription": "Converte choque em HP.",
    "c:src/battle_main.c:sWaterAbsorbDescription": "Converte água em HP.",
    "c:src/battle_main.c:sObliviousDescription": "Previne paixão.",
    "c:src/battle_main.c:sCloudNineDescription": "Anula efeitos do clima.",
    "c:src/battle_main.c:sCompoundEyesDescription": "Aumenta a precisão.",
    "c:src/battle_main.c:sInsomniaDescription": "Previne o sono.",
    "c:src/battle_main.c:sColorChangeDescription": "Muda para o tipo do golpe.",
    "c:src/battle_main.c:sImmunityDescription": "Previne envenenamento.",
    "c:src/battle_main.c:sFlashFireDescription": "Fortalece se ating. por fogo.",
    "c:src/battle_main.c:sShieldDustDescription": "Evita efeitos secundários.",
    "c:src/battle_main.c:sOwnTempoDescription": "Previne confusão.",
    "c:src/battle_main.c:sSuctionCupsDescription": "Fixa o corpo no chão.",
    "c:src/battle_main.c:sIntimidateDescription": "Reduz o ATAQUE do rival.",
    "c:src/battle_main.c:sShadowTagDescription": "Impede a fuga do rival.",
    "c:src/battle_main.c:sRoughSkinDescription": "Fere quem encostar.",
    "c:src/battle_main.c:sWonderGuardDescription": "Só sofre super efetivos.",
    "c:src/battle_main.c:sLevitateDescription": "Imune a golpes de TERRA.",
    "c:src/battle_main.c:sEffectSporeDescription": "Solta esporos ao contato.",
    "c:src/battle_main.c:sSynchronizeDescription": "Passa problemas de status.",
    "c:src/battle_main.c:sClearBodyDescription": "Impede queda de atributos.",
    "c:src/battle_main.c:sNaturalCureDescription": "Cura status ao trocar.",
    "c:src/battle_main.c:sLightningRodDescription": "Atrai golpes elétricos.",
    "c:src/battle_main.c:sSereneGraceDescription": "Favorece efeitos extras.",
    "c:src/battle_main.c:sSwiftSwimDescription": "Sobe VEL. na chuva.",
    "c:src/battle_main.c:sChlorophyllDescription": "Sobe VEL. sob o sol.",
    "c:src/battle_main.c:sIlluminateDescription": "Mais encontros selvagens.",
    "c:src/battle_main.c:sTraceDescription": "Copia a habilidade rival.",
    "c:src/battle_main.c:sHugePowerDescription": "Aumenta o ATAQUE.",
    "c:src/battle_main.c:sPoisonPointDescription": "Envenena ao contato.",
    "c:src/battle_main.c:sInnerFocusDescription": "Impede hesitação.",
    "c:src/battle_main.c:sMagmaArmorDescription": "Previne congelamento.",
    "c:src/battle_main.c:sWaterVeilDescription": "Previne queimaduras.",
    "c:src/battle_main.c:sMagnetPullDescription": "Prende POKÉMON de AÇO.",
    "c:src/battle_main.c:sSoundproofDescription": "Imune a golpes sonoros.",
    "c:src/battle_main.c:sRainDishDescription": "Recupera HP na chuva.",
    "c:src/battle_main.c:sSandStreamDescription": "Invoca temp. de areia.",
    "c:src/battle_main.c:sPressureDescription": "Gasta mais PP do rival.",
    "c:src/battle_main.c:sThickFatDescription": "Protege contra fogo e gelo.",
    "c:src/battle_main.c:sEarlyBirdDescription": "Acorda mais rápido.",
    "c:src/battle_main.c:sFlameBodyDescription": "Queima ao contato.",
    "c:src/battle_main.c:sRunAwayDescription": "Facilita a fuga.",
    "c:src/battle_main.c:sKeenEyeDescription": "Impede perda de precisão.",
    "c:src/battle_main.c:sHyperCutterDescription": "Impede queda de ATAQUE.",
    "c:src/battle_main.c:sPickupDescription": "Pode coletar itens.",
    "c:src/battle_main.c:sTruantDescription": "Age a cada dois turnos.",
    "c:src/battle_main.c:sHustleDescription": "Troca precisão por força.",
    "c:src/battle_main.c:sCuteCharmDescription": "Apaixona ao contato.",
    "c:src/battle_main.c:sPlusDescription": "Fortalece com MENOS.",
    "c:src/battle_main.c:sMinusDescription": "Fortalece com MAIS.",
    "c:src/battle_main.c:sForecastDescription": "Muda conforme o clima.",
    "c:src/battle_main.c:sStickyHoldDescription": "Impede roubo de item.",
    "c:src/battle_main.c:sShedSkinDescription": "Pode curar status na muda.",
    "c:src/battle_main.c:sGutsDescription": "Sobe ATQ. com status ruim.",
    "c:src/battle_main.c:sMarvelScaleDescription": "Sobe DEF. com status ruim.",
    "c:src/battle_main.c:sLiquidOozeDescription": "Drenar causa dano.",
    "c:src/battle_main.c:sOvergrowDescription": "Fortalece GRAMA em apuros.",
    "c:src/battle_main.c:sBlazeDescription": "Fortalece FOGO em apuros.",
    "c:src/battle_main.c:sTorrentDescription": "Fortalece ÁGUA em apuros.",
    "c:src/battle_main.c:sSwarmDescription": "Fortalece INSETO em apuros.",
    "c:src/battle_main.c:sRockHeadDescription": "Previne dano de recuo.",
    "c:src/battle_main.c:sDroughtDescription": "Invoca sol forte na luta.",
    "c:src/battle_main.c:sArenaTrapDescription": "Impede a fuga do rival.",
    "c:src/battle_main.c:sVitalSpiritDescription": "Previne o sono.",
    "c:src/battle_main.c:sWhiteSmokeDescription": "Impede queda de atributos.",
    "c:src/battle_main.c:sPurePowerDescription": "Aumenta o ATAQUE.",
    "c:src/battle_main.c:sShellArmorDescription": "Bloqueia acertos críticos.",
    "c:src/battle_main.c:sCacophonyDescription": "Imune a golpes sonoros.",
    "c:src/battle_main.c:sAirLockDescription": "Anula efeitos do clima.",

    # =========================================================================
    # 4. CORE BATTLE UI & BATTLE MESSAGES (src/battle_message.c)
    # =========================================================================
    "c:src/battle_message.c:gText_BattleMenu": "{RAW FC 05 05}{RAW FC 04 0D 0E 0F}LUTAR{RAW FC 13 38}BOLSA\\nPOKÉMON{RAW FC 13 38}FUGIR",
    "c:src/battle_message.c:gText_SafariZoneMenu": "{RAW FC 05 05}{RAW FC 04 0D 0E 0F}BOLA{RAW FC 13 38}ISCA\\nPEDRA{RAW FC 13 38}FUGIR",
    "c:src/battle_message.c:gText_MoveInterfaceType": "TIPO/",
    "c:src/battle_message.c:gText_BattleYesNoChoice": "{RAW FC 05 05}{RAW FC 04 0D 0E 0F}Sim\\nNão",
    "c:src/battle_message.c:gText_WhatWillPkmnDo": "O que {B_ACTIVE_NAME_WITH_PREFIX}\\nvai fazer?",
    "c:src/battle_message.c:gText_WhatWillPlayerThrow": "O que {B_PLAYER_NAME}\\nvai jogar?",
    "c:src/battle_message.c:gText_WhatWillOldManDo": "O que o velho\\nvai fazer?",
    "c:src/battle_message.c:sText_WildPkmnAppeared": "Um {B_OPPONENT_MON1_NAME} selvagem\\napareceu!\\p",
    "c:src/battle_message.c:sText_WildPkmnAppeared2": "Um {B_OPPONENT_MON1_NAME} selvagem\\napareceu!\\p",
    "c:src/battle_message.c:sText_WildPkmnAppearedPause": "Um {B_OPPONENT_MON1_NAME} selvagem\\napareceu!{RAW FC 08 7F}",
    "c:src/battle_message.c:sText_TwoWildPkmnAppeared": "{B_OPPONENT_MON1_NAME} e {B_OPPONENT_MON2_NAME}\\nselvagens apareceram!\\p",
    "c:src/battle_message.c:sText_Trainer1WantsToBattle": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nquer batalhar!\\p",
    "c:src/battle_message.c:sText_Trainer1SentOutPkmn": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nenviou {B_OPPONENT_MON1_NAME}!{RAW FC 08 3C}",
    "c:src/battle_message.c:sText_Trainer1SentOutTwoPkmn": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nenviou {B_OPPONENT_MON1_NAME} e {B_OPPONENT_MON2_NAME}!{RAW FC 08 3C}",
    "c:src/battle_message.c:sText_Trainer1SentOutPkmn2": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nenviou {B_BUFF1}!",
    "c:src/battle_message.c:sText_GoPkmn": "Vai! {B_PLAYER_MON1_NAME}!",
    "c:src/battle_message.c:sText_GoPkmn2": "Vai! {B_BUFF1}!",
    "c:src/battle_message.c:sText_AttackerUsedX": "{B_ATK_NAME_WITH_PREFIX} usou\\n{B_BUFF2}",
    "c:src/battle_message.c:sText_AttackMissed": "O ataque de {B_ATK_NAME_WITH_PREFIX}\\nerrou!",
    "c:src/battle_message.c:sText_ItDoesntAffect": "Não afeta\\n{B_DEF_NAME_WITH_PREFIX}…",
    "c:src/battle_message.c:sText_AttackerFainted": "{B_ATK_NAME_WITH_PREFIX}\\ndesmaiou!\\p",
    "c:src/battle_message.c:sText_TargetFainted": "{B_DEF_NAME_WITH_PREFIX}\\ndesmaiou!\\p",
    "c:src/battle_message.c:sText_CriticalHit": "Um acerto crítico!",
    "c:src/battle_message.c:sText_NotVeryEffective": "Não é muito efetivo…",
    "c:src/battle_message.c:sText_SuperEffective": "É super efetivo!",
    "c:src/battle_message.c:sText_GotAwaySafely": "{RAW FC 10 11 00}Fugiu em segurança!\\p",
    "c:src/battle_message.c:sText_ButItFailed": "Mas falhou!",
    "c:src/battle_message.c:sText_PkmnLearnedMove": "{B_BUFF1} aprendeu\\n{B_BUFF2}!{WAIT_SE}\\p",
    "c:src/battle_message.c:sText_PkmnLearnedMove2": "{B_ATK_NAME_WITH_PREFIX} aprendeu\\n{B_BUFF1}!",
    "c:src/battle_message.c:sText_GotchaPkmnCaught": "Conseguiu!\\n{B_OPPONENT_MON1_NAME} foi capturado!{WAIT_SE}{RAW FC 0B 42 01}\\p",
    "c:src/battle_message.c:sText_GotchaPkmnCaught2": "Conseguiu!\\n{B_OPPONENT_MON1_NAME} foi capturado!{WAIT_SE}{RAW FC 0B 42 01}{RAW FC 08 7F}",
    "c:src/battle_message.c:sText_Trainer1UsedItem": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nusou {B_LAST_ITEM}!",
    "c:src/battle_message.c:sText_Trainer1WithdrewPkmn": "{B_TRAINER1_CLASS} {B_TRAINER1_NAME}\\nrecolheu {B_BUFF1}!",
    "c:src/battle_message.c:sText_PlayerDefeatedLinkTrainerTrainer1": "Você derrotou\\n{B_TRAINER1_CLASS} {B_TRAINER1_NAME}!\\p",
    "c:src/battle_message.c:sText_PlayerLostAgainstTrainer1": "Você perdeu para\\n{B_TRAINER1_CLASS} {B_TRAINER1_NAME}!",
    "c:src/battle_message.c:sText_Trainer1Fled": "{RAW FC 10 11 00}{B_TRAINER1_CLASS} {B_TRAINER1_NAME} fugiu!",

    # =========================================================================
    # 5. CONTROLS GUIDE, PIKACHU INTRO, PROF. CARVALHO SPEECH & SAVE (ASM)
    # =========================================================================
    "s:gOtherText_NewName": "NOVO NOME",
    "s:gControlsGuide_Text_Intro": "Os vários botões serão explicados\\nna ordem de sua importância.",
    "s:gControlsGuide_Text_DPad": "Move o personagem principal.\\nTambém escolhe opções e itens\\nnos menus.",
    "s:gControlsGuide_Text_AButton": "Confirma escolhas, examina\\nobjetos, fala e avança texto.",
    "s:gControlsGuide_Text_BButton": "Sai de menus, cancela escolhas\\ne cancela ações.",
    "s:gControlsGuide_Text_StartButton": "Aperte este botão para abrir o\\nMENU.",
    "s:gControlsGuide_Text_SelectButton": "Organiza itens e usa o item\\nregistrado como atalho.",
    "s:gControlsGuide_Text_LRButtons": "Se precisar de ajuda para jogar\\nou saber como fazer algo, aperte\\no botão L ou R.",
    "s:gPikachuIntro_Text_Page1": "No mundo em que você está prestes\\na entrar, viverá uma grande aventura\\ncomo o protagonista.\\n\\nConverse com as pessoas e examine\\ntudo por onde passar, em cidades,\\nrotas ou cavernas. Reúna dicas e\\ninformações por todo o caminho.",
    "s:gPikachuIntro_Text_Page2": "Novos caminhos se abrirão ao ajudar\\npessoas, superar desafios e desvendar\\nmistérios.\\n\\nÀs vezes, você será desafiado por\\ntreinadores e encontrará criaturas\\nselvagens. Tenha coragem e siga em\\nfrente!",
    "s:gPikachuIntro_Text_Page3": "Nesta aventura, esperamos que você\\nconheça muitas pessoas e cresça\\ncomo treinador.\\nEsse é o nosso maior objetivo.\\n\\nAperte o botão A e que comece a\\nsua aventura!",
    "s:gOakSpeech_Text_WelcomeToTheWorld": "Olá! Que prazer conhecer você!\\pBem-vindo ao mundo dos POKÉMON!\\pMeu nome é CARVALHO.\\pMuitos me chamam com carinho\\nde PROFESSOR POKÉMON.\\p",
    "s:gOakSpeech_Text_ThisWorld": "Este mundo…",
    "s:gOakSpeech_Text_IsInhabitedFarAndWide": "…é habitado por criaturas\\nchamadas POKÉMON.\\p",
    "s:gOakSpeech_Text_IStudyPokemon": "Para alguns, POKÉMON são amigos.\\nOutros os usam em batalhas.\\pQuanto a mim…\\pEu estudo POKÉMON como profissão.\\p",
    "s:gOakSpeech_Text_TellMeALittleAboutYourself": "Mas antes, conte-me um pouco\\nsobre você.\\p",
    "s:gOakSpeech_Text_AskPlayerGender": "Diga-me: você é um garoto?\\nOu é uma garota?",
    "s:gOakSpeech_Text_YourNameWhatIsIt": "Vamos começar pelo seu nome.\\nQual é o seu nome?\\p",
    "s:gOakSpeech_Text_SoYourNameIsPlayer": "Certo…\\nEntão seu nome é {PLAYER}.",
    "s:gOakSpeech_Text_WhatWasHisName": "Este aqui é o meu neto.\\pEle tem sido seu rival desde que\\nvocês eram bebês.\\p…Hum, qual era o nome dele mesmo?",
    "s:gOakSpeech_Text_YourRivalsNameWhatWasIt": "O nome do seu rival, qual era mesmo?",
    "s:gOakSpeech_Text_ConfirmRivalName": "…Hum, era {RIVAL}?",
    "s:gOakSpeech_Text_RememberRivalsName": "Isso mesmo! Lembrei agora!\\nO nome dele é {RIVAL}!\\p",
    "s:gOakSpeech_Text_LetsGo": "{PLAYER}!\\pA sua própria lenda POKÉMON está\\nprestes a começar!\\pUm mundo de sonhos e aventuras\\ncom POKÉMON espera! Vamos lá!",

    # Save system (data/text/save.inc)
    "s:gText_WouldYouLikeToSaveTheGame": "Gostaria de salvar o jogo?",
    "s:gText_AlreadySaveFile_WouldLikeToOverwrite": "Já existe um jogo salvo.\\nDeseja sobrescrevê-lo?",
    "s:gText_SavingDontTurnOffThePower": "SALVANDO…\\nNÃO DESLIGUE O JOGO.",
    "s:gText_PlayerSavedTheGame": "{PLAYER} salvou o jogo!",
    "s:gText_DifferentGameFile": "ATENÇÃO!\\pJá existe outro arquivo de jogo\\nsalvo neste cartucho.\\pSe salvar agora, a aventura do\\noutro arquivo, incluindo itens e\\lPOKÉMON, será totalmente perdida.\\pTem certeza de que deseja salvar\\ne sobrescrever o outro arquivo?",

    # =========================================================================
    # 6. PALLET TOWN, PLAYER'S HOUSE, RIVAL'S HOUSE & PROF. OAK'S LAB (ASM)
    # =========================================================================
    "s:PalletTown_Text_OakDontGoOut": "CARVALHO: Ei! Espere!\\nNão vá aí fora!",
    "s:PalletTown_Text_OakGrassUnsafeNeedMon": "CARVALHO: É perigoso!\\nPOKÉMON selvagens vivem no mato!\\pVocê precisa do seu próprio POKÉMON\\npara se proteger.\\pJá sei!\\nVenha comigo até o laboratório!",
    "s:PalletTown_Text_RaisingMonsToo": "Eu também estou criando POKÉMON.\\pQuando ficarem fortes, eles poderão\\nme proteger!",
    "s:PalletTown_Text_CanStoreItemsAndMonsInPC": "A tecnologia é incrível!\\pAgora você pode guardar e retirar\\nitens e POKÉMON como dados no PC.",
    "s:PalletTown_Text_OakPokemonResearchLab": "LAB. DE PESQUISA POKÉMON CARVALHO",
    "s:PalletTown_Text_PlayersHouse": "Casa de {PLAYER}",
    "s:PalletTown_Text_RivalsHouse": "Casa de {RIVAL}",
    "s:PalletTown_Text_TownSign": "CIDADE DE PALLET\\nCores da sua jornada aguardam!",
    "s:PalletTown_Text_PressStartToOpenMenu": "DICAS DE TREINADOR\\pAperte START para abrir o MENU!",
    "s:PalletTown_PlayersHouse_1F_Text_AllBoysLeaveOakLookingForYou": "MÃE: …É verdade.\\nTodo garoto sai de casa um dia.\\lDisseram isso na TV.\\pAh, sim! O PROF. CARVALHO, aqui ao\\nlado, estava procurando por você.",
    "s:PalletTown_PlayersHouse_1F_Text_AllGirlsLeaveOakLookingForYou": "MÃE: …É verdade.\\nToda garota sonha em viajar.\\lDisseram isso na TV.\\pAh, sim! O PROF. CARVALHO, aqui ao\\nlado, estava procurando por você.",
    "s:PalletTown_PlayersHouse_1F_Text_YouShouldTakeQuickRest": "MÃE: {PLAYER}!\\nVocê deveria descansar um pouco.",
    "s:PalletTown_PlayersHouse_1F_Text_LookingGreatTakeCare": "MÃE: Que ótimo! Você e seus\\nPOKÉMON estão cheios de energia.\\lCuide-se bem!",
    "s:PalletTown_PlayersHouse_1F_Text_MovieOnTVFourBoysOnRailroad": "Há um filme passando na TV.\\nQuatro garotos caminham pelos\\ltrilhos do trem.\\p…Melhor eu ir andando também.",
    "s:PalletTown_PlayersHouse_1F_Text_MovieOnTVGirlOnBrickRoad": "Há um filme passando na TV.\\nUma garota de trancinhas caminha\\lpor uma estrada de tijolos.\\p…Melhor eu ir andando também.",
    "s:PalletTown_PlayersHouse_1F_Text_OopsWrongSide": "Ops, lado errado…",
    "s:PalletTown_PlayersHouse_2F_Text_PlayedWithNES": "{PLAYER} jogou um pouco de NES.\\p…Certo!\\nEstá na hora de partir!",
    "s:PalletTown_PlayersHouse_2F_Text_PressLRForHelp": "É um aviso na parede…\\pSe tiver dúvidas, peça AJUDA!\\nAperte o botão L ou R!",
    "s:PalletTown_RivalsHouse_Text_HiBrothersAtLab": "DAISY: Oi, {PLAYER}!\\pMeu irmão, {RIVAL}, foi ao\\nlaboratório do vovô.",
    "s:PalletTown_RivalsHouse_Text_HeardYouBattledRival": "DAISY: {PLAYER}, soube que você\\nbatalhou contra o {RIVAL}!\\pQueria muito ter assistido!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalGrampsIsntAround": "{RIVAL}: O quê, é só você, {PLAYER}?\\nO vovô não está aqui.",
    "s:PalletTown_ProfessorOaksLab_Text_RivalFedUpWithWaiting": "{RIVAL}: Vovô!\\nCansei de esperar!",
    "s:PalletTown_ProfessorOaksLab_Text_OakThreeMonsChooseOne": "CARVALHO: {RIVAL}?\\nDeixe-me pensar…\\pAh, é verdade, eu pedi para você\\nvir! Espere só um momento!\\pAqui, {PLAYER}.\\pExistem três POKÉMON sobre a mesa.\\pHaha!\\pOs POKÉMON estão dentro destas\\nPOKÉ BOLAS.\\pQuando eu era jovem, fui um grande\\nTREINADOR POKÉMON.\\pMas agora, na minha idade, só me\\nrestam estes três.\\pVocê pode ficar com um.\\nVá em frente, escolha!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalNoFairWhatAboutMe": "{RIVAL}: Ei! Vovô! Que injusto!\\nE quanto a mim?",
    "s:PalletTown_ProfessorOaksLab_Text_OakBePatientRival": "CARVALHO: Tenha paciência, {RIVAL}.\\nVocê também vai ganhar um!",
    "s:PalletTown_ProfessorOaksLab_Text_OakWhichOneWillYouChoose": "CARVALHO: Agora, {PLAYER}.\\pDentro destas três POKÉ BOLAS\\nestão os POKÉMON.\\pQual deles você vai escolher?",
    "s:PalletTown_ProfessorOaksLab_Text_OakHeyDontGoAwayYet": "CARVALHO: Ei!\\nNão vá embora ainda!",
    "s:PalletTown_ProfessorOaksLab_Text_OakChoosingCharmander": "Ah! CHARMANDER é a sua escolha.\\nCrie-o com bastante paciência.\\pEntão, {PLAYER}, vai escolher o\\nPOKÉMON de FOGO CHARMANDER?",
    "s:PalletTown_ProfessorOaksLab_Text_OakChoosingSquirtle": "Hum! SQUIRTLE é a sua escolha.\\nVale muito a pena criá-lo.\\pEntão, {PLAYER}, decidiu escolher o\\nPOKÉMON de ÁGUA SQUIRTLE?",
    "s:PalletTown_ProfessorOaksLab_Text_OakChoosingBulbasaur": "Entendo! BULBASAUR é a sua escolha.\\nEle é muito fácil de criar.\\pEntão, {PLAYER}, quer ficar com o\\nPOKÉMON de GRAMA BULBASAUR?",
    "s:PalletTown_ProfessorOaksLab_Text_OakThisMonIsEnergetic": "Este POKÉMON é realmente muito\\ncheio de energia!",
    "s:PalletTown_ProfessorOaksLab_Text_ReceivedMonFromOak": "{PLAYER} recebeu {STR_VAR_1}\\ndo PROF. CARVALHO!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalIllTakeThisOneThen": "{RIVAL}: Então eu fico com este!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalReceivedMonFromOak": "{RIVAL} recebeu {STR_VAR_1}\\ndo PROF. CARVALHO!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalMyMonLooksTougher": "{RIVAL}: Meu POKÉMON parece muito\\nmais forte que o seu.",
    "s:PalletTown_ProfessorOaksLab_Text_RivalLetsCheckOutMons": "{RIVAL}: Espere, {PLAYER}!\\nVamos testar nossos POKÉMON!\\pVenha, eu desafio você!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalDefeat": "O QUÊ?!\\nInacreditável!\\lEu escolhi o POKÉMON errado!",
    "s:PalletTown_ProfessorOaksLab_Text_RivalGoToughenMyMon": "{RIVAL}: Tudo bem! Vou fazer meu\\nPOKÉMON batalhar para ficar forte!\\p{PLAYER}! Vovô!\\nAté mais ver!",
    "s:PalletTown_ProfessorOaksLab_Text_OakCanReachNextTownWithMon": "CARVALHO: Se um POKÉMON selvagem\\naparecer, o seu pode enfrentá-lo.\\pCom ele ao seu lado, você conseguirá\\nchegar à próxima cidade.",
    "s:PalletTown_ProfessorOaksLab_Text_OakBattleMonForItToGrow": "CARVALHO: {PLAYER}, fortaleça seu\\nPOKÉMON participando de batalhas.\\pEle precisa batalhar para crescer.",
    "s:PalletTown_ProfessorOaksLab_Text_PressStartToOpenMenu": "Aperte START para abrir o MENU!",
    "s:PalletTown_ProfessorOaksLab_Text_SaveOptionInMenu": "A opção SALVAR fica no MENU.\\nUse-a regularmente.",
    "s:PalletTown_ProfessorOaksLab_Text_AllMonTypesHaveStrongAndWeakPoints": "Todos os tipos de POKÉMON têm\\npontos fortes e pontos fracos.",
}
# Fix typo in Sassy nature
TIER1["c:src/pokemon_summary_screen.c:sSassyNatureName"] = "ATREVIDO"


def main():
    cm = gba_text.Charmap()
    widths = gba_text.load_font_widths()

    cs = json.load(open(os.path.join(CATALOG_DIR, "all_c_strings.json"), encoding="utf-8"))
    ss = json.load(open(os.path.join(CATALOG_DIR, "all_s_strings.json"), encoding="utf-8"))
    by_key = {x["key"]: x for x in (cs + ss)}

    out = []
    errors = []
    for key, pt in TIER1.items():
        if key not in by_key:
            errors.append(f"KEY NOT FOUND in compiled catalog: {key}")
            continue
        item = by_key[key]
        en_bytes = bytes.fromhex(item["en_hex"])
        try:
            pt_bytes = cm.encode(pt)
        except Exception as e:
            errors.append(f"ENCODE ERROR {key}: {e}")
            continue
        en_ph, en_fc = gba_text.extract_control_signature(en_bytes)
        pt_ph, pt_fc = gba_text.extract_control_signature(pt_bytes)
        if pt_ph != en_ph or pt_fc != en_fc:
            errors.append(f"CTRL MISMATCH {key}: EN=({en_ph},{en_fc}) vs PT=({pt_ph},{pt_fc})")
            continue
        if item.get("uses_sizeof") and len(pt_bytes) > item["en_len"]:
            errors.append(f"SIZEOF OVERFLOW {key}: {len(pt_bytes)} > {item['en_len']}")
            continue
        # Pixel width check (dialog box = 208px, battle = 192px)
        limit_px = 208
        if key.startswith("c:src/battle_message.c:") and key not in (
            "c:src/battle_message.c:gText_BattleMenu",
            "c:src/battle_message.c:gText_SafariZoneMenu",
        ):
            limit_px = 192
        elif key.startswith("s:gPikachuIntro_"):
            limit_px = 224  # full-screen intro text box
        elif key.startswith("c:src/strings.c:gStartMenuDesc_"):
            limit_px = 224  # full bottom bar
        lines = gba_text.measure_lines_px(pt_bytes, widths)
        for li, (px, has_ph) in enumerate(lines):
            # Allow slightly higher est width when placeholder estimate is conservative
            eff_limit = limit_px + (24 if has_ph else 0)
            if px > eff_limit:
                errors.append(f"PIXEL OVERFLOW {key} line {li}: {px}px > {eff_limit}px ({pt!r})")
        out.append({
            "key": key,
            "file": item["file"],
            "en_len": item["en_len"],
            "en": item["en"],
            "pt_br": pt,
            "source": "tier1_handcrafted",
        })

    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Wrote {OUT_PATH}: {len(out)} hand-crafted Tier 1 PT-BR strings, 0 errors!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
