import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/archetypes"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import catalog
import desktop
import discovery
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox


class LibraryTest(unittest.TestCase):
    def test_search_filters_are_optional(self):
        urls = discovery.page_urls("", "all", "")
        self.assertEqual({kind for kind, _ in urls}, {"text","image","video"})
        self.assertTrue(all("author=" not in url and "search=" not in url for _,url in urls))
        for kind,url in discovery.page_urls("Image 2", "image", "Qwen"):
            params = parse_qs(urlsplit(url).query)
            self.assertEqual((kind,params["author"],params["search"]), ("image",["Qwen"],["Image 2"]))
            self.assertIn(params["pipeline_tag"][0], discovery.TASKS["image"])

    def test_filters_and_low_memory_installation(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            settings = QSettings(str(Path(tmp)/"settings.ini"),QSettings.IniFormat)
            settings.setValue("folder",tmp)
            settings.setValue("language","en")
            with patch.object(desktop,"QSettings",return_value=settings), patch.object(desktop.Window,"work"):
                window = desktop.Window()
                window.kind.setCurrentIndex(window.kind.findData("image"))
                window.publisher.setCurrentIndex(window.publisher.findData("Qwen"))
                window.input.setText("Qwen-Image")
                window.search()
                self.assertEqual(window.next_url, discovery.page_urls("Qwen-Image","image","Qwen"))
                model = catalog.Variant("example/model","revision","weights.gguf",[{"rfilename":"weights.gguf"}],10*catalog.GIB,"")
                window.models = {model.key:model}
                for resources in [(2,1,50),(2,1,12),(None,None,None)]:
                    window.resources = resources
                    window.render()
                    self.assertTrue(window.get.isEnabled())
                    with patch.object(window,"begin_task") as start:
                        window.get.click()
                        start.assert_called_once_with(model,"download")
                    self.assertFalse(window.setup.isEnabled())
                    window.bundles = {model.key: Path(tmp)}
                    window.render()
                    self.assertTrue(window.setup.isEnabled())
                    with patch.object(window,"begin_task") as start:
                        window.setup.click()
                        start.assert_called_once_with(model,"deploy")
                    window.bundles = {}
                model.issue = "Incomplete file set"
                window.render()
                self.assertFalse(window.get.isEnabled())
                settings.sync()
                window.close()
