---
description: Pós-produção rápida do Reel (concat → copywriter → capa → cleanup)
agent: build
model: opencode-go/muse-ember-1.1
---

# /finish — Pós-produção rápida (OpenCode)

Depois da gravação no Studio, o `/finish` monta o pacote final para Instagram
**em ~2 minutos** (sem legendas) ou **~8 minutos** com `--with-subs`.

Adaptado de `.claude/commands/finish.md` para OpenCode. Use `.venv/bin/python`
no lugar de `python` (venv do projeto; o Studio usa `PYTHON_BIN` do `.env`).
Argumentos: $ARGUMENTS

## Entrada
- Arg. 1 (opcional): nome do projeto. Se ausente, o último projeto com gravações.
- Flag `--with-subs`: liga Transcribe + Subtitle. Padrão **desligado**.

## Passos (4 + 2 opcionais)

### 0. Preparar o vídeo (SEMPRE)
- Se houver `recording_full.webm` sem `.mp4`: converter com ffmpeg libx264
  CFR + `aresample=async=1` (ver comando original em `.claude/commands/finish.md`).
- Se houver vários `recording_NNN.mp4` sem `recording_full.mp4`: rodar
  `.venv/bin/python .claude/skills/concat-segments/concat.py projects/{name}/output/`
  — nunca montar concat manualmente (quebra sync A/V).

### [opcional `--with-subs`] 1a/1b. Transcribe + Subtitle
- `.venv/bin/python .claude/skills/transcribe/transcribe.py projects/{name}/output/recording_full.mp4`
  (idioma pt-BR já ajustado no script)
- `.venv/bin/python .claude/skills/subtitle/analyze_frame.py projects/{name}/output/recording_full.mp4`
  e seguir `subtitle_placement.json`: zona limpa → embute; suja → pula.

### 2. Copywriter
Ler `.claude/agents/copywriter-agent.md` e gerar em `projects/{name}/output/`:
`cover_text.json`, `caption.txt`, `short_caption.txt`, `first_comment.txt`,
`hashtags.txt` — sempre a partir de `02_script.json`, em pt-BR.

### 3. Capa — ÚNICA PAUSA
1. `.venv/bin/python .claude/skills/generate-cover/extract_frames.py projects/{name}/output/recording_full.mp4`
2. Escolher fotos de `assets/photos/{work,portrait,lifestyle}` pelo tema.
3. Mostrar 3 frames + 4-5 fotos e pedir a escolha ao usuário.
4. Após a escolha: `generate_bg.py` (Gemini, se houver `GEMINI_API_KEY`) ou
   fundo local + `overlay_text.py` (Pillow) para o texto da capa.

### 4. Cleanup
`.venv/bin/python .claude/skills/cleanup-project/cleanup.py projects/{name}/`
Mantém só os 5 arquivos finais em `output/`.

## Relatório final
Imprimir o resumo do finish original (projeto, duração, legendas sim/não,
os 5 arquivos esperados) sem relatórios intermediários de cada agente.
