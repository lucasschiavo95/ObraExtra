import os
import uuid

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright


class BrowserWorkflow(StaticLiveServerTestCase):
    def test_proposal_flow(self):
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            t = b.new_page(viewport={"width": 1280, "height": 800})
            g = b.new_page(viewport={"width": 375, "height": 810})
            errors = []
            for page in [t, g]:
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("dialog", lambda d: d.accept())
                page.set_default_timeout(3000)

            def fill(page, *args):
                for i, v in enumerate(args):
                    page.locator("input:visible,textarea:visible").nth(i).fill(v)

            def click(page, txt):
                page.get_by_text(txt, exact=True).first.click()

            def check(page):
                self.assertTrue(page.evaluate("document.body.scrollWidth<=innerWidth"), page.url)
                assert page.locator("h1").count()

            t.goto(self.live_server_url + "/entrar/")
            click(t, "Criar conta")
            name = uuid.uuid4().hex[:10]
            pw = uuid.uuid4().hex
            fill(t, name, pw, pw)
            click(t, "Criar conta")
            click(t, "Cadastrar obra →")
            fill(t, "Residência Jardim", "Carla", "27500,50")
            click(t, "Salvar obra")
            click(t, "＋ Novo adicional")
            fill(
                t,
                "Revestimento da suíte",
                "Instalação em dois dias úteis",
                "500",
                "850,25",
            )
            click(t, "Emitir proposta")
            g.goto(t.locator("#url").input_value())
            check(g)
            fill(g, "Carla", "De acordo")
            click(g, "Aprovar proposta")
            g.wait_for_selector(".Aprovado")
            t.reload()
            fillval = t.locator("#id_value")
            fillval.fill("100,25")
            t.locator("#id_method").select_option("Pix")
            click(t, "Registrar recebimento")
            expect(t.locator("body")).to_contain_text("1.250,00")
            assert len(t.pdf()) > 1000
            t.locator(".sheet a").first.click()
            t.wait_for_load_state("load")
            t.set_viewport_size({"width": 360, "height": 750})
            check(t)
            t.locator("#search").fill("teste")
            expect(t.locator("#empty")).to_be_visible()
            t.locator("#search").fill("suite")
            expect(t.locator(".item")).to_be_visible()
            t.locator("#filter").select_option(label="Pendente")
            expect(t.locator("#empty")).to_be_visible()
            t.locator("#filter").select_option(label="Aprovado")
            expect(t.locator(".item")).to_be_visible()
            click(t, "Sair")
            fill(t, name, pw)
            click(t, "Entrar")
            t.wait_for_selector(".item")
            check(t)
            self.assertEqual(errors, [])
            b.close()
