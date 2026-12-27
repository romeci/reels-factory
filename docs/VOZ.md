# Voz padrão dos tutoriais animados (registro — 2026-12-26)

## Melhores formas de voz (AMBAS aprovadas pelo usuário — 2026-12-27)
- **Ferramenta:** `edge-tts` (vozes neurais Edge, serviço online gratuito)
- **Feminina (padrão quando não especificada):** `pt-BR-FranciscaNeural`, `--rate=+5%`
- **Masculina:** `pt-BR-AntonioNeural`, `--rate=+5%` (a amostra comparativa foi
  gerada a `+12%` só p/ caber no timing das cenas existentes; em produção usar
  `+5%` e re-temporizar as cenas pela duração real do áudio).
- **Regra:** toda narração usa **uma das duas** — a que o usuário escolher no
  pedido (ou informar no projeto). Sem escolha explícita, usar a Francisca.
- **Fallback offline:** macOS `say` voz `Luciana` pt-BR (robótica — só se o
  Edge TTS estiver indisponível; nunca como padrão).

## Por quê
A voz do `say` (Luciana) soa robótica demais. A Francisca Neural foi ouvida e
aprovada ("voz ficou ótima") no tutorial v2/v3.

## Karaokê / sincronia
- A versão atual do `edge-tts` emite `SentenceBoundary` (não `WordBoundary`).
- `tools/make_tutorial_objetos.py` distribui as palavras proporcionalmente
  dentro de cada frase p/ montar a legenda karaokê palavra a palavra.

## Instalação
```bash
pip install edge-tts   # já incluído em requirements.txt
edge-tts --voice pt-BR-FranciscaNeural --rate=+5% --text "..." --write-media saida.mp3
```
