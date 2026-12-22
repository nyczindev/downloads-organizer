"""Testes do downloads-organizer.

Tudo roda em diretórios temporários — nunca toca na pasta Downloads real.
"""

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
            total = organizer.organizar(dry_run=True, lang="pt", pasta=base)
            self.assertEqual(total, 4)  # oculto e pastas não contam
            # Nada foi movido:
            self.assertTrue((base / "foto.png").exists())
            self.assertFalse((base / "Documentos").exists())

    def test_organizar_move_para_categorias(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._criar_arquivos(base)
            total = organizer.organizar(dry_run=False, lang="pt", pasta=base)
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
            total = organizer.organizar(dry_run=False, lang="en", pasta=base)
            self.assertEqual(total, 1)
            self.assertTrue((base / "Images" / "photo.png").exists())

    def test_pasta_inexistente_retorna_zero(self):
        total = organizer.organizar(pasta=Path("/tmp/pasta-que-nao-existe-xyz"))
        self.assertEqual(total, 0)


class TestMainEIdioma(unittest.TestCase):
    def test_main_com_flags_nao_pergunta_idioma(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_text("img")
            with patch("builtins.input", side_effect=AssertionError("não devia perguntar")):
                total = organizer.main(["--dry", "--pasta", str(base)])
            self.assertEqual(total, 1)
            self.assertTrue((base / "foto.png").exists())  # dry: não moveu

    def test_main_lang_en(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "photo.png").write_text("img")
            total = organizer.main(["--lang", "en", "--pasta", str(base)])
            self.assertEqual(total, 1)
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
            movidos = organizer.organizar(pasta=base, ignorar={".torrent"})
            self.assertEqual(movidos, 1)
            self.assertTrue((base / "Imagens" / "foto.avif").exists())
            self.assertTrue((base / "download.torrent").exists())


if __name__ == "__main__":
    unittest.main()


class TestLog(unittest.TestCase):
    def test_log_grava_relatorio_sem_mover_no_dry(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "foto.png").write_bytes(b"x")
            (base / "doc.pdf").write_bytes(b"x")
            log = base / "relatorio.txt"
            total = organizer.organizar(dry_run=True, lang="pt", pasta=base, log=log)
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
            total = organizer.organizar(dry_run=False, lang="pt", pasta=base, log=log)
            self.assertEqual(total, 1)  # só a foto; o log não conta
            self.assertTrue((base / "Imagens" / "foto.png").exists())
            self.assertTrue(log.exists())  # continua onde estava
            self.assertFalse((base / "Documentos" / "relatorio.txt").exists())
            self.assertIn("Total: 1", log.read_text(encoding="utf-8"))
