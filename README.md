# Natal 2026 🎄✨

Projeto de edição, aprimoramento de qualidade e efeitos visuais natalinos sobre o vídeo **Super Lua Natal**, com renderização automatizada em MP4 via **GitHub Actions**.

## O que este pipeline faz

1. **Melhoria de Qualidade (`FFmpeg`)**:
   - Redução de ruído noturno (`hqdn3d`) mantendo detalhes.
   - Upscale nítido (`lanczos`) para largura `1080px` (formato retrato `1080x2400`).
   - Nitidez controlada (`unsharp`) e *color grading* cinematográfico (céu azul-meia-noite profundo e luzes urbanas aquecidas).
2. **Papai Noel no Trenó ao Fundo**:
   - Silhueta detalhada com iluminação de recorte lunar (`assets/santa_sleigh.png`), cruzando o céu noturno em arco suave da altura da superlua até o alto à direita, com variação de perspectiva e flutuação natural.
3. **Efeitos Especiais**:
   - **Poeira mágica dourada** cintilante saindo atrás do trenó.
   - **Brilho lunar (bloom)** suave na superlua.
   - **Estrelas cintilantes** mascaradas apenas no céu escuro.
   - **Neve caindo em 3 camadas de profundidade** (bokeh próximo, médio e distante).
   - **Brilho acolhedor nas luzes da cidade** e **vinheta cinematográfica**.
   - **Áudio**: limpeza suave do áudio original + sinos de trenó e celesta natalina sutis com panning estéreo sincronizado ao voo.

## Como renderizar e baixar o MP4 no GitHub Actions

1. Acesse a aba **Actions** deste repositório no GitHub.
2. Selecione o workflow **Renderizar Vídeo Natal 2026 (MP4)** (ele roda automaticamente a cada `push` na `main`, ou pode ser iniciado manualmente clicando em **Run workflow**).
3. Ao finalizar, abra a execução concluída e baixe o arquivo em **Artifacts → `natal-2026-mp4`** (contém `natal_2026_final.mp4`).
