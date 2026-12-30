"""Testes do downloads-organizer.

Tudo roda em diretórios temporários — nunca toca na pasta Downloads real.
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import organizer


class TestDestinoPara(unittest.TestCase):
    def test_categorias_pt(self):
        base = Path("/tmp/exemplo")
        self.assertEqual(
            organizer.destino_para(".png", organizer.RULES_PT, base=base),
            base / "Imagens",
        )
        self.assertEqual(
            organizer.destino_para(".pdf", organizer.RULES_PT, base=base),
            base / "Documentos",
        )
        self.assertEqual(
            organizer.destino_para(".exe", organizer.RULES_PT, base=base),
            base / "Instaladores",
        )

    def test_extensoes_novas_pt_e_en(self):
        base = Path("/tmp/exemplo")
        casos_pt = {
            ".svg": "Imagens", ".webm": "Vídeos", ".m4a": "Áudio",
            ".epub": "Documentos", ".csv": "Documentos", ".xz": "Compactados",
            ".iso": "Instaladores", ".java": "Código", ".yaml": "Código",
        }
        for ext, pasta in casos_pt.items():
            self.assertEqual(
                organizer.destino_para(ext, organizer.RULES_PT, base=base),
                base / pasta,
                ext,
            )
        self.assertEqual(
            organizer.destino_para(".SVG", organizer.RULES_EN, base=base),
            base / "Images",
        )

    def test_categorias_en(self):
        base = Path("/tmp/exemplo")
        self.assertEqual(
            organizer.destino_para(".mp3", organizer.RULES_EN, base=base),
            base / "Audio",
        )
        self.assertEqual(
            organizer.destino_para(".zip", organizer.RULES_EN, base=base),
            base / "Archives",
        )

    def test_extensao_maiuscula(self):
        base = Path("/tmp/exemplo")
        self.assertEqual(
            organizer.destino_para(".JPG", organizer.RULES_PT, base=base),
            base / "Imagens",
        )

    def test_extensao_desconhecida_vai_para_outros(self):
        base = Path("/tmp/exemplo")
        self.assertEqual(
            organizer.destino_para(".xyz", organizer.RULES_PT, base=base),
            base / "Outros",
        )
        self.assertEqual(
            organizer.destino_para("", organizer.RULES_EN, base=base),
            base / "Others",
        )

    def test_padrao_usa_constante_downloads(self):
        # Sem base, destino_para usa a constante DOWNLOADS (monkeypatchável).
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(organizer, "DOWNLOADS", Path(tmp)):
                self.assertEqual(
                    organizer.destino_para(".png", organizer.RULES_PT),
                    Path(tmp) / "Imagens",
                )


class TestConflitoDeNome(unittest.TestCase):
    def test_move_sem_conflito(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "foto.png"
            src.write_text("nova")
            destino = organizer.mover_com_resolucao_de_conflito(src, base / "Imagens")
            self.assertEqual(destino, base / "Imagens" / "foto.png")
            self.assertEqual(destino.read_text(), "nova")
            self.assertFalse(src.exists())

    def test_conflito_renomeia_com_numero(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            imagens = base / "Imagens"
            imagens.mkdir()
            (imagens / "foto.png").write_text("antiga")
            (imagens / "foto (1).png").write_text("antiga 1")
            src = base / "foto.png"
            src.write_text("nova")
            destino = organizer.mover_com_resolucao_de_conflito(src, imagens)
            self.assertEqual(destino, imagens / "foto (2).png")
            self.assertEqual((imagens / "foto.png").read_text(), "antiga")
            self.assertEqual(destino.read_text(), "nova")


class TestOrganizar(unittest.TestCase):
    def _criar_arquivos(self, base: Path):
        (base / "foto.png").write_text("img")
        (base / "trabalho.pdf").write_text("doc")
        (base / "musica.mp3").write_text("audio")
        (base / "desconhecido.xyz").write_text("?")
        (base / ".oculto.png").write_text("oculto")
        (base / "Imagens").mkdir()  # pasta de categoria: deve ser ignorada
        (base / "Imagens" / "ja-organizada.png").write_text("ok")
        (base / "outra-pasta").mkdir()
        (base / "outra-pasta" / "dentro.png").write_text("não mexer")

    def test_dry_run_conta_sem_mover(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._criar_arquivos(base)
            total = organizer.organizar(dry_run=True, lang="pt", pasta=base).movidos
            self.assertEqual(total, 4)  # oculto e pastas não contam
            # Nada foi movido:
            self.assertTrue((base / "foto.png").exists())
            self.assertFalse((base / "Documentos").exists())

    def test_organizar_move_para_categorias(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._criar_arquivos(base)
            total = organizer.organizar(dry_run=False, lang="pt", pasta=base).movidos
            self.assertEqual(total, 4)
            self.assertTrue((base / "Imagens" / "foto.png").exists())
            self.assertTrue((base / "Documentos" / "trabalho.pdf").exists())
            self.assertTrue((base / "Áudio" / "musica.mp3").exists())
            self.assertTrue((base / "Outros" / "desconhecido.xyz").exists())
            # Oculto e conteúdo de pastas ficam onde estavam:
            self.assertTrue((base / ".oculto.png").exists())
            self.assertTrue((base / "Imagens" / "ja-organizada.png").exists())
            self.assertTrue((base / "outra-pasta" / "dentro.png").exists())

    def test_organizar_em_ingles(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "photo.png").write_text("img")
            total = organizer.organizar(dry_run=False, lang="en", pasta=base).movidos
            self.assertEqual(total, 1)
            self.assertTrue((base / "Images" / "photo.png").exists())

    def test_pasta_inexistente_e_erro_nao_sucesso(self):
        with contextlib.redirect_stderr(io.StringIO()):
            resultado = organizer.organizar(pasta=Path("/tmp/pasta-que-nao-existe-xyz"))
        self.assertEqual(resultado.movidos, 0)
        self.assertFalse(resultado.sucesso)
        self.assertEqual(len(resultado.erros), 1)


class TestMainEIdioma(unittest.TestCase):
    def test_main_com_flags_nao_pergunta_idioma(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_text("img")
            with patch("builtins.input", side_effect=AssertionError("não devia perguntar")):
                codigo = organizer.main(["--dry", "--pasta", str(base)])
            self.assertEqual(codigo, 0)  # main retorna código de saída
            self.assertTrue((base / "foto.png").exists())  # dry: não moveu

    def test_main_lang_en(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "photo.png").write_text("img")
            codigo = organizer.main(["--lang", "en", "--pasta", str(base)])
            self.assertEqual(codigo, 0)
            self.assertTrue((base / "Images" / "photo.png").exists())

    def test_escolher_idioma_valida_entrada(self):
        # Entrada inválida não cai mais em inglês: pergunta de novo.
        with patch("builtins.input", side_effect=["3", "abc", "1"]):
            self.assertEqual(organizer.escolher_idioma(), "pt")
        with patch("builtins.input", side_effect=["2"]):
            self.assertEqual(organizer.escolher_idioma(), "en")


class TestIgnorar(unittest.TestCase):
    def test_ignorar_extensao_e_novas_categorias(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.avif").write_text("x")
            (base / "download.torrent").write_text("x")
            movidos = organizer.organizar(pasta=base, ignorar={".torrent"}).movidos
            self.assertEqual(movidos, 1)
            self.assertTrue((base / "Imagens" / "foto.avif").exists())
            self.assertTrue((base / "download.torrent").exists())



class TestLog(unittest.TestCase):
    def test_log_grava_relatorio_sem_mover_no_dry(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_bytes(b"x")
            (base / "doc.pdf").write_bytes(b"x")
            log = base / "relatorio.txt"
            total = organizer.organizar(dry_run=True, lang="pt", pasta=base, log=log).movidos
            self.assertEqual(total, 2)
            conteudo = log.read_text(encoding="utf-8")
            self.assertIn("foto.png", conteudo)
            self.assertIn("Total: 2", conteudo)
            self.assertTrue((base / "foto.png").exists())  # dry não moveu

    def test_log_dentro_da_pasta_nao_e_organizado(self):
        # Regressão: o relatório de uma execução anterior, dentro da pasta
        # organizada, era movido para Documentos/ na execução seguinte.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_bytes(b"x")
            log = base / "relatorio.txt"
            log.write_text("relatorio anterior\n", encoding="utf-8")
            total = organizer.organizar(dry_run=False, lang="pt", pasta=base, log=log).movidos
            self.assertEqual(total, 1)  # só a foto; o log não conta
            self.assertTrue((base / "Imagens" / "foto.png").exists())
            self.assertTrue(log.exists())  # continua onde estava
            self.assertFalse((base / "Documentos" / "relatorio.txt").exists())
            self.assertIn("Total: 1", log.read_text(encoding="utf-8"))


class TestErrosPorArquivoEExitCode(unittest.TestCase):
    def _pasta_com_destino_bloqueado(self, base: Path):
        # "Imagens" como ARQUIVO (não pasta): foto.png não tem para onde ir.
        (base / "Imagens").write_text("bloqueio")
        (base / "doc.pdf").write_text("doc")
        (base / "foto.png").write_text("img")
        (base / "musica.mp3").write_text("audio")

    def test_um_arquivo_problematico_nao_aborta_os_demais(self):
        # Regressão: FileExistsError em foto.png matava a execução no meio,
        # sem resumo nem log do que já tinha sido movido.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._pasta_com_destino_bloqueado(base)
            log = Path(tmp) / "relatorio.txt"
            saida, erro = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
                resultado = organizer.organizar(pasta=base, log=log)
            # doc, música e o próprio arquivo "Imagens" (-> Outros) moveram;
            # só a foto falhou, sem abortar os demais:
            self.assertEqual(resultado.movidos, 3)
            self.assertEqual(len(resultado.erros), 1)
            self.assertFalse(resultado.sucesso)
            self.assertTrue((base / "Documentos" / "doc.pdf").exists())
            self.assertTrue((base / "Áudio" / "musica.mp3").exists())
            self.assertTrue((base / "foto.png").exists())  # ficou onde estava
            # Resumo e log registram a falha:
            self.assertIn("ERRO foto.png", erro.getvalue())
            self.assertIn("Erros: 1", erro.getvalue())
            conteudo_log = log.read_text(encoding="utf-8")
            self.assertIn("ERRO foto.png", conteudo_log)
            self.assertIn("Total: 3", conteudo_log)
            self.assertIn("Erros: 1", conteudo_log)

    def test_main_retorna_1_quando_algum_arquivo_falha(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._pasta_com_destino_bloqueado(base)
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                codigo = organizer.main(["--pasta", str(base)])
            self.assertEqual(codigo, 1)
            self.assertTrue((base / "Documentos" / "doc.pdf").exists())

    def test_dry_avisa_destino_bloqueado_sem_mover(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._pasta_com_destino_bloqueado(base)
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                resultado = organizer.organizar(dry_run=True, pasta=base)
            self.assertEqual(resultado.movidos, 3)  # doc, música e "Imagens"
            self.assertEqual(len(resultado.erros), 1)
            self.assertTrue((base / "foto.png").exists())
            self.assertFalse((base / "Documentos").exists())  # dry não moveu

    def test_main_pasta_inexistente_exit_1(self):
        # Regressão: imprimia "Pasta não encontrada" mas saía com código 0.
        erro = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(erro):
            codigo = organizer.main(["--pasta", "/tmp/pasta-que-nao-existe-xyz"])
        self.assertEqual(codigo, 1)
        self.assertIn("Pasta não encontrada", erro.getvalue())
        self.assertNotIn("Traceback", erro.getvalue())

    def test_main_pasta_que_e_arquivo_exit_1_sem_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "arquivo.txt"
            arquivo.write_text("oi")
            erro = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(erro):
                codigo = organizer.main(["--pasta", str(arquivo)])
            self.assertEqual(codigo, 1)
            self.assertIn("Não é uma pasta", erro.getvalue())
            self.assertNotIn("Traceback", erro.getvalue())

    def test_main_sem_stdin_para_idioma_exit_1_sem_traceback(self):
        erro = io.StringIO()
        with patch("builtins.input", side_effect=EOFError), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(erro):
            codigo = organizer.main([])
        self.assertEqual(codigo, 1)
        self.assertIn("--lang", erro.getvalue())


class TestDryNomeFinalEIdiomaInvalido(unittest.TestCase):
    def test_dry_mostra_nome_final_em_conflito_sem_mover(self):
        # Regressão: o --dry mostrava só a pasta; o nome final em
        # conflito ("foto (1).png") só aparecia na execução de verdade.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            imagens = base / "Imagens"
            imagens.mkdir()
            (imagens / "foto.png").write_text("antiga")
            (base / "foto.png").write_text("nova")
            (base / "doc.pdf").write_text("doc")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                resultado = organizer.organizar(dry_run=True, pasta=base)
            self.assertEqual(resultado.movidos, 2)
            self.assertIn(f"[DRY] foto.png -> {imagens / 'foto (1).png'}", saida.getvalue())
            # Sem conflito, o caminho final é o nome original na categoria:
            self.assertIn(
                f"[DRY] doc.pdf -> {base / 'Documentos' / 'doc.pdf'}", saida.getvalue()
            )
            # Dry não moveu nada nem criou pasta nova:
            self.assertTrue((base / "foto.png").exists())
            self.assertFalse((imagens / "foto (1).png").exists())
            self.assertFalse((base / "Documentos").exists())

    def test_dry_nao_promete_o_mesmo_nome_final_para_dois_arquivos(self):
        # "foto (1).png" também vai para Imagens e é processado antes de
        # "foto.png": na execução real a foto viraria "foto (2).png", e o
        # --dry precisa prever exatamente isso.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            imagens = base / "Imagens"
            imagens.mkdir()
            (imagens / "foto.png").write_text("antiga")
            (base / "foto (1).png").write_text("uma")
            (base / "foto.png").write_text("outra")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                organizer.organizar(dry_run=True, pasta=base)
            self.assertIn(
                f"[DRY] foto (1).png -> {imagens / 'foto (1).png'}", saida.getvalue()
            )
            self.assertIn(
                f"[DRY] foto.png -> {imagens / 'foto (2).png'}", saida.getvalue()
            )

    def test_idioma_invalido_levanta_erro_sem_mover_nada(self):
        # Regressão: organizar(lang="fr") caía em inglês em silêncio.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_text("img")
            with self.assertRaises(ValueError):
                organizer.organizar(lang="fr", pasta=base)
            self.assertTrue((base / "foto.png").exists())
            self.assertFalse((base / "Images").exists())
            self.assertFalse((base / "Imagens").exists())


class TestDownloadParcial(unittest.TestCase):
    def test_nao_move_download_em_andamento(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            parciais = ["foto.png.crdownload", "filme.mp4.part",
                        "setup.exe.download", "livro.pdf.opdownload"]
            for nome in parciais:
                (base / nome).write_text("baixando")
            (base / "foto.png").write_text("img")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                resultado = organizer.organizar(pasta=base)
            self.assertEqual(resultado.movidos, 1)  # só a foto pronta
            self.assertTrue((base / "Imagens" / "foto.png").exists())
            for nome in parciais:
                self.assertTrue((base / nome).exists(), nome)
            self.assertIn("Ignorados (download em andamento): 4", saida.getvalue())

    def test_download_parcial_tambem_ignorado_no_dry(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "pacote.zip.crdownload").write_text("baixando")
            (base / "foto.png").write_text("img")
            with contextlib.redirect_stdout(io.StringIO()):
                resultado = organizer.organizar(dry_run=True, pasta=base)
            self.assertEqual(resultado.movidos, 1)  # parcial não conta nem no dry
            self.assertTrue((base / "pacote.zip.crdownload").exists())
            self.assertTrue((base / "foto.png").exists())


if __name__ == "__main__":
    unittest.main()


class TestInterfaceFinal(unittest.TestCase):
    def test_resumo_final_avisa_que_organizou(self):
        texto = organizer.resumo_final(3, 0, "pt")
        self.assertIn("Pronto! Organizei 3 arquivo(s)", texto)

    def test_resumo_final_zero_arquivos(self):
        self.assertIn("já estava tudo no lugar", organizer.resumo_final(0, 0, "pt"))

    def test_main_pausar_espera_enter_e_avisa(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_text("x")
            with patch("builtins.input", return_value="") as entrada, \
                 contextlib.redirect_stdout(io.StringIO()) as saida:
                codigo = organizer.main(["--pasta", str(base), "--pausar"])
            self.assertEqual(codigo, 0)
            entrada.assert_called_once()
            self.assertIn("Pronto! Organizei 1 arquivo(s)", saida.getvalue())


class TestNomeComposto(unittest.TestCase):
    def test_tar_gz(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); (base/'backup.tar.gz').touch()
            self.assertEqual(organizer.nome_disponivel(base,'backup.tar.gz').name,'backup (1).tar.gz')
