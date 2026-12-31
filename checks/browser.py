import os
import uuid
from pathlib import Path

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
                self.assertTrue(
                    page.evaluate("document.body.scrollWidth<=innerWidth"), page.url
                )
                assert page.locator("h1").count()

            def capture(page, name):
                check(page)
                if folder := os.getenv("SCREENSHOTS"):
                    Path(folder).mkdir(parents=True, exist_ok=True)
                    page.screenshot(
                        path=Path(folder) / (name + ".png"),
                        full_page=True,
                        caret="hide",
                        mask=[page.locator("#url")],
                        mask_color="#dce9de",
                    )

            t.goto(self.live_server_url + "/entrar/")
            capture(t, "01-entrada")
            click(t, "Criar conta")
            name = uuid.uuid4().hex[:10]
            pw = uuid.uuid4().hex
            fill(t, name, pw, pw)
            click(t, "Criar conta")
            click(t, "Minha conta")
            fill(t, "Jardim Reformas", "contato@example.org")
            click(t, "Salvar perfil")
            expect(t.locator("[role=status]")).to_contain_text("Perfil salvo")
            click(t, "← Minhas obras")
            click(t, "Cadastrar obra →")
            fill(t, "Residência Jardim", "Carla Mendes", "27.500,50")
            capture(t, "02-obra")
            click(t, "Salvar obra")
            click(t, "＋ Novo adicional")
            fill(
                t,
                "Revestimento da suíte",
                "Assentamento de porcelanato na parede do box, incluindo argamassa e rejunte. Prazo de dois dias úteis após a aprovação.",
                "500",
                "850,25",
            )
            expect(t.locator("#sum")).to_contain_text("1.350,25")
            capture(t, "03-adicional")
            click(t, "Emitir proposta")
            t.wait_for_selector("#url")
            capture(t, "04-link")
            g.goto(t.locator("#url").input_value())
            check(g)
            expect(g.locator(".issuer")).to_contain_text("Jardim Reformas")
            fill(g, "Carla Mendes", "De acordo com o prazo.")
            capture(g, "05-cliente")
            click(g, "Aprovar proposta")
            g.wait_for_selector(".Aprovado")
            capture(g, "06-aprovacao")
            t.reload()
            fillval = t.locator("#id_value")
            fillval.fill("100,25")
            t.locator("#id_method").select_option("Pix")
            capture(t, "07-parcela")
            click(t, "Registrar recebimento")
            expect(t.locator("body")).to_contain_text("1.250,00")
            g.reload()
            expect(g.locator("body")).to_contain_text("1.250,00")
            capture(g, "08-saldo")
            assert len(t.pdf()) > 1000
            t.locator(".sheet a").first.click()
            t.wait_for_load_state("load")
            capture(t, "09-painel")
            t.set_viewport_size({"width": 360, "height": 750})
            check(t)
            t.locator("#search").fill("teste")
            expect(t.locator("#empty")).to_be_visible()
            click(t, "Limpar filtros")
            expect(t.locator("#search")).to_have_value("")
            t.locator("#search").fill("suite")
            expect(t.locator(".item")).to_be_visible()
            t.locator("#filter").select_option(label="Pendente")
            expect(t.locator("#empty")).to_be_visible()
            t.locator("#filter").select_option(label="Aprovado")
            expect(t.locator(".item")).to_be_visible()
            t.locator(".item").click()
            t.locator("#id_value").fill("R$ 1.250,00")
            t.locator("#id_method").select_option("Transferência")
            click(t, "Registrar recebimento")
            expect(t.locator(".Recebido")).to_be_visible()
            g.reload()
            expect(g.locator("body")).to_contain_text("Pagamento concluído")
            capture(g, "10-quitacao")
            # Corrige apenas a última parcela, mantendo o pagamento inicial.
            t.get_by_text("Anular lançamento", exact=True).last.click()
            check(t)
            fill(t, "Transferência registrada por engano")
            click(t, "Confirmar anulação")
            expect(t.locator(".receipt").last).to_contain_text("Anulado")
            g.reload()
            expect(g.locator("body")).to_contain_text("1.250,00")
            expect(g.locator("body")).not_to_contain_text("por engano")
            t.locator("#id_method").select_option("Pix")
            click(t, "Registrar recebimento")
            expect(t.locator(".Recebido")).to_be_visible()
            click(t, "Sair")
            fill(t, name, pw)
            click(t, "Entrar")
            t.wait_for_selector(".item")
            check(t)
            capture(t, "11-celular")
            self.assertEqual(errors, [])
            b.close()
