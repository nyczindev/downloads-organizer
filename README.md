<p align="center"><img src="docs/banner.png" alt="Downloads Organizer" width="100%"></p>

<p align="center"><a href="https://github.com/nyczindev/downloads-organizer/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/nyczindev/downloads-organizer/actions/workflows/tests.yml/badge.svg?branch=main"></a> <a href="https://github.com/nyczindev/downloads-organizer/releases"><img alt="Release" src="https://img.shields.io/github/v/release/nyczindev/downloads-organizer?label=release&color=1d4ed8"></a> <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a> <a href="#tecnologias"><img alt="Python" src="https://img.shields.io/badge/Python-PT%20%2F%20EN-60a5fa.svg"></a></p>

<p align="center"><strong><a href="https://github.com/nyczindev/downloads-organizer/releases/latest">⬇ Baixar a release</a></strong> · comece com <code>--dry</code> para simular</p>

Script em **Python** (só biblioteca padrão) que organiza a pasta Downloads
automaticamente por tipo de arquivo — imagens, vídeos, documentos e por
aí vai — em português ou inglês. Foi meu primeiro projeto em Python.

Downloads em andamento (`.crdownload`, `.part`, `.download`, `.opdownload`) nunca são movidos — o resumo mostra quantos foram ignorados.

## Como ele é por dentro

<p align="center"><img src="./docs/terminal-v120.png" alt="Downloads Organizer rodando no terminal, com a mensagem final de conclusão" width="100%"></p>

Ele avisa quando termina — **"Pronto! Organizei X arquivo(s) pra você"** — e espera você pressionar Enter antes de fechar, então a janela não some sem você ver o resultado.

## Por que eu fiz

Minha pasta Downloads vivia uma bagunça: foto misturada com PDF, instalador
com música, tudo no mesmo lugar. Em vez de arrumar na mão toda semana,
escrevi um script que separa cada arquivo na sua pastinha pela extensão —
e que nunca sobrescreve nada: se já existir um arquivo com o mesmo nome,
ele renomeia para `nome (1).ext`, `nome (2).ext` etc.

## Funcionalidades

- 📁 Organiza por categoria, em **português ou inglês** (`--lang pt` / `--lang en`)
- 🚫 `--ignorar .torrent,.part` para não mexer em certas extensões; novas extensões reconhecidas (`.avif`, `.mdx`, `.ipynb`)
- 👀 Modo `--dry`: mostra o caminho final de cada arquivo (inclusive o
  nome que ele ganharia em conflito, ex.: `foto (1).png`) sem mover nada
- 🛡️ Resolução de conflito de nomes: nunca sobrescreve arquivo existente
- 🎯 `--pasta` para organizar outra pasta além da Downloads (ótimo para testar)
- 🙈 Ignora arquivos ocultos e as próprias pastas de categoria
- 📝 `--log relatorio.txt` grava um relatório do que foi (ou seria) movido — e o próprio relatório nunca é organizado, mesmo se ficar dentro da pasta
- 📊 Resumo final por categoria (quantos arquivos foram para cada pasta)
- ✅ Interface clara: cabeçalho com pasta/modo, mensagem final de conclusão e pausa com Enter no uso interativo (`--pausar`) pra janela não fechar sem avisar
- 🧯 Um arquivo problemático (travado, sem permissão, destino bloqueado) não
  aborta o resto: ele é registrado no resumo e no `--log`, os demais são
  organizados e o código de saída vira `1` (pasta inexistente também é erro,
  nunca sucesso silencioso) — automação percebe que nem tudo deu certo
- ✅ Testes automatizados com `unittest`, rodando em pastas temporárias

## Categorias

| Português | English | Extensões |
|---|---|---|
| Imagens | Images | `.png` `.jpg` `.jpeg` `.gif` `.webp` `.svg` `.bmp` `.tiff` `.heic` `.avif` |
| Vídeos | Videos | `.mp4` `.mov` `.avi` `.mkv` `.webm` `.wmv` |
| Áudio | Audio | `.mp3` `.wav` `.flac` `.aac` `.ogg` `.m4a` `.opus` |
| Documentos | Documents | `.pdf` `.doc` `.docx` `.xls` `.xlsx` `.ppt` `.pptx` `.txt` `.odt` `.ods` `.epub` `.csv` |
| Compactados | Archives | `.zip` `.rar` `.7z` `.tar` `.gz` `.bz2` `.xz` |
| Instaladores | Installers | `.exe` `.msi` `.dmg` `.pkg` `.deb` `.rpm` `.appimage` `.iso` |
| Código | Code | `.py` `.js` `.ts` `.html` `.css` `.json` `.md` `.java` `.c` `.cpp` `.sh` `.yml` `.yaml` `.toml` `.mdx` `.ipynb` |
| Outros | Others | qualquer outra extensão |

