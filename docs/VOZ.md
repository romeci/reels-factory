# Voz padrão dos tutoriais animados (registro — 2026-12-26)

## Melhor forma de voz (aprovada pelo usuário)
- **Ferramenta:** `edge-tts` (vozes neurais Edge, serviço online gratuito)
- **Voz padrão:** `pt-BR-FranciscaNeural` (feminina), `--rate=+5%`
- **Alternativa masculina (amostra entregue):** `pt-BR-AntonioNeural`, `--rate=+12%`
  nas amostras curtas p/ caber no timing das cenas; em produção usar `+5%` e
  re-temporizar as cenas pela duração real do áudio.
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
