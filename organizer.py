"""Organiza a pasta Downloads por tipo de arquivo.

Script original do Nycollas, com a mesma lógica de categorias (PT/EN) e de
resolução de conflito de nomes. Correções aplicadas nesta versão:
- argumentos de verdade com argparse (--dry, --lang, --pasta), sem pedir
  idioma interativamente quando alguma flag é passada;
- entrada de idioma validada (antes, qualquer coisa diferente de "1"
  caía em inglês silenciosamente);
- opção de apontar outra pasta além de ~/Downloads (--pasta), o que
  facilita testar sem tocar nos arquivos reais;
- o modo --dry conta quantos arquivos SERIAM movidos;
- arquivos ocultos e as próprias pastas de categoria são ignorados.
"""

import argparse
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---- CONFIG ----
DOWNLOADS = Path.home() / "Downloads"

# Downloads ainda em andamento (Chrome/Edge/Firefox/Opera): nunca mover.
EXTENSOES_DOWNLOAD_PARCIAL = {".crdownload", ".part", ".download", ".opdownload"}

# Regras de organização (categorias originais, PT e EN)
RULES_PT = {
    "Imagens": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tiff", ".heic", ".avif"},
    "Vídeos": {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv"},
    "Áudio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".opus"},
    "Documentos": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".odt", ".ods", ".epub", ".csv"},
    "Compactados": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Instaladores": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage", ".iso"},
    "Código": {".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".java", ".c", ".cpp", ".sh", ".yml", ".yaml", ".toml", ".mdx", ".ipynb"},
    "Outros": set(),
}

RULES_EN = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tiff", ".heic", ".avif"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm", ".wmv"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".opus"},
    "Documents": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".odt", ".ods", ".epub", ".csv"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage", ".iso"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".md", ".java", ".c", ".cpp", ".sh", ".yml", ".yaml", ".toml", ".mdx", ".ipynb"},
    "Others": set(),
}


# ---- FUNÇÕES DE IDIOMA ----
def escolher_idioma() -> str:
    """Pergunta o idioma no terminal, validando a entrada."""
    print("Escolha o idioma / Choose language:")
    print("1 - Português")
    print("2 - English")
    while True:
        escolha = input("Digite o número / Enter the number: ").strip()
        if escolha == "1":
            return "pt"
        if escolha == "2":
            return "en"
        print("Opção inválida, digite 1 ou 2. / Invalid option, enter 1 or 2.")


def msg(pt_text: str, en_text: str, lang: str) -> str:
    return pt_text if lang == "pt" else en_text


def cabecalho(lang: str, pasta: Path, dry_run: bool = False) -> str:
    titulo = msg("Organizador de Downloads", "Downloads Organizer", lang)
    modo = msg("simulação, nada será movido", "dry run, nothing will be moved", lang) if dry_run else msg("organizando de verdade", "organizing for real", lang)
    return f"\n=== {titulo} ===\n{msg('Pasta', 'Folder', lang)}: {pasta}\n{msg('Modo', 'Mode', lang)}: {modo}\n"


def resumo_final(total: int, erros: int, lang: str, dry_run: bool = False) -> str:
    """Mensagem final clara: a pessoa sabe que acabou e o que aconteceu."""
    if dry_run:
        corpo = msg(f"{total} arquivo(s) seriam movidos. Nada foi movido ainda. Para organizar de verdade, rode sem --dry.",
                    f"{total} file(s) would be moved. Nothing was moved yet. To organize for real, run without --dry.", lang)
    elif total == 0 and erros == 0:
        corpo = msg("Pronto! Não tinha nada pra organizar, já estava tudo no lugar.",
                    "Done! There was nothing to organize, everything was already in place.", lang)
    elif erros:
        corpo = msg(f"Organizei {total} arquivo(s), mas {erros} deram erro. Veja as mensagens de erro acima.",
                    f"I organized {total} file(s), but {erros} failed. See the error messages above.", lang)
    else:
        corpo = msg(f"Pronto! Organizei {total} arquivo(s) pra você. Pode conferir a pasta.",
                    f"Done! I organized {total} file(s) for you. You can check the folder.", lang)
    return f"\n=== {msg('Concluído', 'Finished', lang)} ===\n{corpo}"


def aguardar_enter(lang: str) -> None:
    """Segura a janela aberta no uso interativo (duplo clique no Windows)."""
    try:
        input(msg("\nPressione Enter para fechar...", "\nPress Enter to close...", lang))
    except (EOFError, KeyboardInterrupt):
        pass


# ---- FUNÇÕES ORIGINAIS (lógica preservada) ----
def destino_para(ext: str, rules: dict, base: Path | None = None) -> Path:
    """Retorna a pasta de destino para uma extensão, conforme as regras."""
    base = DOWNLOADS if base is None else base
    ext = ext.lower()
    for folder, exts in rules.items():
        if ext in exts:
            return base / folder
    # Se não encontrou, retorna 'Outros' ou 'Others' de acordo com rules
    return base / list(rules.keys())[-1]