## Tecnologias

- **Python 3.10+** — somente biblioteca padrão (`pathlib`, `shutil`,
  `argparse`, `unittest`)
- Nenhuma dependência externa: é só baixar e rodar

## Como rodar

Pré-requisito: Python 3.10 ou mais novo instalado.

```bash
# 1. Clone o repositório
git clone https://github.com/nyczindev/downloads-organizer.git
cd downloads-organizer

# 2. Primeiro, veja o que seria movido (não move nada)
python organizer.py --dry

# 3. Gostou do plano? Rode de verdade
python organizer.py

# Em inglês:
python organizer.py --lang en

# Organizar outra pasta (ex.: testar numa pasta de exemplo):
python organizer.py --dry --pasta ~/minha-pasta-de-teste
```

> No Windows, se o comando `python` não funcionar, tente `py organizer.py`.
> Rodando sem nenhuma opção, o script pergunta o idioma, organiza, avisa quantos arquivos organizou e espera você pressionar Enter antes de fechar (não some da tela). Com `--pausar`, ele também espera o Enter no final.

### Exemplo de saída (`--dry`)

```text
=== Organizador de Downloads ===
Pasta: /home/voce/Downloads
Modo: simulação, nada será movido

[DRY] boleto.pdf -> /home/voce/Downloads/Documentos/boleto.pdf
[DRY] foto-da-familia.jpg -> /home/voce/Downloads/Imagens/foto-da-familia.jpg
[DRY] instalador.exe -> /home/voce/Downloads/Instaladores/instalador.exe
Resumo por categoria: Documentos: 1, Imagens: 1, Instaladores: 1

=== Concluído ===
3 arquivo(s) seriam movidos. Nada foi movido ainda. Para organizar de verdade, rode sem --dry.
```

## Testes

```bash
python -m unittest discover -s tests -v
```

São 32 testes cobrindo o destino de cada categoria (PT/EN, extensão
maiúscula e desconhecida), a resolução de conflito de nomes, o modo
`--dry` contando sem mover e mostrando o nome final em conflito,
arquivos ocultos/pastas ignorados, o `--ignorar`, o relatório `--log`
(inclusive ele não ser organizado), a validação do idioma e os erros
por arquivo com código de saída honesto (um arquivo que falha não
aborta os demais; pasta inexistente sai com código `1`) — tudo em
diretórios temporários, sem tocar na sua pasta Downloads real.

## Estrutura do projeto

```text
downloads-organizer/
├── organizer.py          # o script (categorias, conflito, CLI com argparse)
├── tests/
│   └── test_organizer.py # testes automatizados (unittest)
├── docs/                 # banner e imagem de compartilhamento do repo
├── .gitignore            # ignora __pycache__ e arquivos do sistema/editor
├── .github/              # CI (workflows/) e template de pull request
├── CONTRIBUTING.md       # como contribuir
├── LICENSE               # licença MIT
└── README.md
```

## Limitações

- Organiza só o primeiro nível da pasta: arquivos dentro de subpastas não
  são mexidos (de propósito, para não bagunçar o que já está organizado).
- A categoria é decidida só pela extensão do arquivo, sem olhar o conteúdo.
- Não tem "desfazer": por isso o `--dry` existe — confira o plano antes.

## O que eu aprendi / próximos passos

- `pathlib` deixa mexer com caminhos muito mais legível que texto puro
- Pensar nos casos chatos (nome repetido, arquivo oculto) é metade do trabalho
- Um modo de simulação (`--dry`) dá confiança para rodar automação de verdade

Próximos passos que quero explorar: organizar também por data (ano/mês)
e regras configuráveis num arquivo.

## Changelog

- **v1.2.2** (26/12/2026) — não move downloads em andamento (`.crdownload`, `.part`, `.download`, `.opdownload`); 32 testes.
- **v1.2.1** (25/12/2026) — resumo de changelog completo e imagem de compartilhamento com a contagem atual de testes (30)
- **v1.2.0** (23/12/2026) — interface mais clara: cabeçalho com pasta/modo, mensagem final de conclusão e pausa com Enter no uso interativo
- **v1.1.2** (22/12/2026) — correções da auditoria, CI ampliado e artes clean padronizadas
- **v1.1.1** (22/12/2026) — correções de entradas inválidas e erros honestos, incluindo erro por arquivo sem abortar a organização e códigos de saída honestos
- **v1.1.0** (21/12/2026) — 🚫 `--ignorar .torrent,.part` para não mexer em certas extensões; novas extensões reconhecidas (`.avif`, `.mdx`, `.ipynb`)
- **v1.0.0** (21/12/2026) — primeira versão pública, com release para download.
