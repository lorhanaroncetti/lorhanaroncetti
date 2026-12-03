# Estilo do perfil do GitHub

> Fonte única de estilo deste repositório. Quando o estilo mudar, atualize só este arquivo
> e refaça o README e as imagens seguindo o que estiver aqui.
> Base: meu "Guia de identidade visual e estratégia de conteúdo" (03/12/2026). Se algo aqui divergir dele, vale o guia.

## Foco da marca

- **Desenvolvimento Web e Mobile:** sites, sistemas e aplicativos. É isso que o perfil vende.
- **Engenharia de dados é experiência atual** (continuo trabalhando com dados), não o foco. Escrever sempre no presente, nunca como algo do passado. Aparece como base ("com a base sólida de quem trabalha com dados") e por último na stack.
- **Mostrar o que foi construído**, não só falar de tecnologia.

## Visual

- **Profissional e minimalista**, com bastante espaço em branco.
- **Nada infantil, místico ou romântico:** sem gatinho, sem cenas ilustradas.
- **Nada de fundo todo preto:** o escuro é sempre azul-marinho.
- **Assinatura visual:** uma constelação discreta em **linha pontilhada**. Estrelas e constelações são **detalhe, não tema**.
  O rodapé com a constelação e a assinatura foi mantido por decisão de 03/12/2026.

## Fonte

- **Inter** em todas as imagens, embutida no próprio SVG só com as letras usadas (arquivos em `scripts/fontes/`, licença OFL).
- Alternativas aceitas pelo guia: Poppins ou Montserrat.

## Cores (usar com moderação)

| Nome | Hex | Uso principal |
|---|---|---|
| Creme | `#FBF6F0` | Fundo no tema claro · texto no tema escuro |
| Azul-marinho | `#3E3E62` | Texto no tema claro · fundo no tema escuro |
| Lavanda | `#C8C2F0` | Detalhes no tema escuro (linha da constelação, links, barrinha de Dados) |
| Lavanda escura | `#8B7FD1` | Constelação e detalhes no tema claro |
| Amarelo manteiga | `#EACC84` | Estrelas e pequenos destaques |
| Verde-sálvia | `#BED7B7` | **Com moderação:** só a área Infra |
| Rosa pastel | `#EAB0BF` | **Com moderação:** só o botão do Instagram |

Exceção de acessibilidade: texto pequeno em lavanda no fundo claro usa `#6A5DC4` (a lavanda escura não tem contraste suficiente).

### Decisões de layout (aprovadas em 02/12/2026)

- **Banner** é o bloco mais claro e chamativo: cartão creme (claro) / azul-marinho `#3E3E62` (escuro), constelação grande de estrelas de 4 pontas. Toda linha pontilhada termina em uma estrela.
- **Cartões** ("Agora" e "Com o que eu trabalho"):
  - Claro: creme, e no "Com o que eu trabalho" cada área tem seu tom (Web e mobile amarelo manteiga, Infra verde-sálvia, Experiência em dados lavanda).
  - Ordem da stack: **Web e mobile → Infra → Experiência em dados**.
  - Escuro: azul-marinho arroxeado `#2A2A45`, mais discreto que o banner, com borda lavanda translúcida. Nada de cinza ou preto. Lavanda e amarelo manteiga só nos detalhes (ícones, rótulos, barrinhas laterais, links).
- **Pílulas** com logo oficial colorido + nome (no escuro, logos escuros como Expo e Django em versão clara).
- **Rodapé:** constelação de verdade (6 a 8 estrelas, desenho irregular com ramificações, muito céu vazio) e assinatura centralizada embaixo.
- O cartão do Meu Élan é um link para meuelan.com.br e mostra "meuelan.com.br ↗" em lavanda.

## Texto

- **Tom:** profissional e direto, com personalidade, em **primeira pessoa**. Técnico mas fácil de entender.
- **Frase do banner:** "Desenvolvo sites, sistemas e apps, com a base sólida de quem trabalha com dados."
- **Lunaris Code:** "software e soluções digitais", 100% remoto.
- **Assinatura:** "cada projeto é uma estrela. juntos, formam a minha constelação."

## Padrão de qualidade (nível sênior)

- README **curto e escaneável:** quem sou, o que faço agora, stack e contato.
- **Sem** excesso de badges nem estatísticas automáticas.
- **Movimento sutil e elegante em SVG:** estrelas piscando devagar e a constelação se desenhando, ligando os pontos. Nada exagerado ou chamativo.
- **Bonito mesmo sem animação:** o estado final de toda animação é o estado padrão do SVG; se a animação não carregar, a imagem aparece completa.
- **Tema claro e escuro:** imagens com versão para cada tema, usadas com `<picture>`.
- **Acessível:** toda imagem com texto alternativo (`alt`) descritivo.
- **Leve e independente:** imagens salvas no próprio repositório, sem serviços externos.
- **Antes de citar a Lunaris Code ou o Meu Élan**, perguntar se devem aparecer.

## Publicação

- Mostrar prévia no navegador (temas claro e escuro) e só fazer commit e push depois da aprovação.
- Commits com o e-mail `364174888+lorhanaroncetti@users.noreply.github.com`.
