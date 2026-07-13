---
inclusion: auto
---

# Diretrizes de Design — Nimbus

## Regra de Ouro
Ao criar qualquer tela/template, **SEMPRE** consultar primeiro o código Dart original do FlutterFlow via:
```
git show 26d8620:<caminho_do_arquivo> 2>&1
```
Extrair cores, paddings, border-radius, fontes, e layout exato. O objetivo é replicar ou superar o design original, nunca fazer algo inferior.

## Paleta de Cores (FlutterFlow Dark Theme)

| Token | Hex | Uso |
|-------|-----|-----|
| primary | `#4B39EF` | Botões principais, indicador de tab, focus de inputs |
| secondary | `#39D2C0` | Badges de sucesso, acentos positivos |
| tertiary | `#EE8B60` | Avisos, alertas leves |
| alternate | `#262D34` | Bordas de inputs (senha), cards secundários |
| primaryText | `#FFFFFF` | Texto principal |
| secondaryText | `#95A1AC` | Texto secundário, labels, subtítulos |
| primaryBackground | `#1D2428` | Background de página, bordas de cards |
| secondaryBackground | `#14181B` | Background de cards, inputs |
| error | `#FF5963` | Erros, rejeição |
| success | `#249689` | Confirmações |
| warning | `#F9CF58` | Alertas |

## Cores Específicas do App (extraídas das telas)

| Contexto | Hex |
|----------|-----|
| Emerald (status confirmado, ícone admin) | `#10B981` |
| Background escuro global | `#09090B` |
| Card background | `#18181B` |
| Card border | `#27272A` |
| Texto muted | `#A1A1AA` |
| Badge "Novos" (admin) | `#F59E0B` |
| Vermelho (rejeição, falta) | `#EF4444` |
| Background vermelho | `#2A0A0A` |

## Fontes
- **Outfit** — títulos, headers, botões
- **Inter** — corpo de texto, labels, inputs

## Formas e Dimensões
- **Inputs**: border-radius 40px (rounded-full), border 2px, padding 24px lateral
- **Botões principais**: 230px largura, 52px altura, rounded-full, shadow
- **Cards**: border-radius 12-24px, border 1-2px
- **Tab indicator**: 3px de espessura
- **Navbar inferior**: height 64px, ícones 24px

## Animações
- **Card on load**: fade 0→1, translateY 80→0, scale 0.8→1, duration 400ms, easeInOut
- **Content on load**: fade 0→1, translateY 20→0, delay 300ms, duration 400ms

## Checklist ao Criar Tela
1. `git show 26d8620:<path>` para ler o widget Dart original
2. Extrair cores, paddings, radius, tamanhos exatos
3. Usar CSS variables do `:root` definidas em login.html como referência
4. Fontes: Google Fonts Outfit + Inter
5. Mobile-first, max-width 570px para conteúdo
6. Animações de entrada quando apropriado
7. Toggle de visibilidade em campos de senha
8. Mensagens de erro inline com cor `--ff-error`