def nome_disponivel(dst_dir: Path, nome: str, reservados: set[str] | None = None) -> Path:
    """Primeiro caminho livre em dst_dir para `nome`.

    Se já existir 'foto.png', tenta 'foto (1).png', 'foto (2).png'...
    `reservados` são caminhos já prometidos nesta execução (usado no
    --dry, onde nada é movido de verdade, para a previsão do nome final
    não prometer o mesmo destino para dois arquivos).
    """
    reservados = reservados or set()
    candidato = dst_dir / nome
    if not candidato.exists() and str(candidato).casefold() not in reservados:
        return candidato
    stem, suffix = Path(nome).stem, Path(nome).suffix
    for composta in ('.tar.gz', '.tar.bz2', '.tar.xz'):
        if nome.casefold().endswith(composta):
            stem, suffix = nome[:-len(composta)], nome[-len(composta):]
            break
    i = 1
    while True:
        candidato = dst_dir / f"{stem} ({i}){suffix}"
        if not candidato.exists() and str(candidato).casefold() not in reservados:
            return candidato
        i += 1


def mover_com_resolucao_de_conflito(src: Path, dst_dir: Path) -> Path:
    """Move src para dst_dir; se já existir arquivo com o mesmo nome,
    renomeia para 'nome (1).ext', 'nome (2).ext' e assim por diante."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = nome_disponivel(dst_dir, src.name)
    shutil.move(str(src), str(dst))
    return dst


@dataclass
class ResultadoOrganizacao:
    """Resultado de uma execução: quantos moveram e o que falhou.

    Um arquivo problemático não aborta a organização dos demais: ele entra
    em `erros`, aparece no resumo e no log, e o código de saída da CLI
    vira 1 (automação consegue perceber que nem tudo deu certo).
    """

    movidos: int = 0
    erros: list[str] = field(default_factory=list)

    @property
    def sucesso(self) -> bool:
        return not self.erros


def organizar(
    dry_run: bool = False,
    lang: str = "pt",
    pasta: Path | None = None,
    log: Path | None = None,
    ignorar: set[str] | None = None,
) -> ResultadoOrganizacao:
    """Organiza os arquivos da pasta (padrão: ~/Downloads).

    Retorna um ResultadoOrganizacao: quantos arquivos foram movidos (ou,
    no modo dry_run, quantos SERIAM movidos) e a lista de erros por
    arquivo. Pasta inexistente ou que não é pasta também é erro, nunca
    sucesso silencioso.
    """
    if lang not in ("pt", "en"):
        # Antes, qualquer idioma desconhecido caía em inglês em silêncio.
        raise ValueError(f"Idioma inválido: {lang!r}. Use 'pt' ou 'en'.")
    rules = RULES_PT if lang == "pt" else RULES_EN
    base = DOWNLOADS if pasta is None else Path(pasta)
    resultado = ResultadoOrganizacao()

    if not base.exists():
        linha = msg(f"Pasta não encontrada: {base}", f"Folder not found: {base}", lang)
        print(linha, file=sys.stderr)
        resultado.erros.append(linha)
        return resultado
    if not base.is_dir():
        linha = msg(f"Não é uma pasta: {base}", f"Not a folder: {base}", lang)
        print(linha, file=sys.stderr)
        resultado.erros.append(linha)
        return resultado

    # O próprio relatório nunca é organizado: se o --log apontar para
    # dentro da pasta, sem isto a execução seguinte moveria o relatório
    # anterior para Documentos/ (a ferramenta bagunçando o próprio rastro).
    log_resolvido = Path(log).resolve() if log is not None else None

    print(cabecalho(lang, base, dry_run))
    por_categoria: dict[str, int] = {}
    parciais = 0
    linhas_log: list[str] = []
    # Destinos já prometidos no --dry: como nada é movido, sem isto dois
    # arquivos poderiam "ganhar" o mesmo nome final na previsão.
    reservados: set[str] = set()
    try:
        itens = sorted(base.iterdir(), key=lambda p: p.name.lower())
    except OSError as erro:
        linha = msg(f"Erro ao ler a pasta {base}: {erro}",
                    f"Error reading folder {base}: {erro}", lang)
        print(linha, file=sys.stderr)
        resultado.erros.append(linha)
        return resultado
    for item in itens:
        try:
            # Ignora pastas (incluindo as próprias pastas de categoria),
            # arquivos ocultos (começando com ponto) e o arquivo de log.
            if item.is_dir() or item.name.startswith(".") or (ignorar and item.suffix.lower() in ignorar):
                continue
            if log_resolvido is not None and item.resolve() == log_resolvido:
                continue
            if not item.is_file():
                continue
            if item.suffix.lower() in EXTENSOES_DOWNLOAD_PARCIAL:
                # Download em andamento: mover quebraria o download.
                parciais += 1
                continue
            destino = destino_para(item.suffix, rules, base=base)
            if dry_run:
                # No dry também avisa se o destino está bloqueado (ex.:
                # existe um ARQUIVO chamado "Imagens" no lugar da pasta).
                if destino.exists() and not destino.is_dir():
                    raise FileExistsError(
                        f"destino {destino} existe e não é uma pasta"
                    )
                # Mostra o caminho final completo, igual à execução real:
                # em conflito de nome já aparece o "foto (1).png" que o
                # arquivo ganharia, não só a pasta de destino.
                final = nome_disponivel(destino, item.name, reservados)
                reservados.add(str(final).casefold())
                linha = f"[DRY] {item.name} -> {final}"
            else:
                final = mover_com_resolucao_de_conflito(item, destino)
                linha = f"OK  {item.name} -> {final}"
        except OSError as erro:
            # Erro num arquivo (travado, sem permissão, destino bloqueado)
            # não aborta o resto: registra, segue para o próximo e o
            # resumo/log/código de saída contam a falha.
            linha = msg(f"ERRO {item.name}: {erro}", f"ERROR {item.name}: {erro}", lang)
            print(linha, file=sys.stderr)
            linhas_log.append(linha)
            resultado.erros.append(linha)
            continue
        print(linha)
        linhas_log.append(linha)
        resultado.movidos += 1
        por_categoria[destino.name] = por_categoria.get(destino.name, 0) + 1
    if parciais:
        print(msg(f"Ignorados (download em andamento): {parciais}",
                  f"Skipped (download in progress): {parciais}", lang))
    if por_categoria:
        resumo = ", ".join(f"{nome}: {qtd}" for nome, qtd in sorted(por_categoria.items()))
        print(msg(f"Resumo por categoria: {resumo}", f"Summary by category: {resumo}", lang))
    if resultado.erros:
        print(
            msg(f"Erros: {len(resultado.erros)} arquivo(s) não puderam ser movidos.",
                f"Errors: {len(resultado.erros)} file(s) could not be moved.", lang),
            file=sys.stderr,
        )
    if log is not None:
        log = Path(log)
        cabecalho_log = f"# Organizacao de {base} ({'dry' if dry_run else 'real'})"
        rodape = [f"Total: {resultado.movidos}"]
        if resultado.erros:
            rodape.append(f"Erros: {len(resultado.erros)}")
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(
                "\n".join([cabecalho_log, *linhas_log, *rodape]) + "\n",
                encoding="utf-8",
            )
        except OSError as erro:
            linha = msg(f"ERRO ao gravar o log {log}: {erro}",
                        f"ERROR writing log {log}: {erro}", lang)
            print(linha, file=sys.stderr)
            resultado.erros.append(linha)
    return resultado


# ---- EXECUÇÃO ----
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Organiza a pasta Downloads por tipo de arquivo. / "
        "Organizes the Downloads folder by file type."
    )
    parser.add_argument(
        "--dry",
        action="store_true",
        help="só mostra o que seria movido, sem mover nada / dry run",
    )
    parser.add_argument(
        "--lang",
        choices=["pt", "en"],
        default=None,
        help="idioma das pastas e mensagens (padrão: pt)",
    )
    parser.add_argument(
        "--log",
        type=Path,
        default=None,
        help="arquivo para gravar o relatorio do que foi (ou seria) movido",
    )
    parser.add_argument(
        "--ignorar",
        default=None,
        help="extensoes para nao mexer, separadas por virgula (ex.: .torrent,.part)",
    )
    parser.add_argument(
        "--pausar",
        action="store_true",
        help="espera Enter no final antes de fechar / wait for Enter at the end",
    )
    parser.add_argument(
        "--pasta",
        type=Path,
        default=None,
        help="pasta para organizar (padrão: ~/Downloads)",
    )
    args = parser.parse_args(argv)

    # Sem nenhuma flag: mantém o comportamento original de perguntar o
    # idioma. Com qualquer flag: sem prompt, português é o padrão.
    interativo = args.lang is None and not args.dry and args.pasta is None and args.log is None and args.ignorar is None and not args.pausar
    if interativo:
        try:
            idioma = escolher_idioma()
        except (EOFError, KeyboardInterrupt):
            # stdin fechado (script/cron) não é traceback: é erro de uso.
            print("Nenhum idioma informado. Use --lang pt ou --lang en.",
                  file=sys.stderr)
            return 1
    else:
        idioma = args.lang or "pt"

    ignorar = {e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower()
               for e in (args.ignorar or "").split(",") if e.strip()} or None
    resultado = organizar(dry_run=args.dry, lang=idioma, pasta=args.pasta, log=args.log, ignorar=ignorar)
    print(resumo_final(resultado.movidos, len(resultado.erros), idioma, dry_run=args.dry))
    if interativo or args.pausar:
        aguardar_enter(idioma)
    # Código de saída honesto: 0 só se tudo deu certo; pasta inexistente
    # ou qualquer arquivo que falhou vira 1 para script/automação perceber.
    return 0 if resultado.sucesso else 1


if __name__ == "__main__":
    sys.exit(main())
